# Rubicon – Build 17 (C64-Crack)

Eigener Crack von **Rubicon** (21st Century Entertainment, 1991) für den Commodore 64.
Grundlage sind die archivierten PAL-Abbilder beider Diskettenseiten aus der
C64 Preservation Project 10th Anniversary Collection. Der ursprüngliche Ladeweg und
die Schutzabfragen (CIA-/Timer-, Loaderbyte- und Prüfsummenabhängigkeiten) sind
ersetzt. Das Spiel lädt mit Krills IRQ-Lader, alle 56 Spielsegmente liegen als normale,
Dali-gepackte Dateien auf zwei Standard-D64 mit 35 Spuren.

Fremde Crackimplementierungen oder Internet-Tipps zur Protection wurden nicht verwendet.

## Disketten

| Datei | Inhalt |
|-------|--------|
| `Disketten/Rubicon_Build17_Seite_A_35T.d64` | Disk A: Startprogramm, Trainermenü, DOCS, Spielsegmente |
| `Disketten/Rubicon_Build17_Seite_B_35T.d64` | Disk B (bytegleich zur Build-15-Disk B) |
| `DOCS.prg` | Die fünfseitige Kurzanleitung als eigenständiges Programm |

**Start:** Disk A einlegen, `LOAD"RUBICON",8,1` und `RUN`, Joystick in Port 2.
Bei `INSERT SIDE B` die Disk B einlegen, das Spiel setzt dann von selbst fort.

## Trainer und Hotkeys

- Startmenü: 1/2/3 schalten unendliche Leben, unendliche Energie und den
  Level-1-Jetpack-Bonus (alle anfangs OFF). D öffnet die Anleitung.
- ← (Pfeil links oben): Levelskip, der letzte Level führt ins Ending.
- F1: Energie einmalig auffüllen.
- F3: Unverwundbarkeit ein/aus, bleibt über Levelwechsel erhalten.

Die vollständige Beschreibung mit Dateiliste, Speicherbereichen, Schutzanpassungen
und Prüfumfang steht in [`README_DE.txt`](README_DE.txt).

## Nachbau

Das Verzeichnis `Nachbau/` erzeugt beide Build-17-D64 bytegenau aus den enthaltenen
dekodierten Spielsegmenten, dem gespeicherten Startzustand und den Quellen.

Voraussetzungen: Python 3, C-Compiler, make, perl, awk, cc65 und ACME. Die Quellen von
Dali, Krill und py65 liegen samt Lizenzen bei. VICE/c1541 ist optional.

```sh
cd Nachbau
python3 verify_package.py
python3 rebuild.py --work /absoluter/neuer/arbeitsordner
```

Werkzeugpfade lassen sich mit `--ca65`, `--ld65`, `--ar65`, `--acme` und `--c1541`
angeben, `--help` zeigt alle Optionen. Der Arbeitsordner muss neu sein und außerhalb
des Repos liegen. Details: `Nachbau/README_DE.txt` und `Nachbau/THIRD_PARTY_NOTICES.md`.

## Aufbau des Repos

| Pfad | Inhalt |
|------|--------|
| `Disketten/` | Freigegebene Build-17-Images |
| `Nachbau/` | Quellen, Eingaben, Drittkomponenten und Skripte für den bytegenauen Nachbau |
| `Nachweise/Freigabe/` | Abnahme- und Prüfberichte von Build 17 |
| `Historie/Verworfene_Gruppierung_Build16/` | Verworfener Gruppierungsversuch aus Build 16 |
| `Trainervergleich/` | Vergleich mit Trainermenüs anderer Releases (nur Bildschirmfotos und Notizen) |
| `Originale/` | Herkunftsangaben und Hashes der Originalabbilder (Abbilder selbst nicht enthalten) |
| `MANIFEST.json`, `SHA256SUMS`, `PATH_MAP.json` | Paketmanifest, Prüfsummen und Zuordnung der Belegpfade |

## Nicht im Repo enthalten

Die Originalabbilder (G64/NBZ), das Build-13-Archiv und der umfangreiche
Arbeitsbestand unter `Nachweise/workspace` (VICE-Aufzeichnungen, ca. 200 MB) bleiben
lokal. `SHA256SUMS` und `MANIFEST.json` listen deshalb auch Dateien, die hier fehlen.

## Credits

- Originalspiel: 21st Century Entertainment, 1991.
- Loader by Krill (r194, Gunnar Ruthenberg).
- Dali von Tobias Bindhammer, basierend auf Salvador von Emmanuel Marty.
- Drittkomponenten behalten ihre eigenen Lizenzen (`Nachbau/licenses`, `Nachbau/third_party`).

Dieses Repo enthält keine Lizenz für das Originalspiel. Es ist ein Hobby- und
Erhaltungsprojekt.
