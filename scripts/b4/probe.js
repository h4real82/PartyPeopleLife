window.runProbe = async function (online) {
  const wait = ms => new Promise(resolve => setTimeout(resolve, ms))
  const audio = new AudioContext({ sampleRate: 48000 })
  await audio.resume()
  const processor = `
    class Pulse extends AudioWorkletProcessor {
      process(inputs) {
        const samples = inputs[0][0]
        if (!samples) return true
        for (let i = 0; i < samples.length; i++) {
          const value = samples[i]
          const time = (currentFrame + i) / sampleRate
          if (Math.abs(value) > 0.06) {
            if (this.last == null || time - this.last > 0.12) {
              this.start = time
              this.crossings = 0
            }
            if (this.previous <= 0 && value > 0) this.crossings++
            this.previous = value
            this.last = time
          }
          if (this.start != null && time - this.start >= 0.12) {
            if (time - this.last < 0.005) {
              this.port.postMessage([this.start, Math.round(this.crossings / 0.12)])
            }
            this.start = null
          }
        }
        return true
      }
    }
    registerProcessor('pulse', Pulse)
  `
  const url = URL.createObjectURL(new Blob([processor], { type: 'text/javascript' }))
  await audio.audioWorklet.addModule(url)
  URL.revokeObjectURL(url)
  const source = audio.createMediaStreamDestination()
  const track = source.stream.getAudioTracks()[0]
  const pulses = []
  const tone = audio.createOscillator()
  const gain = audio.createGain()
  gain.gain.value = 0
  tone.connect(gain).connect(source)
  tone.start()
  function schedule() {
    while (pulses.length < 240 && pulses.length * 0.5 < audio.currentTime + 2) {
      const time = pulses.length * 0.5 + 0.25
      const hz = 400 + (pulses.length % 16) * 100
      pulses.push({ time, hz })
      tone.frequency.setValueAtTime(hz, time)
      gain.gain.setValueAtTime(0.35, time)
      gain.gain.setValueAtTime(0, time + 0.16)
    }
  }
  schedule()
  const clock = setInterval(schedule, 250)
  const peers = new Set()
  function peer() {
    const pc = new RTCPeerConnection()
    peers.add(pc)
    return pc
  }
  async function gather(pc) {
    for (let i = 0; i < 100 && pc.iceGatheringState !== 'complete'; i++) await wait(20)
    return pc.localDescription
  }
  let publisher
  if (online) {
    const pc = peer()
    const tx = pc.addTransceiver(track, { direction: 'sendonly' })
    await pc.setLocalDescription(await pc.createOffer())
    publisher = (await signal(null, 'new')).sessionId
    const reply = await signal(publisher, 'tracks/new', {
      sessionDescription: await gather(pc),
      tracks: [{ location: 'local', mid: tx.mid, trackName: 'b4-pulse' }]
    })
    await pc.setRemoteDescription(reply.sessionDescription)
    for (let i = 0; i < 100 && pc.connectionState !== 'connected'; i++) await wait(100)
    if (pc.connectionState !== 'connected') throw Error('Publisher connection failed')
  }
  async function join(phase, guest, reconnect = false) {
    const start = performance.now()
    const row = { phase, guest, reconnect, joinedMs: Math.round(start), firstPacketMs: null,
      delaysMs: [], gapsMs: [], unmatched: 0 }
    const pc = peer()
    let sender, detector, input, previous, player
    pc.ontrack = event => {
      player = new Audio()
      player.srcObject = new MediaStream([event.track])
      player.volume = 0.00001
      player.play().catch(() => { row.error = 'Playback failed' })
      input = audio.createMediaStreamSource(new MediaStream([event.track]))
      detector = new AudioWorkletNode(audio, 'pulse')
      detector.onprocessorerror = () => { row.error = 'AudioWorklet failed' }
      const silent = audio.createGain()
      silent.gain.value = 0
      input.connect(detector).connect(silent).connect(audio.destination)
      detector.port.onmessage = ({ data: [time, hz] }) => {
        const pulse = pulses.findLast(p => p.time <= time && Math.abs(p.hz - hz) < 25)
        if (!pulse || time - pulse.time > 4) {
          row.unmatched++
          return
        }
        row.delaysMs.push(Math.round((time - pulse.time) * 1000))
        if (previous != null && time - previous > 0.75) row.gapsMs.push(Math.round((time - previous) * 1000))
        previous = time
      }
    }
    try {
      if (online) {
        const id = (await signal(null, 'new')).sessionId
        const reply = await signal(id, 'tracks/new', {
          tracks: [{ location: 'remote', sessionId: publisher, trackName: 'b4-pulse' }]
        })
        await pc.setRemoteDescription(reply.sessionDescription)
        await pc.setLocalDescription(await pc.createAnswer())
        await signal(id, 'renegotiate', { sessionDescription: await gather(pc) })
      } else {
        sender = peer()
        sender.addTransceiver(track, { direction: 'sendonly' })
        await sender.setLocalDescription(await sender.createOffer())
        await pc.setRemoteDescription(await gather(sender))
        await pc.setLocalDescription(await pc.createAnswer())
        await sender.setRemoteDescription(await gather(pc))
      }
      for (let i = 0; i < 300 && row.firstPacketMs == null; i++) {
        const stats = await pc.getStats()
        for (const item of stats.values()) {
          if (item.type === 'inbound-rtp' && item.kind === 'audio' && item.packetsReceived > 0) {
            row.firstPacketMs = Math.round(performance.now() - start)
          }
        }
        if (row.firstPacketMs == null) await wait(20)
      }
    } catch (error) {
      row.error = error.message.slice(0, 100)
    }
    return async () => {
      const stats = await pc.getStats()
      for (const item of stats.values()) {
        if (item.type === 'inbound-rtp' && item.kind === 'audio') {
          row.packetsLost = item.packetsLost
          row.receivedBytes = item.bytesReceived
          row.concealedSamples = item.concealedSamples
          row.energy = item.totalAudioEnergy
        }
      }
      pc.close()
      player?.pause()
      if (player) player.srcObject = null
      sender?.close()
      input?.disconnect()
      detector?.disconnect()
      await record(row)
    }
  }
  for (const phase of ['staggered', 'simultaneous']) {
    const joins = []
    for (let i = 1; i <= 25; i++) {
      joins.push(join(phase, i))
      if (phase === 'staggered') await wait(250)
    }
    const close = await Promise.all(joins)
    await wait(4000)
    await close[0]()
    await wait(500)
    close[0] = await join(phase, 1, true)
    await wait(4000)
    await Promise.all(close.map(stop => stop()))
  }
  clearInterval(clock)
  for (const pc of peers) pc.close()
  await audio.close()
}
