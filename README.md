# Rubicon – Build 17 (C64 crack)

A from-scratch crack of **Rubicon** (21st Century Entertainment, 1991) for the
Commodore 64. It is built from the archived PAL images of both disk sides from the
C64 Preservation Project 10th Anniversary Collection. The original loading path and
the protection checks (CIA/timer, loader-byte and checksum dependencies) are replaced.
The game loads with Krill's IRQ loader, and all 56 game segments are stored as normal,
Dali-packed files on two standard 35-track D64 images.

No other group's crack implementation and no protection tips from the internet were used.

![Trainer menu of the Rubicon crack](docs/trainer-menu.png)

## Build 20 (current version: new game guide)

Images: `Disketten/Rubicon_Build20_*` (checksums in `Disketten/BUILD20-SHA256SUMS`).

- Menu key **D** opens a six-page guide: mission, controls, status panel, start menu, trainer keys
  including F5/F7, disks and loading. SPACE/B, the cursor keys or joystick port 2 turn the page,
  RETURN or fire goes back to the menu with all choices kept. `LOAD"DOCS",8,1` and `RUN` shows the
  same guide without the game. (`DOCS.prg` in the main folder is still the older build 17 guide.)
- Only the files RUBICON and DOCS on disk A differ from build 19; disk B is identical.
- Start program, trainer code and guide are now KickAssembler sources; before the text changes they
  gave exactly the build 19 disks and the old DOCS file.
- Source, build and test: `Nachbau/sources/project/integration_final20/` (`build20.py`,
  `test_build20.py`, `run_tests.py`). Needs Java and KickAssembler 5; set `KICKASS` to the path of
  `KickAss.jar` if needed.
- Tested in hidden VICE 3.10: menu and all guide pages on PAL and NTSC; on PAL also every start level
  on a 1541 (D64 pair) and a 1581 (D81), both keys on and off, further play and the next level.
  The game itself does not run on NTSC.
- Not tested: real hardware, the ending from a level 5 start, a new game after game over.

## Build 19 (start level and in-game switches)

Images: `Disketten/Rubicon_Build19_*` (checksums in `Disketten/BUILD19-SHA256SUMS`).

- Menu key 4: start level 1-5. Starting at a side B level from the D64 pair asks for
  side B first. Level 1 behaves as before.
- In the game: **F5** switches unlimited lives, **F7** unlimited energy. The border
  flashes green (now on) or red (now off). The left arrow, F1 and F3 keys are unchanged.
- Its source is in the Git history; build 20 continues it. Compared with build 17/18 it changes the start
  program and the files 05-1, 06-1, 02-3, D2-0 and E2-0.
- Tested in hidden VICE 3.10 on PAL: every start level on a 1541 (D64 pair) and on a
  1581 (D81), both keys on and off, further play and the next level with the switches kept.
  The menu alone also passes on NTSC; the game itself still does not run there.
- Not tested: real hardware, the ending from a level 5 start, a new game after game over.

## Build 18 (trainer menu)

