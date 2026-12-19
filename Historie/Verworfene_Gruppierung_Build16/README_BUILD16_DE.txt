RUBICON C64 – BUILD 16
Krill-IRQ-Lader, Dali-Kompression, zwei normale 35-Track-D64

Build 16 gruppiert zusätzlich die sinnvoll zusammen ladbaren Dateien auf
Seite B. Dort stehen jetzt 42 statt 51 normale PRG-Dateien im Directory.
Der Platzbedarf sinkt einschließlich des neuen Kopier-/Erhaltungscodes von
594 auf 590 Datenblöcke. Der 318-Byte-Hotkeykern aus Build 15 bleibt bytegleich.

START UND DISKWECHSEL

Die zusammengehörige Disk A von Build 16 einlegen:
  LOAD"RUBICON",8,1
  RUN

Im Startmenü schalten 1/2/3 die bisherigen Optionen für unendliche Leben,
unendliche Energie und den Level-1-Jetpack-Bonus. Alle beginnen auf OFF.
Den Jetpack muss man weiterhin einsammeln. SPACE, RETURN oder Joystick-FIRE
startet das Spiel; gespielt wird mit Joystick an Port 2.

Bei INSERT SIDE B die zugehörige Disk B von Build 16 einlegen. Krill sucht die
angeforderte normale Datei und setzt nach ihrem Erscheinen ohne FIRE oder
andere Taste fort. Der Hinweis bleibt während des Wartens sichtbar und
verschwindet nach dem ersten erfolgreichen B-Ladevorgang, bevor dessen
Grafikdaten ersetzt werden. A und B bitte als zusammengehöriges Paar verwenden.

HOTKEYS WÄHREND DES SPIELS

←   Levelskip mit der Pfeil-nach-links-Taste ganz links oben am C64.
    Cursor-links löst keinen Skip aus. Gehaltene Tasten lösen nicht wiederholt
    aus; der nächste Skip braucht einen neuen Druck. Der letzte Level führt
    über den ursprünglichen Abschlussweg ins Ending.
F1  Energie des lebenden Spielers einmalig auf 28 auffüllen, ausstehenden
    normalen Schaden löschen und die Energieanzeige vollständig erneuern.
    Gehaltenes F1 friert die Energie nicht ein.
F3  Unverwundbarkeit ein-/ausschalten. Der Code filtert normalen Schaden und
    erzwungene Tode und berücksichtigt die lokal gefundenen besonderen
    Gruben-/Kontakt-/Fang-/Zeitlimitpfade. Bewegung, Gegneranimationen und
    Fortschrittsbedingungen laufen weiter. F3 füllt die Energie nicht nach
    und ist keine Wiederbelebung einer bereits begonnenen Todessequenz.

F3 bleibt über Levelwechsel erhalten; ein neues Spiel beginnt mit F3 OFF.
Die ursprüngliche Pause bleibt bestehen: RUN/STOP drücken, loslassen, dann
mit Joystick-FIRE fortsetzen. Die Hotkeys arbeiten nicht in der Pause.

Der Hotkey-/Unverwundbarkeitskern umfasst weiterhin 318 Bytes. Hinzu kommt in
Build 16 ein 163-Byte-Helfer ausschließlich für die Dateigruppierung. Beides
liegt zusammenhängend in der bestehenden Datei 05-1. Es gibt keine zusätzliche
Trainerdatei und keine duplizierten Dateien für Optionskombinationen.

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

Datei       Bytes   Blöcke   Inhalt
RUBICON     7.602      30    Startprogramm, Trainermenü und Krill-Installer
BASE        9.318      37    Gepackter Original-Startzustand mit Startkorrekturen
DOCS        1.870       8    Eigenständig startbare, fünfseitige Kurzanleitung
01-0        4.461      18    Farbiges Titel-/Ladebild
02-0        9.649      38    Gemeinsam gepackte ursprüngliche Engine-Segmente

02-0 enthält die vier ursprünglichen Teilsegmente des logischen Ladevorgangs 02:
Spieler-/Animationssprites, gemeinsame Hilfsroutinen, weitere Grafik-/Anzeige-
daten und Hauptspielcode. Ein kurzer Kopierer verteilt sie nach dem Laden an
ihre ursprünglichen Adressen und stellt den temporären Speicher wieder her.
BASE, 02-0 und DOCS sind bytegleich zu Build 15. RUBICON enthält die angepassten
Dateizähler für Seite B; seine Dateigröße und Blockzahl bleiben unverändert.

NEUE GRUPPIERUNG AUF DISK B

