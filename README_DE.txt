RUBICON C64 – BUILD 17
Krill-IRQ-Lader, Dali-Kompression, zwei normale 35-Track-D64

Build 17 verwendet wieder alle 56 ursprünglichen Spielsegmente als einzelne,
normal sichtbare Dateien. Die zusätzliche Gruppierung auf A und B wurde
verworfen: Zwei eingesparte A-Blöcke beziehungsweise vier B-Blöcke rechtfertigen
den zusätzlichen Kopier- und Erhaltungscode nicht. Hotkeys, DOCS und der
automatische Diskwechsel bleiben erhalten. Die wirkungsvolle Kompression
des Startprogramms bleibt ebenfalls bestehen.

AUSGANGSMEDIEN UND SCHUTZANPASSUNGEN

Als Ausgangsmaterial wurden die archivierten PAL-G64-/NBZ-Abbilder beider
Seiten aus der C64 Preservation Project 10th Anniversary Collection benutzt:
  https://archive.org/details/C64_Preservation_Project_10th_Anniversary_Collection
Die vier unveränderten Originaldateien samt Downloadquelle und SHA-256 sind
im Archiv unter Originale enthalten. Sie stammen aus derselben Sammlung;
eine eigene neue Flux-Auslesung oder unabhängige physische Authentifizierung
der Originaldiskette wird nicht behauptet.

Die Anpassung umfasst den ursprünglichen Ladeweg und später ausgeführte
CIA-/Timer-, Loaderbyte- und Prüfsummenabhängigkeiten. Die lokal begründeten
Änderungsstellen mit Originalbytes, Ersatzbytes und Belegen stehen in den
Patchmanifesten. Acht Schutz-/Kompatibilitätsänderungsstellen sind dabei
nicht mit acht unabhängigen Kopierschutzsystemen gleichzusetzen. Die
Behauptung, Rubicon habe den stärksten Spielschutz überhaupt, wurde nicht
durch externe Schutzanalysen überprüft. Fremde Crackimplementierungen oder
Internet-Tipps zur Protection wurden für die Umsetzung nicht verwendet.

START UND DISKWECHSEL

Die Disk A von Build 17 einlegen:
  LOAD"RUBICON",8,1
  RUN

Im Startmenü schalten 1/2/3 die Optionen für unendliche Leben, unendliche
Energie und den Level-1-Jetpack-Bonus. Alle beginnen auf OFF. Den Jetpack
muss man weiterhin einsammeln. SPACE, RETURN oder Joystick-FIRE startet
das Spiel; gespielt wird mit Joystick an Port 2.

Bei INSERT SIDE B die mitgelieferte Disk B einlegen. Krill sucht die
angeforderte normale Datei und setzt nach ihrem Erscheinen ohne FIRE oder
andere Taste fort. Der Hinweis bleibt während des Wartens sichtbar und
verschwindet nach dem ersten erfolgreichen B-Ladevorgang, bevor dessen
Grafikdaten ersetzt werden. Die beiden Images sind als Paar vorgesehen.
Disk B ist außerdem bytegleich zur bisherigen Build-15-Disk B.

HOTKEYS WÄHREND DES SPIELS

←   Levelskip mit der Pfeil-nach-links-Taste ganz links oben am C64.
    Cursor-links löst keinen Skip aus. Gehaltene Tasten lösen nicht
    wiederholt aus; der nächste Skip braucht einen neuen Druck. Der letzte
    Level führt über den ursprünglichen Abschlussweg ins Ending.
F1  Energie des lebenden Spielers einmalig auf 28 auffüllen, ausstehenden
    normalen Schaden löschen und die Energieanzeige vollständig erneuern.
    Gehaltenes F1 friert die Energie nicht ein.
F3  Unverwundbarkeit ein-/ausschalten. Der Code filtert normalen Schaden
    und erzwungene Tode und berücksichtigt die lokal gefundenen besonderen
    Gruben-/Kontakt-/Fang-/Zeitlimitpfade. Bewegung, Gegneranimationen und
    Fortschrittsbedingungen laufen weiter. F3 füllt die Energie nicht nach
    und ist keine Wiederbelebung einer bereits begonnenen Todessequenz.

