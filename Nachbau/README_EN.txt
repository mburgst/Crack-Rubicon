RUBICON BUILD 17 - REBUILD

(English translation of README_DE.txt in this folder.)

This package recreates both build 17 D64 images byte for byte from the
included decoded original segments, the stored initial state and the
sources. The rebuild does not run the game. The playthrough evidence is
kept separately.

Requirements: Python 3, C tools, make, perl, awk, cc65 and ACME.
The Dali, Krill and py65 sources are included together with their licenses.
VICE/c1541 is optional for an additional DOS file comparison.

Integrity check: python3 verify_package.py
Rebuild:         python3 rebuild.py --work /absolute/new/work/folder
Tool paths can be given with --ca65, --ld65, --ar65, --acme and --c1541.
--help shows all options.

The work folder must be new and outside this package.
Results: images/ and rebuild_result.json in the work folder.

Third-party components and their licenses are described in
THIRD_PARTY_NOTICES_EN.md.
