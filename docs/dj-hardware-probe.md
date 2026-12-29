# Hardwaretest mit DDJ-ERGO und Traktor Pro 4

Dieser Test gehört zur [Technikplanung #20](https://github.com/h4real82/PartyPeopleLife/issues/20). Er prüft auf dem Referenz-MacBook, ob ein eigener Prozess den DDJ-ERGO als MIDI-Eingang lesen kann, während Traktor Pro 4 das Gerät normal bedient.

## MIDI unter laufendem Traktor prüfen

1. macOS-Version, DDJ-ERGO-Variante und Firmware, Traktor-Build und verwendetes Mapping notieren. Traktor mit dem vorhandenen Setup öffnen und den AKG-Kopfhörer am vorgesehenen Monitor-Ausgang anschließen.
2. Im Repository auf dem Mac mit Python 3.12 oder 3.13 die Probe installieren und die MIDI-Eingänge anzeigen.

   ```sh
   python3 -m venv .venv-dj-probe
   .venv-dj-probe/bin/python -m pip install -r scripts/dj-midi-probe-requirements.txt
   .venv-dj-probe/bin/python scripts/dj-midi-probe.py
   ```

3. Den exakten Gerätenamen aus der Ausgabe übernehmen. Die Aufnahme in einem temporären Verzeichnis speichern.

   ```sh
   TEST_DIR=$(mktemp -d)
   .venv-dj-probe/bin/python scripts/dj-midi-probe.py --port 'PIONEER DDJ-ERGO' --seconds 45 > "$TEST_DIR/midi.jsonl"
   ```

4. Nacheinander Crossfader, einen EQ-Regler und die Deck-Cue-Taste betätigen. Traktor muss gleichzeitig auf jede Bedienung reagieren. Im Protokoll die MIDI-Werte und Kanalnummern den drei Bedienhandlungen zuordnen. Deck-Cue und die Vorhörtaste am Mixer bei der Zuordnung auseinanderhalten.

Jede Zeile enthält ein MIDI-Ereignis. `elapsed_ns` ist der Zeitpunkt der Beobachtung durch die Probe relativ zu ihrem Start. Für die spätere Audio-Synchronität werden Capture-Zeit und Gast-Wiedergabe separat gemessen.

## Master und Vorhören prüfen

Traktor so einrichten, dass Master und Monitor auf getrennten Ausgängen liegen. Den vorgesehenen Capture-Eingang an den Master anschließen. Mit zwei selbst erzeugten Testsignalen ein Deck auf den Master legen und das zweite ausschließlich am Kopfhörer vorhören. Die Aufzeichnung des Capture-Eingangs muss ausschließlich das Master-Testsignal enthalten. Die vollständige Abnahme wiederholt denselben Test später im Gastclient.

Den Test mit dem Geräte- und Softwarestand, der Zuordnung der drei Bedienelemente und dem Messergebnis für Master und Vorhören dokumentieren. Wenn der Port fehlt oder Traktor bei parallelem Lesen nicht mehr reagiert, den MIDI-Teil als nicht bestanden dokumentieren. Der Audio-Test lässt sich separat durchführen.