F3 bleibt über Levelwechsel erhalten; ein neues Spiel beginnt mit F3 OFF.
Die ursprüngliche Pause bleibt bestehen: RUN/STOP drücken, loslassen, dann
mit Joystick-FIRE fortsetzen. Die Hotkeys arbeiten nicht in der Pause.

Der gemeinsame Hotkey-/Unverwundbarkeitscode umfasst unverändert 318 Bytes
und liegt in der bestehenden Datei 05-1. Es gibt dafür keine zusätzliche
Trainerdatei und keine duplizierten Dateien für Optionskombinationen.
Der zusätzliche 163-Byte-Gruppenhelfer aus Build 16 ist nicht enthalten.

SPIELANLEITUNG / DOCS

DOCS ist eine eigene normale PRG-Datei auf Disk A und unabhängig vom Spiel
ladbar:
  LOAD"DOCS",8,1
  RUN

D öffnet dieselbe Anleitung aus dem Startmenü und kehrt anschließend dorthin
zurück. Im Viewer: SPACE nächste Seite, B vorherige Seite, RETURN beenden.
Die fünf Seiten behandeln Mission, Bedienung, Anzeigen, Diskfassung und
Hotkeys. Es ist eine neu formulierte Kurzanleitung auf Grundlage der
Retro-Games-Spielhilfe und lokal geprüfter Spielbedienung. Ein Scan der
ursprünglichen gedruckten Anleitung wird damit nicht behauptet.
Quelle der allgemeinen Spielinformationen:
  https://retrogames.biz/games/c64/rubicon/

DATEIEN AUF DISK A

Datei       Bytes   Blöcke   Inhalt / ursprünglicher Zielbereich
RUBICON     7.444      30    Startprogramm, Trainermenü und Krill-Installer
BASE        9.315      37    Gepackter Anfangszustand mit Startkorrekturen
DOCS        1.870       8    Eigenständig startbare, fünfseitige Kurzanleitung
01-0        4.461      18    Farbiges Titel-/Ladebild, $5818..$7F3F
02-0        2.310      10    Gemeinsame Engine-/Spieldaten, $3000..$41FE
02-1          730       3    Gemeinsame Hilfsroutinen, $FB00..$FFFD
02-2        4.245      17    Gemeinsame Engine-/Spieldaten, $8000..$9FFF
02-3        2.454      10    Hauptspielcode, $0506..$0FFF
Gesamt                 133

Die Bytezahlen sind die tatsächlichen Dateigrößen einschließlich des
jeweiligen PRG-/Dali-Headers. Alle vier 02-Dateien werden unmittelbar an
ihre ursprünglichen Zieladressen entpackt. Es gibt keinen zusammenhängenden
ENGINE-Puffer und keinen nachgeschalteten Verteiler oder Restaurierer.
Die weiteren Level-, Menü- und Ending-Dateien liegen auf Disk B.

DATEIEN AUF DISK B

Auf B bleiben alle 51 bisherigen Dateien einzeln. Es gibt keine neue
A1-/B1-/C1-/E1-Mapgruppe, keine kleinen A1-/C1-Sammeldateien und keine
zusammengefasste 06-Datei. Die vollständige Zuordnung der 56 Spielsegmente
beider Seiten mit Dateinamen, Zieladresse, Größe und Hash steht in
build/segment_mapping.json. Jeder Nutzdatenteil ist über einen normalen
DOS-Directoryeintrag sichtbar; es gibt keine versteckten Ladesektoren oder
IFFL-Dateien.

KOMPRESSION UND VERWORFENE GRUPPIERUNG

Die 56 Spielsegmente und BASE bleiben mit Dali gepackt. RUBICON bleibt als
selbstentpackendes Dali-SFX gespeichert: 14.176 Bytes beziehungsweise
56 DOS-Blöcke ungepackt werden zu 7.444 Bytes beziehungsweise 30 Blöcken.
Das spart 26 Blöcke ohne eine neue Gruppierung der Spielsegmente.

Der verworfene A-Versuch hatte 131 statt 133 Blöcke benötigt. Dafür waren
ein 186-Byte-Helfer, ein temporärer gemeinsamer Ladebereich und zusätzliche
Kopier-/Restaurierungsschritte nötig. Der verworfene B-Versuch sparte netto
vier Blöcke, benötigte aber einen weiteren 163-Byte-Helfer und zusätzliche
Kopier-/Speichersicherungslogik. Build 17 enthält beide Helfer nicht.
Es wird daraus keine gemessene Ladezeit- oder Geschwindigkeitsaussage abgeleitet.

