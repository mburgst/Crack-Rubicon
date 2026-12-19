# Quellen und Lizenzhinweise

Dieses Staging enthält eigene Projektdateien, aus dem Spiel gewonnene Daten
und mehrere Drittkomponenten. Eine gemeinsame neue Lizenz für das gesamte
Paket wird nicht behauptet. Die Lizenzen der Werkzeuge werden nicht auf die
Rubicon-Spieldaten übertragen.

## Krill Disk Loader, r194

**Loader by Krill. Copyright 2022 Gunnar Ruthenberg.**

Die beigefügten Quellen stehen unter den Bedingungen im Abschnitt „License“
von [loader/README](third_party/krill-r194/loader/README). Der vollständige
Text ist zusätzlich unter [licenses/krill.txt](licenses/krill.txt) enthalten.
Er enthält die Bedingungen für Quellen und Binärdateien, die erforderliche
Namensnennung und den Haftungsausschluss. Drittcode und die davon abgeleiteten
Depacker behalten laut diesem Abschnitt ihre ursprünglichen Lizenzen.

Gepinnt sind Revision 194 und die bereits im Arbeitsbestand angewendeten
Upstream-Korrekturen. Die unveränderten Dateien
[provenance.json](third_party/krill-r194/provenance.json) und
[release-goofs.patch](third_party/krill-r194/release-goofs.patch) dokumentieren
diese Grundlage. Die für den Build benötigten Quellen einschließlich ihrer
Originalköpfe sind mitgeliefert.

## Dali v0.3 / Bitfire-Depacker

Dali v0.3 bezeichnet sich in seiner Programmausgabe als „a zx0-reencoder for
bitfire by Tobias Bindhammer“. Die verwendeten lokalen Dateien stammen aus
dem Dali-Verzeichnis des gepinnten Krill-Pakets; für dieses Staging wurde
keine weitere Fassung aus dem Internet bezogen.

`sfx.asm` und Krills `src/decompress/zx0decomp.s` enthalten den Copyrightvermerk
**Copyright 2021 Tobias Bindhammer** sowie einen vollständigen
BSD-artigen Lizenztext mit drei Bedingungen. Beide Quellköpfe sind
unverändert vorhanden. Der Lizenztext ist zusätzlich in
[licenses/dali_sfx_and_krill_depacker.txt](licenses/dali_sfx_and_krill_depacker.txt)
enthalten. Die SFX-Datei wird zum Bauen des Host-Packers benötigt; die D64-
Dateien verwenden den integrierten Krill-Depacker und keine SFX-Stubs.

**Fundstellengrenze:** Die lokale Datei `dali.c` und die separate
Codec-Testdatei `dzx0_dali.asm` enthalten selbst keine ausdrückliche Lizenz-
oder Copyrightnotiz. Die vorhandenen Texte werden beigelegt; eine zusätzliche
pauschale Lizenz für diese beiden Dateien wird daraus nicht abgeleitet.
Dieser Punkt ist im lokalen Staging sichtbar gehalten und nicht durch einen
neu erfundenen Lizenztext ersetzt.

## Salvador und libdivsufsort

Dali verwendet Salvador von Emmanuel Marty. Salvador ist unter der
Zlib-Lizenz verfügbar, mit der im eigenen LICENSE genannten Ausnahme für
`src/matchfinder.c` unter CC0. Die verwendete libdivsufsort-Kopie besitzt einen
separaten Lizenztext. Alle drei sind enthalten:

- [Salvador LICENSE](third_party/dali-v03/salvador/LICENSE)
- [Zlib-Lizenz](third_party/dali-v03/salvador/LICENSE.zlib.md)
- [CC0-Text](third_party/dali-v03/salvador/LICENSE.cc0.md)
- [libdivsufsort LICENSE](third_party/dali-v03/salvador/src/libdivsufsort/LICENSE)

Die ursprünglichen Copyright- und Lizenzköpfe in den benötigten C-/Header-
Dateien wurden beibehalten.

## py65 1.2.0

Der generische 6510-Codec-Test verwendet py65 1.2.0. Die benötigten Python-
Quellen, die ursprünglichen Metadaten und die
[BSD-Lizenz](third_party/py65/py65-1.2.0.dist-info/LICENSE.txt) sind enthalten.
Testpakete und Python-Bytecode-Caches wurden nicht mitkopiert.

## Externe Werkzeuge

cc65/ca65/ld65/ar65, ACME, GCC, GNU Make, Perl, Binutils, VICE und die Emulator-
ROMs werden nicht als Programme oder ROM-Dateien mitgeliefert. Die im
Nachbauprotokoll aufgeführten Werkzeugversionen beschreiben die verwendete
externe Toolchain. Die jeweiligen Werkzeuge werden über eine eigene
Installation bereitgestellt.
