# Sources and license notices

(English translation of `THIRD_PARTY_NOTICES.md`.)

This staging contains our own project files, data obtained from the game and
several third-party components. No new common license for the whole package is
claimed. The licenses of the tools do not extend to the Rubicon game data.

## Krill Disk Loader, r194

**Loader by Krill. Copyright 2022 Gunnar Ruthenberg.**

The included sources are covered by the terms in the "License" section of
[loader/README](third_party/krill-r194/loader/README). The full text is also
included as [licenses/krill.txt](licenses/krill.txt). It contains the terms for
sources and binaries, the required attribution and the disclaimer. According to
that section, third-party code and the depackers derived from it keep their
original licenses.

Pinned are revision 194 and the upstream fixes already applied in the working
copy. The unchanged files
[provenance.json](third_party/krill-r194/provenance.json) and
[release-goofs.patch](third_party/krill-r194/release-goofs.patch) document this
basis. The sources needed for the build are included with their original headers.

## Dali v0.3 / Bitfire depacker

Dali v0.3 describes itself in its program output as "a zx0-reencoder for bitfire
by Tobias Bindhammer". The local files used come from the Dali directory of the
pinned Krill package; no other version was downloaded for this staging.

`sfx.asm` and Krill's `src/decompress/zx0decomp.s` carry the notice
**Copyright 2021 Tobias Bindhammer** and a complete BSD-style license text with
three conditions. Both source headers are present unchanged. The license text is
also included in
[licenses/dali_sfx_and_krill_depacker.txt](licenses/dali_sfx_and_krill_depacker.txt).
The SFX file is needed to build the host packer; the D64 files use the integrated
Krill depacker and no SFX stubs.

**Limit of what was found:** the local file `dali.c` and the separate codec test
file `dzx0_dali.asm` contain no explicit license or copyright notice themselves.
The existing texts are included; no additional blanket license for these two files
is derived from them. This point is kept visible and has not been replaced by a
newly invented license text.

## Salvador and libdivsufsort

Dali uses Salvador by Emmanuel Marty. Salvador is available under the zlib
license, with the exception named in its own LICENSE for `src/matchfinder.c`
under CC0. The libdivsufsort copy used has a separate license text. All three are
included:

- [Salvador LICENSE](third_party/dali-v03/salvador/LICENSE)
- [zlib license](third_party/dali-v03/salvador/LICENSE.zlib.md)
- [CC0 text](third_party/dali-v03/salvador/LICENSE.cc0.md)
- [libdivsufsort LICENSE](third_party/dali-v03/salvador/src/libdivsufsort/LICENSE)

The original copyright and license headers in the required C/header files were
kept.

## py65 1.2.0

The generic 6510 codec test uses py65 1.2.0. The required Python sources, the
original metadata and the
[BSD license](third_party/py65/py65-1.2.0.dist-info/LICENSE.txt) are included.
Test packages and Python bytecode caches were not copied.

## External tools

cc65/ca65/ld65/ar65, ACME, GCC, GNU Make, Perl, Binutils, VICE and the emulator
ROMs are not shipped as programs or ROM files. The tool versions listed in the
rebuild log describe the external toolchain used. Each tool has to be provided
through your own installation.
