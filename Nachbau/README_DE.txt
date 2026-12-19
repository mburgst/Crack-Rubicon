RUBICON BUILD17 – NACHBAU

Dieses Paket erzeugt die beiden Build17-D64 bytegenau aus den enthaltenen
dekodierten Originalsegmenten, dem gespeicherten Startzustand und Quellen.
Der Nachbau führt das Spiel nicht aus. Der Durchspielnachweis liegt separat.

Voraussetzungen: Python3, C-Werkzeuge, make, perl, awk, cc65 und ACME.
Die Dali-, Krill- und py65-Quellen samt Lizenzangaben sind enthalten.
VICE/c1541 ist optional für einen zusätzlichen DOS-Dateivergleich.

Integrität: python3 verify_package.py
Nachbau: python3 rebuild.py --work /absoluter/neuer/arbeitsordner
Werkzeugpfade können mit --ca65, --ld65, --ar65, --acme und --c1541
angegeben werden. --help zeigt sämtliche Optionen.

Der Arbeitsordner muss neu sein und außerhalb dieses Pakets liegen.
Ergebnisse: images/ und rebuild_result.json im Arbeitsordner.
