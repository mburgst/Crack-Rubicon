# Build 22 (PAL + NTSC, high scores on disk, keys P and M, new guide reader): 2026-12-24

Disks: `Disketten/Rubicon_Build22_*`. `python build22.py` builds into `build/`, `python run_tests.py [pal] [ntsc]`
runs the 36 hidden VICE jobs. Build 21 was the same without P, M and the new reader; it was never published.

## How it works
- Krill r194 with NTSC_COMPATIBILITY (`build_krill.py`). Resident is 1 byte longer; `adapter.asm` saves 3 bytes because BASE patches `loaded_segment` at $035e.
- `$d012 = 0` waits outside the interrupt never end on NTSC. Patched in A2-0 $15c8, B2-0 $1740, C2-0 $23df, D2-0 $26d0, E2-0 $2e70 and 02-3 $08f4 (table NTSC in `build22.py`).
- `frame_guard.asm`: a late $f1 interrupt sets the next split a few lines ahead instead of losing a picture.
- `level5_fill.asm`: faster explosion fill.
- High scores: 30 entries at $03ba-$0503, file `HI` loads to $5035 and unpacks to $5000. `highscore_title.asm` hooks the title, `highscore_saver.asm` is file `HS` at $8000. TRAINER_FLAGS $03b9: $10 trainer used (at boot: reset wanted), $20 first title after start.
- 1581 save error: the save code restores the IRQ vector, and the saver must not wait after an error; an idle drive crashed then. Loading straight on is fine. The cause inside the drive code was not found.

- Resident code ($12fb-$156e, 2 bytes free): `hotkeys_core.asm` scans the keys. P returns to the original pause at $0ad8 like RUN/STOP; `resume_check` ($0afd) also accepts P. M changes `JSR $af03` at $07ee to BIT: music uses voices 2 and 3, effects voice 1. FIRE in port 2 selects the key row of M, so FIRE + M looks like F1 and UP + F1 like M; the scan reads the stick to tell them apart.
- `docs/docs_viewer.asm`: writes each cell once, no clear. The menu loads the guide only the first time.

## Test notes
- VICE snapshots do not restore the drive code: test loading only after a fresh start.
- The title uses the same memory as the hotkeys: use PLAY and LEVEL_SCREEN from `test_build22.py`.
- No fire pulses once the title loads after game over ($0506), they end the name entry at once.
- When the computer is busy, single jobs fail with "VICE response timeout": repeat them alone.

## Not tested
Real hardware; one uninterrupted playthrough on NTSC; the ending on a 1541. NTSC runs at 60 Hz, about 20 % faster, not adjusted.