Der Adapter ist wieder bytegleich zur getesteten Build-13-Fassung:
02 lädt seine vier Einzelfiles, und der Energietrainer schreibt nach diesem
Ladevorgang direkt nach $0736. Der originale BASE-Aufruf bei $1CC7 ist
wieder JSR $0120. Der übrige automatische Seitenwechsel bleibt unverändert.

Stage2 benötigt nur noch 453 Bytes. Das Startprogramm kopiert daher zwei
Seiten nach $E000..$E1FF statt vier; der frühere E200-Gruppenhelfer entfällt.
Krills Resident und Laufwerkscode sowie der 318-Byte-Hotkeykern und DOCS
sind unverändert. Die Loaderkonfiguration bleibt Krill r194 mit Dali v0.3
und IRQ-Laden. Der ursprüngliche Musikcode wird beibehalten.

KAPAZITÄT

Beide Images haben genau 35 Tracks und jeweils 174.848 Bytes.
Disk A: 8 Dateien, 133 belegte Datenblöcke, 531 frei.
Disk B: 51 Dateien, 594 belegte Datenblöcke, 70 frei.
Alle 59 Nutzdateien beider Seiten sind im normalen Directory sichtbar.

133 + 594 = 727 Datenblöcke. Eine normale 35-Track-D64 bietet 664 Datenblöcke;
diese Fassung liegt damit 63 Blöcke darüber und benötigt zwei D64.
Die geringe zusätzliche Ersparnis der verworfenen Gruppierungen hätte
daran nichts geändert.

Die aktuellen Dateien enthalten zusammen 177.314 Bytes. Selbst wenn beim
bloßen Zusammenhängen dieser unveränderten gepackten Bytes alle Restplätze
der letzten Dateiblöcke entfielen, wären noch mindestens 699 Datenblöcke
nötig. Es fehlen bereits auf reiner Nutzdatenebene 8.658 Bytes gegenüber
664 x 254 Bytes. Das ist eine Rechnung für die vorliegenden Dateien, keine
Behauptung über jede denkbare neue Kompression oder einen Spielumbau.
Die genaue Rechnung mit allen 59 Einzeldateien steht in
release_final17/capacity_analysis.json.

PRÜFUNGEN – NACH BUILD GETRENNT

Build 17, bereits durchgeführt:
- Alle 56 ursprünglichen Spielsegmente sind im Mapping einzeln erfasst.
  Neu erzeugte gepatchte Dali-Streams wurden mit dem generischen
  6510-Dali-Depacker vollständig entpackt und bytegenau verglichen.
- Alle 59 Dateien wurden mit c1541 über das normale DOS-Directory aus den
  endgültigen Images gelesen und gegen ihre Builddateien verglichen.
  VALIDATE meldet für beide privaten Imagekopien 00, OK. Die Images bleiben
  durch VALIDATE bytegleich; Dateien, BAM und Blockketten sind konsistent.
- Die komplette Disk B, der 318-Byte-Hotkeykern und DOCS sind bytegleich
  zu Build 15. Der 158-Byte-Adapter ist bytegleich zu Build 13.
- BASE unterscheidet sich von Build 15 ausschließlich durch die zwei
  zurückgesetzten Adressbytes des ursprünglichen JSR bei $1CC7. Der
  31-Byte-Autodisk-Hook bleibt unverändert. Stage2 entspricht den ersten
  453 Bytes der bisherigen Initialisierung; Gruppierungscode entfällt.
- Die eingefrorenen Build-15- und Build-16-Images bleiben unverändert.

Build 17, ebenfalls nativ bestanden:
Zwei unabhängige Kaltstarts mit Menütrainerflags $00 und $C1 erreichen das aktive
erste Level. Alle vier ursprünglichen 02-Dateien (16.887 entpackte Bytes)
sind exakt, einschließlich des Energiepatches bei $C1. Der ursprüngliche
Ladeaufruf und die Rückkehrregister sind erhalten; es gibt keinen Gruppen-
puffer. Automatischer A/B-Wechsel ohne FIRE, fünf DOCS-Seiten und Menü-
Rückkehr sind bestanden. Die 36 normalen Eingabeaudits verändern ausschließlich
Tastatur-/Joystickzustände. Beide Quelldisks und privaten Testkopien sind
unverändert. Der saubere Quellnachbau erzeugt außerdem beide Images exakt
und liest alle 59 Dateien über DOS bytegleich zurück.

