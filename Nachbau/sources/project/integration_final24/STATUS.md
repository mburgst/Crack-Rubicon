# Build 24 (messages for unsupported drives): 2026-12-26

Build 23 (2026-12-25) added the menu keys T/R/F1, the music speed on NTSC and the level 4 fix.

Disks: `Disketten/Rubicon_Build24_*`. `python build24.py` builds into `build/`, `python run_tests.py [pal] [ntsc]`
runs the 41 hidden VICE jobs. `python playthrough.py pal|ntsc d81|d64 seed`
plays one whole game with joystick input and invincibility.

## How it works
- Krill r194 with NTSC_COMPATIBILITY (`build_krill.py`). Resident is 1 byte longer; `adapter.asm` saves 3 bytes because BASE patches `loaded_segment` at $035e.
- `$d012 = 0` waits outside the interrupt never end on NTSC. Patched in A2-0 $15c8, B2-0 $1740, C2-0 $23df, D2-0 $26d0, E2-0 $2e70 and 02-3 $08f4 (table NTSC in `build24.py`).
- `frame_guard.asm`: a late $f1 interrupt sets the next split a few lines ahead instead of losing a picture.
- `level5_fill.asm`: faster explosion fill.
- High scores: 30 entries at $03ba-$0503, file `HI` loads to $5035 and unpacks to $5000. `highscore_title.asm` hooks the title, `highscore_saver.asm` is file `HS` at $8000. TRAINER_FLAGS $03b9: $10 trainer used (at boot: reset wanted), $20 first title after start.
- 1581 save error: the save code restores the IRQ vector, and the saver must not wait after an error; an idle drive crashed then. Loading straight on is fine. The cause inside the drive code was not found.

- Resident code ($12fb-$156e, 2 bytes free): `hotkeys_core.asm` scans the keys. P returns to the original pause at $0ad8 like RUN/STOP; `resume_check` ($0afd) also accepts P. M changes `JSR $af03` at $07ee to BIT: music uses voices 2 and 3, effects voice 1. FIRE in port 2 selects the key row of M, so FIRE + M looks like F1 and UP + F1 like M; the scan reads the stick to tell them apart.
- `docs/docs_viewer.asm`: writes each cell once, no clear. The menu loads the guide only the first time.

- `music_speed.asm`: on NTSC every sixth music call returns at once (play, level screen, title, name entry, ending). Bit 0 of TRAINER_FLAGS is the NTSC flag, set by `stage2.asm` from the last raster line.
- Game speed: the logic runs in two raster interrupts ($07c9 at line $f1, $fc27 at line $60). Leaving out a picture would need all sprites drawn again; enemies multiplex with direct writes and keep hundreds of bytes of state in the level code. No room to save that, so play stays at 60 Hz.
- `level4_platform.asm`: original dead end in part 4 of level 4 ($1f70). The platform had to be at $a8-$eb, but its turning points depend on the camera column at which it appeared; coming from column 110 it stays between -16 and 64 and the camera lock never opens. The left turning point is now enough.
- Trainers off: `start_level_hook` writes KEYS_NO_TRAINER to `key_mask`, so only P, M and RUN/STOP work.

- `boot.asm`, `boot_error`: if the loader cannot be installed, a text says whether the drive itself or another device on the bus is the reason (TOO_MANY_DEVICES = $fc).

## Test notes
- GET READY ($05f9) waits for fire. PLAY can be hit once before it, so `fire_until` wants two hits.
- `test_devices.py`: drive 9, two drives, 1541-II, 1571, C64C, old NTSC C64, Drean, REU, unsupported drives. C128 in C64 mode was checked by hand up to playing level 1 (x128; its snapshots and screenshots break the test tools).
- With lives instead of invincibility the simple player of `playthrough.py` does not beat the boss at column 49 of level 1; dying and going on from column 29 worked every time.
- After a `resume_until` timeout its checkpoint stays set: delete it, or every later step stops at once.
- VICE snapshots do not restore the drive code: test loading only after a fresh start.
- The title uses the same memory as the hotkeys: use PLAY and LEVEL_SCREEN from `test_build24.py`.
- No fire pulses once the title loads after game over ($0506), they end the name entry at once.
- When the computer is busy, single jobs fail with "VICE response timeout": repeat them alone.

## Not tested
Real hardware.
