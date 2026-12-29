# DJ-Booth Pilot mit simuliertem MIDI

Der Pilot zeigt einen eigenständig gestalteten Controller, einen vereinfachten Avatar und drei Bedienhandlungen. Die Fixture nutzt dasselbe JSONL-Format wie die Hardware-Probe. Ihre Kanal- und Controller-Nummern sind bewusst synthetisch. Das reale DDJ-ERGO-Profil wird später aus der Hardware-Probe bestätigt.

## Reproduzieren

Im Projektverzeichnis in PowerShell 7 ausführen.

```powershell
& 'D:/Projects/Default Temp Workdir/scripts/Invoke-AssetTool.ps1' Blender `
  --background --python scripts/dj-pilot/build.py '--' `
  .codex/dj-pilot scripts/dj-pilot/simulated-midi.jsonl --video
```

Die Ausgabe enthält die Blender-Szene, drei Kontaktbilder und mit `--video` eine stumme MP4-Vorschau. In Blender beginnt der Crossfader bei etwa 0,45 Sekunden, der EQ bei 2,45 Sekunden und die Cue-Taste bei 4,3 Sekunden. Zum Abspielen der Szene zum ersten Frame springen und die Timeline starten.

Für einen texturierten Charakter `--avatar <Pfad zum rigged Mixamo-GLB>` ergänzen. Der lokale Test verwendet das eigens generierte Meshy-Modell aus Rigging-Auftrag `01a2c37b-e37d-77b1-899f-d2b2a66e9459`. Das GLB liegt im lokalen Projektordner `.codex/dj-pilot-v2/performer-rig.glb`. Die Szene bindet das Arm- und Fingerrig an die Bewegungsziele und packt die Texturen in die Blender-Datei.

Die gesamte Controller-Topologie und ihre Beschriftung sind zum DJ ausgerichtet. Der Crossfader liegt auf der DJ-Seite vor dem EQ. Der Build prüft diese Orientierung und transformiert alle Handziele zusammen mit dem Controller.

## Visuelle Abnahme

Das große Club-DJ-Bild im Miro-Frame dient als verbindliche Referenz für Charakter, Material, Kamera und das vollständige Layout. Es zeigt zwei Jogwheels, Pads, Cue-Tasten, Kanal-Fader, EQ-Bänke und den Crossfader an der DJ-seitigen Kante. Die drei animierten Elemente bilden den ersten Funktionsumfang und bleiben Teil des vollständigen Modells.

Vor der visuellen Freigabe den gesamten Bewegungsablauf aus Bedienperspektive und einer seitlichen Kamera prüfen. Arme müssen über Schulter, Ellbogen und Handgelenk durchgehend plausibel verbunden bleiben. Der Griff soll jeden Regler sichtbar mit passenden Fingern treffen, während Hände und Arme Abstand zu Körper und Pult halten. Ein animierter Stellvertreter dient der Funktionsprüfung. Die Bildreferenz legt den Anspruch für den visuellen Ausbau fest.

## Nachweis

- Der Crossfader übersetzt absolute MIDI-Werte in eine lineare Bewegung. Die linke Hand folgt der Faderkappe.
- Der EQ-Regler übersetzt absolute MIDI-Werte in maximal 270 Grad Drehweg. Die rechte Hand dreht mit.
- Die linke Hand drückt Deck-Cue. Sowohl `note_off` als auch `note_on` mit Velocity 0 lösen die Taste.
- Der Build prüft Werte der drei Bedienelemente in der gespeicherten Zeitleiste und bricht bei einem unerreichbaren Handziel ab.

Der Pilot spielt eine vorberechnete Timeline ab. Echte MIDI-Zuordnung, paralleler Empfang mit Traktor, Audio-Zeitbezug und Streaming-Integration sind gesonderte Prüfschritte. [Hardwaretest](dj-hardware-probe.md) · [Miro-Vorplanung](https://miro.com/app/board/uXjVE_W1lTU=/?moveToWidget=3458764694482261744)