Build 17, vollständiger natürlicher Durchgang abgeschlossen und abgenommen:
Ein neuer Kaltstart von genau den hier genannten A-/B-Images hat alle fünf
Level, alle fünf Endgegner, sämtliche vier Levelwechsel, die fünf originalen
Endingbilder und die normale Rückkehr ins Menü vollständig durchlaufen.
Der Name PLAYER wurde mit normalen Joystickrichtungen ausgewählt und per
FIRE bestätigt; der Originalcode schrieb ihn an sein tatsächliches Ziel
$04F9. Anschließend wurde das Originalmenü erreicht und nach weiteren
100.000 neutralen Instruktionen erneut geprüft. Der Score war 24.620.

Dieser aktuelle Durchlauf verwendete einmal F3 ON; sämtliche Menütrainer
blieben OFF. Es gab keine F1-Auffüllung, keinen Levelskip, keinen Gameplay-
Rewind und keinen extern importierten Spielstand. Kein Tod wurde beobachtet;
die erfassten Spielzustände hatten drei Leben und 28 Energie. Die 3.645
normalen Eingabeübergaben sind einzeln auditiert. Die dafür verwendeten
internen Input-Roundtrips erhalten die übrigen Snapshotbytes und die CPU-
Register/Zeit; sie laden keinen früheren Spielverlauf. Beide Quellen und
beide privaten Testdisketten blieben bytegleich. Der Emulator ist beendet.

Root hat unabhängig den echten Kaltstart, die reine Befehlsfolge, die
eins-zu-eins zugeordneten Input-Restores, den monotonen CPU-Zeitverlauf und
74 benannte VSF-Checkpoints gegen ihre vollständigen tatsächlichen Register-
aufzeichnungen geprüft. Die fünf Endgegner hatten zuvor positive Budgets
und erfüllten anschließend die originalen Null-/Unterlaufbedingungen.
Auch die fünf unterschiedlichen Ending-Rückkehrpunkte, der echte
Namenscommit und der neutrale Menüumlauf sind konkret gebunden. Die fünf
sichtbaren Schlussbilder, der Namensprompt, PLAYER und das zurückgekehrte
Rubicon-Menü wurden zusätzlich direkt angesehen.

Ein Level-3-Zwischengegner nutzte nach drei Treffern seinen originalen
Flucht-/Fortschrittspfad mit sieben verbleibenden HP. Dies ist als normaler
Fortschritt dokumentiert und wird nicht als Abschuss gezählt. Alle fünf
Level-Endgegner wurden dagegen regulär besiegt. Ein Host-Werkzeugneustart
während einer lesenden Level-2-Abfrage ließ dieselbe VICE-Sitzung weiterlaufen;
es gab dadurch keinen Spielstandimport oder Verlust von Emulatorzeit.

Dies ist ein vollständiger F3-gestützter Durchlauf, kein neuer trainerloser
Build-17-Durchlauf. Der folgende ältere trainerlose Beleg bleibt separat.
Maßgeblich ist release_final17/root_acceptance.json. Build- und Nachbauberichte
behalten ihren Status vom Erzeugungszeitpunkt vor dem Durchspielen; ihre
damaligen full_playthrough=false-Felder werden nicht rückwirkend verändert.

Build 15, bestehende separate Nachweise:
Frischer Start, DOCS-Aufruf aus dem Menü und Rückkehr, automatischer
Seitenwechsel ohne Eingabe, rechtzeitiges Ausblenden des Diskprompts und
Originalmenüwechsel sind nativ geprüft. Echte Musik-IRQ-Aufrufe und
SID-Schreibzugriffe wurden beim damaligen Laden und beim Warten auf B
beobachtet. Das ist ein Ausführungsbeleg; eine aufgenommene Tonspur wurde
nicht bewertet. Der damals zusätzlich geprüfte A-Gruppenkopierer wird in
Build 17 nicht mehr eingesetzt.

