# Rubicon – PAL and NTSC (C64 crack, build 22)

A from-scratch crack of **Rubicon** (21st Century Entertainment, 1991) for the
Commodore 64, built from the archived PAL images of the C64 Preservation Project 10th Anniversary
Collection. The original loading path and the protection checks (CIA/timer, loader-byte and checksum
dependencies) are replaced. All 56 game segments are normal, Dali-packed files, loaded by Krill's
IRQ loader. No other group's crack and no protection tips from the internet were used.

![Trainer menu of the Rubicon crack](docs/trainer-menu.png)

## Features

- **Runs on PAL and NTSC** from the same disks, on a 1541 (two D64 sides) or a 1581 (one D81, no disk
  change). NTSC plays at 60 Hz, about 20 % faster than PAL; the speed is not adjusted.
- **Trainers** in the menu and as keys during play, start level 1-5, level skip.
- **High scores are saved on the disk**, only for games without trainers, and can be reset.
- **Guide** in the menu with seven pages, also as a program of its own (`LOAD"DOCS",8,1`, `RUN`).
- **Pause and music keys**; the original game only has RUN/STOP.
- The explosion near the end of level 5 no longer flickers.

## Disks

| File in `Disketten/` | Content |
|------|---------|
| `Rubicon_Build22_1581.d81` | One disk for a 1581 or an emulated 1581 |
| `Rubicon_Build22_Seite_A_35T.d64` | Side A for a 1541: menu, guide, first part of the game |
| `Rubicon_Build22_Seite_B_35T.d64` | Side B: levels and high scores |
| `BUILD22-SHA256SUMS` | Checksums |
| `Rubicon_Build17_Seite_*.d64` | Older version without NTSC; the build scripts take the unchanged files from it |

`LOAD"RUBICON",8,1` and `RUN`, joystick in port 2. With the D64 pair insert side B when the game asks;
it goes on by itself.

## Keys

| Trainer menu | |
|---|---|
| 1, 2, 3 | unlimited lives, unlimited energy, level 1 jetpack (all off at the start) |
| 4 | start level 1-5 |
| 5 | reset the high scores |
| D | guide: left/right, cursor keys, SPACE or stick turn the page; RETURN, D, RUN/STOP or fire leave |

| During play | |
|---|---|
| ← (top left) | skip the level; the last level leads to the ending |
| F1 | refill energy |
| F3 | invincible on/off, stays on in the next level |
| F5 | unlimited lives on/off |
| F7 | unlimited energy on/off |
| P or RUN/STOP | pause; P again or fire goes on |
| M | music on/off, the sound effects stay |

F3, F5 and F7 flash the border: green is on, red is off. P and M are not trainers.

A menu trainer, another start level or a trainer key pressed during play means no high score entry for
that game. If the border turns yellow after the name entry, the list was not saved, for example because
the disk is write-protected; the game goes on.

## Compared with other releases

Only trainer menus and release notes were compared (`Trainervergleich/`), no foreign code was read.

| | This version | Hokuto Force 2017/2018 | Genesis Project 1991 |
|---|---|---|---|
| Unlimited lives, unlimited energy | yes | yes | yes |
| Level 1 jetpack | yes | yes | no |
| Level skip | yes | yes | no |
| Start level 1-5, invincibility, energy refill | yes | not in the menu | no |
| Switch trainers during play | yes | not in the menu | no |
| High scores saved | yes | yes | no |
| No high score entry after using trainers, reset | yes | not mentioned | no |

## Tests

Hidden VICE 3.10, PAL and NTSC, 1541 and 1581: menu, guide, every start level, all keys, level change,
high scores (save, read back, no entry with trainers, reset, write protection) and a new game after game
over. The ending with name entry and next game was run from a level 5 start on a 1581. With build 21,
which has the same NTSC code, 35 saved positions of a complete PAL playthrough with all end bosses were
also continued on NTSC for about 1000 pictures each without a lost picture.

Not tested: real hardware, and one uninterrupted playthrough on NTSC.

## Building

`Nachbau/sources/project/integration_final22/` holds the source, build and tests:

```sh
python build22.py       # disks in build/
python run_tests.py     # all checks in hidden VICE
```

It needs Python 3, Java, KickAssembler 5, cc65, Perl, Dali, c1541 and
[TrainerMenuKit](https://github.com/mburgst/TrainerMenuKit). `paths.py` lists the tool paths and the
environment variables to set them; `KICKASS`, `CC65_BIN` and `PERL` work the same way. `STATUS.md` in that
folder describes how the parts work.

`Nachbau/rebuild.py` recreates the two build 17 images byte for byte from the decoded game segments; see
`Nachbau/README_EN.txt`. The memory map, file list and protection changes are in
[`README_EN.txt`](README_EN.txt).

## Repository layout

| Path | Contents |
|------|----------|
| `Disketten/` | disks |
| `Nachbau/` | sources, game segments, third-party components, build scripts |
| `Trainervergleich/` | screenshots and notes on the trainer menus of other releases |
| `Originale/` | origin and hashes of the original images; the images are not included |

Builds 18 to 20, the test reports of build 17 and the dropped build 16 were removed from the current tree;
they are still in the Git history.

## Credits

- Original game: 21st Century Entertainment, 1991.
- Loader by Krill (r194, Gunnar Ruthenberg).
- Dali by Tobias Bindhammer, based on Salvador by Emmanuel Marty.
- Third-party components keep their own licenses (`Nachbau/licenses`, `Nachbau/third_party`).

This repository contains no license grant for the original game. It is a
preservation and hobby project.
