# B4 · WebRTC-Versuch mit 25 Gästen

Der Versuch zu [#21](https://github.com/h4real82/PartyPeopleLife/issues/21) verwendet einen synthetischen Testton. Ein Chrome-Prozess simuliert 25 getrennte Empfänger. Alle verwenden dieselbe Audio-Uhr. Die Messung endet im AudioWorklet vor der Lautsprecherausgabe. Sie erfasst weder die Latenz eines DJ-Interfaces noch die eines fremden Endgeräts.

## Ausführung

Im Projektverzeichnis mit Node.js 24 und installiertem Chrome ausführen.

```powershell
npm ci --prefix scripts/b4
node scripts/b4/run.mjs --local
```

Der lokale Lauf verbindet die Peers direkt. Für den Online-Lauf eine eigene [Cloudflare SFU-App](https://developers.cloudflare.com/realtime/sfu/api/) verwenden. Das [gemeinsame Kontingent](https://developers.cloudflare.com/realtime/sfu/platform/pricing/) vor jedem Lauf prüfen. Mindestens 1 GB freies Volumen als Reserve vorsehen. Der Test endet spätestens nach 120 Sekunden. Die Reserve ist eine Startbedingung, kein Abrechnungslimit beim Anbieter.

In `.codex/b4/app.local` die App-ID und das App-Secret sowie das geprüfte freie Volumen in GB und den UTC-Prüfzeitpunkt als JSON hinterlegen. Die Felder heißen `id`, `secret`, `freeGB` und `checkedAt`. Bei einem Prüfzeitpunkt älter als fünf Minuten wird der Start abgelehnt. Die Datei und die Messprotokolle bleiben lokal.

```powershell
node scripts/b4/run.mjs --online
```

## Auswertung

Die Gäste treten zunächst im Abstand von 250 ms bei, danach gleichzeitig. Je Phase wird Gast 1 nach vier Sekunden gemeinsamer Beobachtung getrennt und nach 500 ms erneut verbunden. Das Protokoll enthält 52 Zeilen für 50 Beitritte und zwei Wiederbeitritte.

- `firstPacketMs` misst die Zeit bis zur ersten WebRTC-Statistik mit empfangenen Audiopaketen. Die Abfrage erfolgt etwa alle 20 ms.
- `delaysMs` enthält die Verzögerung je erkanntem Impuls. Ein Ton von 160 ms beginnt alle 500 ms. Die Frequenz identifiziert den Impuls innerhalb einer achtsekündigen Folge. Die Zuordnung akzeptiert höchstens vier Sekunden Laufzeit.
- `gapsMs` zählt Abstände über 750 ms zwischen erkannten Impulsen. `unmatched` erfasst unzugeordnete Impulse. Paketverlust, verdeckte Samples und empfangene Bytes stammen aus WebRTC-Statistiken.
- Die Messung gilt als vollständig, wenn jede Verbindung ein Audiopaket und mindestens einen zugeordneten Impuls liefert. Die Rohwerte stehen unter `.codex/b4`. Die Dienstverfügbarkeit und die Staging-Abnahme mit echten Windows-Clients verlangen eigene Nachweise.

## Cloudflare Realtime · Messlauf 29.12.2026

Der Lauf von 22:46:43 bis 22:47:12 UTC umfasste einen Sender, 25 simulierte Gäste, zwei Beitrittsmuster und je einen Wiederbeitritt. Chrome 159.0.8154.113, 48 kHz, ein gemeinsamer Audio-Takt. Alle 52 Verbindungen lieferten Audiopakete und zugeordnete Impulse. Der erste Versuch endete im zweiten Durchlauf wegen einer zu niedrigen lokalen Grenze für API-Aufrufe. Nach Korrektur von 140 auf 158 Aufrufe war der Wiederholungslauf vollständig.

| Messwert | Gestaffelt | Gleichzeitig |
|---|---:|---:|
| Erstbeitritte mit Audio | 25/25 | 25/25 |
| Erstes Audiopaket, Median / Maximum | 767 / 1.179 ms | 755 / 1.712 ms |
| Wiederbeitritt bis erstes Audiopaket | 512 ms | 1.097 ms |
| Erkannte Impulse | 608 | 514 |
| Verzögerung, Median / 95. Perzentil / Maximum | 101 / 118 / 141 ms | 99 / 115 / 124 ms |
| Verlorene Pakete | 1 | 0 |
| Messlücken über 750 ms | 0 | 1 |
| Empfangene RTP-Nutzdaten | 633.749 B | 520.944 B |

Bei Gast 11 lagen 1.010 ms zwischen zwei zugeordneten Impulsen. Ein Impuls blieb unzugeordnet. Die Messung belegt hier keinen hörbaren Aussetzer. Die erkannten Impulse lagen unter dem Zielwert von 1–2 Sekunden. Die Messung reicht vom synthetischen Eingang bis zur Audioverarbeitung im selben Browser. Hardware, Lautsprecher und verteilte Windows-Clients gehören zur Abnahme in #19.

Vor dem Test zeigte die SFU-Analyse für 30 Tage keine Daten. TURN und MoQ waren ungenutzt. Beide Läufe zusammen empfingen 1.887.346 Bytes RTP-Nutzdaten. Das liegt innerhalb des freien Monatskontingents von 1.000 GB. Die Dashboard-Anzeige direkt nach dem Test war noch unvollständig. [Cloudflare-Preise](https://developers.cloudflare.com/realtime/sfu/platform/pricing/)

Der Versuch bestätigt die Übertragung an 25 simulierte Gäste. Die Empfehlung für den öffentlichen Betrieb bleibt vom EU-Nachweis, der Kostenprüfung und #20 abhängig.