Der native Build-15-Hotkeytest erreicht mit fünf Levelskips das vollständige
Ending, die normale Menü-Rückkehr und einen Neustart. F1/F3, gehaltene
Tasten, Cursor-Abgrenzung und F3-Neustartreset sind dort geprüft. Die
Skipkette ist kein vollständiges Durchspielen. Zusätzlich liegt ein
natürlicher F3-Teildurchgang der Level 1 und 2 ohne Levelskip, Gameplay-
Rewind oder beobachteten Tod vor; beendet wurde er am aktiven Level-3-Start.

DOCS ist bytegleich zum bereits separat geprüften eigenständigen Programm;
dieser Nachweis umfasst alle fünf Seiten, Vor-/Zurückblättern einschließlich
Wrap und RETURN zu BASIC.

Build 13, historischer Durchspielnachweis:
release_final13/root_acceptance.json bindet die damaligen Images und die
abgenommene natürliche Beobachtungskette aller fünf Level mit Ending und
Menü-Rückkehr. Alle Trainer waren aus; kein Tod und kein Gameplay-Rewind
wurden im akzeptierten Pfad beobachtet. Dieser Beleg wird nicht als
vollständiger Durchlauf der neuen Build-17-Fassung ausgegeben.

Native Prüfumgebung der bisherigen Belege: VICE 3.9/x64sc, PAL, 1541 mit
True-Drive-Emulation und normalen externen Eingaben. Echte Hardware und
NTSC sind dadurch nicht abgedeckt. Die Implementierung beruht auf lokaler
Analyse; fremde Crackimplementierungen oder externe Protectiontipps wurden
nicht benutzt.

WICHTIGE BELEGE IM PROJEKT

Build 17:
  integration_final17/build/build_result.json
  integration_final17/build/segment_mapping.json
  integration_final17/build/patch_manifest.json
  integration_final17/build/trainer_manifest.json
  integration_final17/build/base_patch_manifest.json
  integration_final17/build/source_changes.json
  integration_final17/directory_check/result.json
  integration_final17/source_origin.json
  integration_final17/playthrough17_native/result.json
  integration_final17/playthrough17_native/transcript_audit.json
  integration_hotkeys/invulnerability/startup17_check/recording_integrity.json
  release_final17/native_run_review.json
  release_final17/visual_review.json
  release_final17/root_acceptance.json
  release_final17/rebuild_work/rebuild_result.json
  release_final17/capacity_analysis.json

Im Lieferarchiv stehen die aktuellen Images unter Disketten, der saubere
Quellnachbau unter Nachbau und die Abnahme unter Nachweise/Freigabe. PATH_MAP.json
ordnet die ursprünglichen absoluten Belegpfade den Archivdateien zu. Build16
bleibt ausdrücklich als verworfener Gruppierungsversuch unter Historie.

Vorherige Builds, ausdrücklich getrennt:
  integration_hotkeys/startup15_off/result.json
  integration_hotkeys/hotkey_native15/native_result.json
  integration_hotkeys/diskchange/native15/result.json
  integration_hotkeys/diskchange/native15/visual-review.json
  integration_hotkeys/playthrough15_active/result.json
  integration_hotkeys/docs/native_run14/result.json
  release_final13/root_acceptance.json

SHA-256 DER HIER BESCHRIEBENEN BUILD-17-IMAGES

A 7a4c667b83dfcdce8c09806ff5a7c8fc81283df9ef63438ac4b6996610b44e4a
B 38fb978b32704fec31125e625e143b1645856e59cc409bfcf88528d8f767229f
DOCS b0cf8435d2705d0e0d4afcb1220ba997b4fc3e7a52e48535cb4cc68f1d5dc50a
318-Byte-Hotkeykern
  09f3c21223e5cde9becd19b80cade9295e9572dda70120063e18bd8a01dec662

BUILD17_NATIVE_STARTUP: Zwei frische Startfälle $00/$C1 bestanden; siehe startup17_check/recording_integrity.json.
BUILD17_FULL_PLAYTHROUGH: Vollständig abgeschlossen und durch Root abgenommen;
F3 ON, Menütrainer OFF, alle fünf Level samt Ending/Highscore/Menü, ohne Skip/Rewind.
BUILD17_FINALSTATUS: Freigegebene Build-17-Images im beschriebenen PAL/1541-
Emulationsumfang; maßgeblicher vollständiger Beleg in root_acceptance.json.