Bereich                 Dateien 15→16   Blöcke 15→16   Änderung
Gemeinsame Datei 05           2→2             6→7     Gruppenhelfer in 05-1
Übergang 06                  3→2            20→19    Zwei untere Bereiche vereint
Level 1, erste Hälfte A1     7→4            66→64    Große Daten und Minidaten gruppiert
Level 2, erste Hälfte B1     4→3            66→66    Große Leveldaten gruppiert
Level 3, erste Hälfte C1     7→4            67→65    Große Daten und Minidaten gruppiert
Level 5, erste Hälfte E1     4→3            69→69    Große Leveldaten gruppiert
Alle übrigen Bereiche      24→24          300→300   Bisherige Aufteilung
Gesamt                     51→42          594→590

Die konkreten Zusammenfassungen gegenüber Build 15 sind:

Neue Datei    Bisherige Teilsegmente       Inhalt / Ziel nach dem Laden
06-1          06-1 + 06-2                   Übergangscode/-daten $1800..$2FFE
A1-0          A1-0 + A1-1                   Leveldaten $6880..$BFFF
A1-3          A1-2 + A1-3 + A1-4             Drei kleine Level 1-Bereiche
B1-0          B1-2 + B1-0                   Leveldaten $6880..$BFFF
C1-0          C1-6 + C1-0                   Leveldaten $68C0..$BFFF
C1-3          C1-3 + C1-4 + C1-5             Drei kleine Level 3-Bereiche
E1-0          E1-3 + E1-0                   Leveldaten $6880..$BFFE

Die übrigen Teilsegmente innerhalb dieser logischen Gruppen erhalten passende
fortlaufende Dateinamen. Die vollständige Zuordnung jedes Originalsegments
zu seiner sichtbaren Datei, ursprünglichen Zieladresse und gegebenenfalls
temporären Ladeadresse steht in build/b_group_manifest.json sowie
build/segment_mapping.json. Keine Datei enthält versteckte separat indizierte
Ladesegmente; jede Gruppe ist ein gewöhnlicher sichtbarer DOS-PRG mit einem
Dali-Datenstrom. Es gibt keine IFFL-Dateien und keine versteckten Datensektoren.

Die jeweils drei sehr kleinen A1-/C1-Segmente benötigen gemeinsam nur einen
Block statt drei. Das spart zusammen vier Blöcke.06 spart einen weiteren;
der zusätzliche Gruppenhelfer vergrößert 05-1 um einen Block. Daraus ergeben
sich vier eingesparte Blöcke netto. Die großen Mapgruppen ordnen das Directory,
ohne durch die Blockrundung selbst zusätzliche Blöcke einzusparen.

SPEICHER UND IRQ-LADEN

Der Gruppenhelfer liegt bei $1439..$14DB, direkt hinter dem unveränderten
Hotkeykern. Bis zur bekannten Grenze $156E bleiben 146 Bytes frei. Er verwendet
den bereits vorhandenen Rückkehrrahmen des Loaderaufrufs und benötigt keinen
zusätzlichen Stack. Er verwendet keine Zeropage-Hilfsbytes und schreibt keine
I/O-Register; der ursprüngliche IRQ-Zustand bleibt erhalten.

Die kleinen Gruppen werden vorübergehend ab $1600 geladen. A1 endet exklusiv
bei $174A, C1 bei $178F. Der aktive Übergangscode beginnt erst bei $1800 und die
Übergangsmusik liegt bei $E000. Nach dem Laden werden die Nutzbytes an ihre
ursprünglichen drei Zielbereiche kopiert. Anschließend überschreibt der
normale A2-/C2-Ladevorgang den gesamten benutzten Puffer bei bereits gesetztem
ursprünglichem SEI. Die frühere Prototypadresse $156E wurde bewusst auf $1600
verlegt, damit auch C2 ab $15ED den gesamten benutzten Puffer überdeckt.

Bei den großen Gruppen wird das gespeicherte Leben $AEFF vor dem Laden
gesichert und danach wiederhergestellt. Bei E1 gilt dies für die komplette
28-Byte-Lücke $AEE4..$AEFF. Die neuen Daten beiderseits der Lücke bleiben dabei
unverändert. D1 wird weiterhin getrennt geladen, weil dort eine 3328-Byte-Lücke
liegt, deren vorhandene Daten mit dieser kleinen Speicherreserve nicht
vollständig gesichert werden könnten.

