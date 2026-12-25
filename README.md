# Rubicon – PAL and NTSC (C64 crack, build 24)

A from-scratch crack of **Rubicon** (21st Century Entertainment, 1991) for the
Commodore 64, built from the archived PAL images of the C64 Preservation Project 10th Anniversary
Collection. The original loading path and the protection checks (CIA/timer, loader-byte and checksum
dependencies) are replaced. All 56 game segments are normal, Dali-packed files, loaded by Krill's
IRQ loader. No other group's crack and no protection tips from the internet were used.

![Trainer menu of the Rubicon crack](docs/trainer-menu.png)

## Features

- **Runs on PAL and NTSC** from the same disks, on a 1541 (two D64 sides) or a 1581 (one D81, no disk
  change). On NTSC the music plays at its original speed. The game itself runs at 60 Hz, about 20 % faster
  than on PAL (see [Speed on NTSC](#speed-on-ntsc)).
- **A dead end of the original game is fixed:** in level 4, behind the pit with the moving platform, the
  game sometimes did not go on, on PAL and NTSC. It depended on where the player stood.
- **Trainers** in the menu and as keys during play, start level 1-5, level skip. One key switches them all off.
- **High scores are saved on the disk**, only for games without trainers, and can be reset.
- **Guide** in the menu with seven pages, also as a program of its own (`LOAD"DOCS",8,1`, `RUN`).
- **Pause and music keys**; the original game only has RUN/STOP.
- **Clear message** if the drive cannot run the fast loader or another device on the bus is in the way.
- The explosion near the end of level 5 no longer flickers.

## Disks

| File in `Disketten/` | Content |
|------|---------|
| `Rubicon_Build24_1581.d81` | One disk for a 1581 or an emulated 1581 |
| `Rubicon_Build24_Seite_A_35T.d64` | Side A for a 1541: menu, guide, first part of the game |
| `Rubicon_Build24_Seite_B_35T.d64` | Side B: levels and high scores |
| `BUILD24-SHA256SUMS` | Checksums |
| `Rubicon_Build17_Seite_*.d64` | Older version without NTSC; the build scripts take the unchanged files from it |

`LOAD"RUBICON",8,1` and `RUN`, joystick in port 2. With the D64 pair insert side B when the game asks;
it goes on by itself. Another drive number works too, for example `LOAD"RUBICON",9,1`.

It needs a 1541, 1541-II, 1571 or 1581, or a device that emulates one completely, because the fast loader
runs in the drive. A second drive may stay switched on.

## Keys

| Trainer menu | |
|---|---|
| T | all trainers on/off, off at the start; 1 to 4 and the trainer keys during play need it on |
| 1, 2, 3 | unlimited lives, unlimited energy, level 1 jetpack |
| 4 | start level 1-5 |
| R | reset the high scores |
| F1 | start the game |
| D | guide: left/right, cursor keys, SPACE or stick turn the page; RETURN, D, RUN/STOP or fire leave |

| During play | |
|---|---|
| ← (top left) | skip the level; the last level leads to the ending |
| F1 | refill the energy |
| F3 | invincible on/off, stays on in the next level |
| F5 | unlimited lives on/off |
| F7 | unlimited energy on/off |
| P or RUN/STOP | pause; P again or fire goes on |
| M | music on/off, the sound effects stay |

The first five need T switched on in the menu. F3, F5 and F7 flash the border: green is on, red is off.
P and M are not trainers and always work.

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
| Trainer keys during play | yes | not in the menu | no |
| High scores saved | yes | yes | no |
| No high score entry after using trainers, reset | yes | not mentioned | no |

## Speed on NTSC

An NTSC C64 shows 60 pictures a second instead of 50, and the game moves everything once per picture. Every
sixth step of the music is skipped, so it sounds as on PAL. The same is not possible for the game: the
enemies reuse sprites several times within a picture and keep their state in many places of the level code,
so a picture cannot simply be repeated, and there is no memory left to save that state.

## Tests

All in hidden VICE 3.10:

- 41 checks on PAL and NTSC, 1541 and 1581: menu, guide, trainers off, every start level, all keys, level
  change, music speed, high scores (save, read back, no entry with trainers, reset, write protection),
  ending, name entry and a new game after game over.
- Other setups, two levels each: drive 9, two drives on the bus, 1541-II, 1571, C64C, an old NTSC C64
  (6567R56A), PAL-N, a REU, and level 1 on a C128 in C64 mode.
- Four whole games in one go, three on NTSC (1581 and 1541) and one on PAL (1541): a program plays all
  five levels with the joystick and invincibility (F3), no level skip, through the ending back to the title.
  No picture was lost during play.

Not tested: real hardware.

## Building

`Nachbau/sources/project/integration_final24/` holds the source, build and tests:

```sh
python build24.py       # disks in build/
python run_tests.py     # all checks in hidden VICE
python playthrough.py ntsc d81 1    # one whole game, levels 1-5 and ending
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

## Credits and license

- Original game: 21st Century Entertainment, 1991.
- Loader by Krill (r194, Gunnar Ruthenberg).
- Dali by Tobias Bindhammer, based on Salvador by Emmanuel Marty.
- Third-party components keep their own licenses (`Nachbau/licenses`, `Nachbau/third_party`).

Our own code (crack, loader glue, trainers, menu, guide, fixes, build and test tools) is under the MIT
license, see [LICENSE](LICENSE). It does not cover the original game, its graphics, music and data, or the
third-party components, which keep their own rights. This is a preservation and hobby project.