Build 18 replaces only the start program `RUBICON` on disk A: the trainer menu now
uses the shared [TrainerMenuKit](https://github.com/mburgst/TrainerMenuKit). The screen is built
once and afterwards only the changed values and the cursor bar are updated in the
border, so nothing is redrawn while you choose. Controls: UP/DOWN (joystick or
cursor keys) select, LEFT/RIGHT or FIRE/SPACE change, RETURN starts from any line;
1/2/3 toggle the trainers and D opens the manual directly. Bytes from `$1000` on
(Krill resident, stage 2, installer), BASE, DOCS, every game file and disk B are
unchanged from build 17. Images: `Disketten/Rubicon_Build18_*` (checksums in
`Disketten/BUILD18-SHA256SUMS`); source and build script:
`Nachbau/sources/project/integration_final18/` (`build18.py`, `test_build18.py`).
The hidden VICE 3.10 test passes on PAL/1541, PAL/1581 (D81) and NTSC/1541 (menu
only; the game load itself still does not run on NTSC, as in build 17).

## Disks

| File | Content |
|------|---------|
| `Disketten/Rubicon_Build17_Seite_A_35T.d64` | Disk A: start program, trainer menu, DOCS, game segments |
| `Disketten/Rubicon_Build17_Seite_B_35T.d64` | Disk B (byte-identical to the build 15 disk B) |
| `Disketten/Rubicon_Build17_1581.d81` | **One-disk version for 1581 drives:** both sides on one D81, no disk change (checksum in `Disketten/D81-SHA256SUMS`) |
| `DOCS.prg` | The five-page short manual as a standalone program |

**Start:** insert disk A, `LOAD"RUBICON",8,1` and `RUN`, joystick in port 2.
At `INSERT SIDE B` insert disk B; the game continues by itself.
With the D81 on a 1581 (or a 1581 emulation) there is no disk change: all files
are on the same disk and the game simply continues.

The D81 is an exact DOS-file repack of both D64 sides
(`Nachbau/sources/project/directory_build/build_d81.py`); game files are unchanged.
`qualify_d81.py` in the same folder ran it natively in VICE 3.10 on a 1581 and the
D64 pair on a 1541, with level skips through all levels into the ending: 55 of the
56 game segments were loaded (07-0 was not requested along the skip chain) and
every one is byte-identical in both runs (`Nachweise/D81_Build17/final/`).

Build 17 does not start on NTSC: in VICE (NTSC, 1541) the screen stays black during
the first game load. Krill is configured without `NTSC_COMPATIBILITY`, and the
resident at `$0123` leaves no room to enable it.

## Trainer and hotkeys

- Start menu: 1/2/3 toggle infinite lives, infinite energy and the level 1 jetpack
  bonus (all OFF at start). D opens the manual.
- ← (left arrow, top left): level skip; the last level leads to the ending.
- F1: refill energy once.
- F3: toggle invulnerability; it persists across level changes.

The full description with file list, memory ranges, protection changes and test scope
is in [`README_EN.txt`](README_EN.txt) (German original: `README_DE.txt`).

## Rebuilding

The `Nachbau/` (rebuild) folder recreates both build 17 D64 images byte for byte from
the included decoded game segments, the stored initial state and the sources.

Requirements: Python 3, a C compiler, make, perl, awk, cc65 and ACME. The Dali, Krill
and py65 sources are included with their licenses. VICE/c1541 is optional.

```sh
cd Nachbau
python3 verify_package.py
python3 rebuild.py --work /absolute/new/work/folder
```

Tool paths can be set with `--ca65`, `--ld65`, `--ar65`, `--acme` and `--c1541`;
`--help` lists all options. The work folder must be new and outside the repository.
Details: `Nachbau/README_EN.txt` and `Nachbau/THIRD_PARTY_NOTICES_EN.md`.

## Repository layout

The folder names are German because the package manifests, checksums and rebuild
scripts reference them; renaming would break byte-exact verification.

| Path | Meaning | Contents |
|------|---------|----------|
| `Disketten/` | disks | Released build 17 images |
| `Nachbau/` | rebuild | Sources, inputs, third-party components and scripts for the byte-exact rebuild |
| `Nachweise/Freigabe/` | evidence / approval | Acceptance and test reports for build 17 |
| `Historie/Verworfene_Gruppierung_Build16/` | history / dropped grouping | Dropped file-grouping attempt from build 16 |
| `Trainervergleich/` | trainer comparison | Comparison with trainer menus of other releases (screenshots and notes only) |
| `Originale/` | originals | Provenance and hashes of the original images (images not included) |
| `MANIFEST.json`, `SHA256SUMS`, `PATH_MAP.json` | | Package manifest, checksums and evidence path mapping |

A few historical notes (`*_DE.txt` in `Historie/` and `Nachweise/`) remain in German.

## Not included in this repository

The original disk images (G64/NBZ), the build 13 archive and the large evidence
workspace under `Nachweise/workspace` (VICE recordings, about 200 MB) are kept locally.
`SHA256SUMS` and `MANIFEST.json` therefore also list files that are missing here.

## Credits

- Original game: 21st Century Entertainment, 1991.
- Loader by Krill (r194, Gunnar Ruthenberg).
- Dali by Tobias Bindhammer, based on Salvador by Emmanuel Marty.
- Third-party components keep their own licenses (`Nachbau/licenses`, `Nachbau/third_party`).

This repository contains no license grant for the original game. It is a
preservation and hobby project.