Die neue 06-Datei füllt die 66 Byte zwischen $1B3E und $1B7F. Der neue Code endet
mit RTS bei $1B3D, die nächsten Grafikdaten beginnen bei $1B80. Keiner der drei
ursprünglichen Speicher-Swaps verwendet die Lücke. Beim Laden ist der alte
Levelcallback bereits durch den gemeinsamen Exit-Code ersetzt. Diese
Lebensdauerentscheidung ist mit lokalen Originalbytes dokumentiert;
die separate native Gruppenprüfung bleibt als eigener Nachweis erforderlich.

Die während des Spiels veränderten Daten $6000..$67F7 werden durch diese
Gruppierung nicht als vermeintlich konstante Daten überschrieben.
Krill bleibt r194 mit Dali-v0.3 und IRQ-Laden; das neue Layout benötigt kein
Laden unter $D000..$DFFF und ändert die bestehende Loaderkonfiguration nicht.

KAPAZITÄT

Beide Images haben genau 35 Tracks und jeweils 174.848 Bytes.
Disk A:131 belegte Datenblöcke, 533 frei.
Disk B:590 belegte Datenblöcke, 74 frei.
Alle 47 Nutzdateien beider Seiten sind im normalen Directory sichtbar.

131 + 590 = 721 Datenblöcke. Eine normale 35-Track-D64 bietet 664 Datenblöcke;
die Fassung liegt damit weiterhin 57 Blöcke darüber und benötigt zwei D64.

Auch das zusätzliche reine Größenexperiment, alle logischen B-Dateien jeweils
zusammenhängend zu komprimieren, ergab nur 457 weniger Dateibytes und 575
B-Blöcke ohne notwendigen Zusatzcode. Eine sichere Laufzeitbelegung für diese
großen Puffer wurde nicht behauptet. Zusammen mit A wären dies immer noch 706
Blöcke. Gruppieren allein begründet deshalb keine Ein-Disk-Version.

PRÜFUNGEN – NACH BUILD GETRENNT

Build 16, bereits durchgeführt:
- Alle sieben neuen Gruppen wurden mit dem echten generischen 6510-Dali-
  Depacker vollständig entpackt und bytegenau verglichen. Die ursprünglichen
  Nutzdaten und ihre Zieladressen sind im Gruppenmanifest einzeln aufgeführt.
- Der tatsächlich gebaute 163-Byte-Wrapper wurde in 200 isolierten 6502-Fällen
  geprüft, einschließlich aller fünf X1-Selektoren, verschiedener Speicher-
  und Lebenswerte sowie aller I/D/V-Kombinationen. Die vorgesehenen Zielbytes,
  $AEFF und die komplette E1-Lücke stimmen. Registervertrag und bestehender
  Stackrahmen bleiben erhalten; kein zusätzlicher Stack und keine Zeropage-
  oder I/O-Schreibzugriffe. Das ist ein CPU-Test mit modelliertem Loaderrückweg,
  kein nativer Musik-/IRQ-Lauftest.
- Alle 47 Dateien wurden zusätzlich mit c1541 über das normale DOS-Directory
  aus den finalen Images gelesen und gegen ihre Builddateien verglichen.
  VALIDATE meldet für beide privaten Imagekopien 00, OK. Die Images bleiben
  durch VALIDATE bytegleich. Dateien, BAM und Blockketten sind konsistent.
- Der 318-Byte-Hotkeykern ist exakt derselbe wie in Build 15. Die aktuellen
  Build-15-Images und alle übernommenen Build-15-Quellen blieben unverändert.

Zusätzlich ist ein sauberer vollständiger Quellnachbau von Build 16
erfolgreich: Alle 56 ursprünglichen Dali-Streams und beide endgültigen
D64-Images wurden bytegleich reproduziert. Der anschließende erneute
DOS-Vergleich aller 47 Dateien ist ebenfalls bestanden. Dieser Nachbau
prüft die Reproduzierbarkeit der Dateien; er ersetzt keinen Spieldurchlauf.

Build 16, separat noch zu bestätigen:
- Frischer nativer Start mit dem endgültigen A/B-Paar, alle neuen Gruppen,
  laufende Original-IRQs/SID-Zugriffe während Laden und Kopieren sowie exakte
  Wiederherstellung der tatsächlichen Laufzeitlücken.
- Ein vollständiger natürlicher Durchgang aller fünf Level bis Ending und
  Menü-Rückkehr mit genau diesen Build-16-Images. Eine Skipkette ersetzt diesen
  Durchspielnachweis nicht. Auch sämtliche besonderen Invincibility-Gefahren
  werden durch die isolierte Gruppenprüfung allein nicht spielerisch abgedeckt.

