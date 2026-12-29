import { chromium } from 'playwright'
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import { resolve } from 'node:path'

const online = process.argv[2] === '--online'
if (!online && process.argv[2] !== '--local') throw Error('Use --local or --online')
const output = resolve('.codex/b4')
await mkdir(output, { recursive: true })
const started = new Date()
const report = { started, mode: online ? 'cloudflare' : 'local', guests: 25, rows: [] }
const path = resolve(output, started.toISOString().replaceAll(':', '-') + '.json')
let app
if (online) {
  app = JSON.parse(await readFile(resolve(output, 'app.local'), 'utf8'))
  if (!/^[\w-]+$/.test(app.id) || !app.secret || !Number.isFinite(app.freeGB) ||
      app.freeGB < 1 || Date.now() - Date.parse(app.checkedAt) > 300000 ||
      !(Date.parse(app.checkedAt) <= Date.now())) {
    throw Error('Check the current free allowance and local app configuration')
  }
  report.freeGB = app.freeGB
}
const base = 'https://rtc.live.cloudflare.com/v1/apps/'
const sessions = new Set()
let requests = 0
async function signal(id, operation, data) {
  // Two publisher requests and three per guest connection, including both rejoins.
  if (!online || ++requests > 2 + 3 * 52 || (id && !sessions.has(id))) throw Error('Request limit')
  if (!['new', 'tracks/new', 'renegotiate'].includes(operation) || (!id !== (operation === 'new'))) {
    throw Error('Invalid operation')
  }
  const suffix = id ? encodeURIComponent(id) + '/' + operation : 'new'
  const response = await fetch(base + app.id + '/sessions/' + suffix, {
    method: operation === 'renegotiate' ? 'PUT' : 'POST',
    headers: { Authorization: 'Bearer ' + app.secret, 'Content-Type': 'application/json' },
    body: data ? JSON.stringify(data) : undefined,
    redirect: 'error',
    signal: AbortSignal.timeout(10000)
  })
  if (!response.ok) throw Error('SFU HTTP ' + response.status)
  const result = await response.json()
  if (result.errorCode || result.tracks?.some(t => t.errorCode)) throw Error('SFU operation failed')
  if (operation === 'new') sessions.add(result.sessionId)
  return result
}

const browser = await chromium.launch({
  channel: 'chrome', headless: true,
  ignoreDefaultArgs: ['--mute-audio'],
  args: ['--autoplay-policy=no-user-gesture-required', '--disable-background-timer-throttling']
})
const timer = setTimeout(() => browser.close(), 120000)
try {
  const page = await browser.newPage()
  report.browser = browser.version()
  await page.route('**/*', route => route.request().url() === 'http://localhost/b4'
    ? route.fulfill({ contentType: 'text/html', body: '<!doctype html><title>B4</title>' })
    : route.abort())
  await page.exposeFunction('signal', signal)
  await page.exposeFunction('record', row => report.rows.push(row))
  await page.goto('http://localhost/b4')
  await page.addScriptTag({ path: new URL('./probe.js', import.meta.url).pathname.replace(/^\/(?=[A-Z]:)/, '') })
  await page.evaluate(online => window.runProbe(online), online)
  report.complete = report.rows.length === 52 && report.rows.every(r => r.firstPacketMs != null && r.delaysMs.length > 0)
} finally {
  clearTimeout(timer)
  await browser.close()
  report.finished = new Date()
  report.requests = requests
  await writeFile(path, JSON.stringify(report, null, 2))
  console.log(path, report.rows.length, 'rows')
}
if (!report.complete) process.exitCode = 1