Build 15, bestehende separate Nachweise:
Frischer Start, DOCS-Aufruf aus dem Menü und Rückkehr, alle vier Engineziele
und Wiederherstellung des temporären A-Speichers, automatischer Seitenwechsel
ohne Eingabe, rechtzeitiges Ausblenden des Diskprompts und Originalmenüwechsel
sind nativ geprüft. Echte Musik-IRQ-Aufrufe und SID-Schreibzugriffe wurden beim
gruppierten 02-Laden, Kopieren, Restaurieren und beim Warten auf B beobachtet.
Das ist ein Ausführungsbeleg; eine aufgenommene Tonspur wurde nicht bewertet.

Der native Build-15-Hotkeytest erreicht mit fünf Levelskips das vollständige
Ending, die normale Menü-Rückkehr und einen Neustart. F1/F3, gehaltene Tasten,
Cursor-Abgrenzung und F3-Neustartreset sind dort geprüft. Die Skipkette ist
kein vollständiges Durchspielen. Ihre dokumentierten Test-Erwartungsfehler
bleiben im Rohprotokoll erhalten und wurden nicht als bestandene Aktionen
umbenannt. Die neue Build-16-Dateigruppierung ist durch diesen 15-Test nicht
automatisch nativ geprüft.

DOCS ist bytegleich zum bereits separat geprüften eigenständigen Programm;
dieser Nachweis umfasst alle fünf Seiten, Vor-/Zurückblättern einschließlich
Wrap und RETURN zu BASIC.

Build 13, historischer Durchspielnachweis:
release_final13/root_acceptance.json bindet die damaligen Images und die
abgenommene 40-teilige natürliche Beobachtungskette aller fünf Level mit Ending
und Menü-Rückkehr. Alle Trainer waren aus; kein Tod und kein Gameplay-Rewind
wurden im akzeptierten Pfad beobachtet. Dieser 13-Beleg wird nicht als
vollständiger Durchlauf der neuen Build-16-Fassung ausgegeben.

Native Prüfumgebung der bisherigen Belege: VICE 3.9/x 64sc, PAL, 1541 mit
True-Drive-Emulation und normalen externen Eingaben. Echte Hardware und NTSC
sind dadurch nicht abgedeckt. Die Implementierung beruht auf lokaler Analyse;
fremde Crackimplementierungen oder externe Protectiontipps wurden nicht benutzt.

WICHTIGE BELEGE IM PROJEKT

Build 16:
  integration_grouped16/build/build_result.json
  integration_grouped16/build/b_group_manifest.json
  integration_grouped16/build/segment_mapping.json
  integration_grouped16/build/source_changes.json
  integration_grouped16/groups/lifetime_audit.json
  integration_grouped16/groups/original_lifetime_excerpt.asm
  integration_grouped16/built_wrapper_check/result.json
  integration_grouped16/directory_check/result.json
  release_final16/rebuild_work/rebuild_result.json

Vorherige Builds, ausdrücklich getrennt:
  integration_hotkeys/startup15_off/result.json
  integration_hotkeys/hotkey_native15/native_result.json
  integration_hotkeys/diskchange/native15/result.json
  integration_hotkeys/diskchange/native15/visual-review.json
  integration_hotkeys/docs/native_run14/result.json
  release_final13/root_acceptance.json

SHA-256 DER HIER BESCHRIEBENEN BUILD16-IMAGES

A 8766fb6d4472cbe3c1d8e5de1cd87e2e15705446bd32a8ee60d2884d00c5347d
B 7e8d744b63a5a4842450b1b6d881e8404ffb1209803456c3fe347ee8b85f03aa
DOCS b0cf8435d2705d0e0d4afcb1220ba997b4fc3e7a52e48535cb4cc68f1d5dc50a
318-Byte-Hotkeykern
  09f3c21223e5cde9becd19b80cade9295e9572dda70120063e18bd8a01dec662
163-Byte-Gruppenhelfer
  558c9f18f1992758db5a137810dad202bdcfdccfa359f09a3b947c87d2aa0acf

BUILD16_NATIVE_GROUPS: Offen; unabhängige native Prüfung separat vorgesehen.
BUILD16_FULL_PLAYTHROUGH: Offen; vollständige natürliche Spielroute dieses Builds noch nicht abgenommen.
BUILD16_FINALSTATUS: CPU-/Codec-/DOS-Prüfungen und bytegleicher Quellnachbau bestanden; keine vollständige 100%-Freigabe für Build 16; full_playthrough=false.
