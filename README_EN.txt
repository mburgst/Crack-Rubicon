RUBICON C64 - BUILD 17
Krill IRQ loader, Dali compression, two standard 35-track D64 images

(English translation of README_DE.txt. The German file is kept unchanged
because the package manifests hash it.)

Build 17 again stores all 56 original game segments as individual, normally
visible files. The additional grouping on sides A and B was dropped: saving
two blocks on A and four blocks on B does not justify the extra copy and
restore code. Hotkeys, DOCS and the automatic disk change are kept, and so
is the effective compression of the start program.

SOURCE MEDIA AND PROTECTION CHANGES

The source material are the archived PAL G64/NBZ images of both sides from
the C64 Preservation Project 10th Anniversary Collection:
  https://archive.org/details/C64_Preservation_Project_10th_Anniversary_Collection
Download sources and SHA-256 of the four unchanged original files are listed
under Originale (the images themselves are not part of the public
repository). They all come from that collection; no new flux capture or
independent physical authentication of the original disk is claimed.

The changes cover the original loading path and the CIA/timer, loader-byte
and checksum dependencies executed later on. Every locally justified patch
location, with original bytes, replacement bytes and evidence, is listed in
the patch manifests. Eight protection/compatibility patch locations are not
the same as eight independent copy protection systems. The claim that
Rubicon has the strongest game protection ever was not verified against
external protection analyses. No other group's crack implementation and no
protection tips from the internet were used.

STARTING AND CHANGING DISKS

Insert disk A of build 17:
  LOAD"RUBICON",8,1
  RUN

In the start menu, 1/2/3 toggle infinite lives, infinite energy and the
level 1 jetpack bonus. All start OFF. The jetpack still has to be picked up.
SPACE, RETURN or joystick FIRE starts the game; play with a joystick in
port 2.

At INSERT SIDE B insert the supplied disk B. Krill looks for the requested
normal file and continues as soon as it appears, without FIRE or any other
key. The prompt stays visible while waiting and disappears after the first
successful load from B, before its graphics data is replaced. The two images
are meant to be used as a pair. Disk B is also byte-identical to the
previous build 15 disk B.

HOTKEYS DURING THE GAME

<-  Level skip with the left-arrow key in the top left corner of the C64.
    Cursor left does not skip. Held keys do not repeat; the next skip needs
    a new key press. The last level leads to the ending through the original
    completion path.
F1  Refill the living player's energy once to 28, clear pending normal
    damage and redraw the energy display completely. Holding F1 does not
    freeze the energy.
F3  Toggle invulnerability. The code filters normal damage and forced
    deaths and covers the special pit/contact/capture/time-limit paths found
    locally. Movement, enemy animation and progress conditions keep running.
    F3 does not refill energy and does not revive a death sequence that has
    already started.

F3 persists across level changes; a new game starts with F3 OFF.
The original pause is kept: press and release RUN/STOP, then continue with
joystick FIRE. The hotkeys do not work while paused.

The shared hotkey/invulnerability code is still 318 bytes and lives in the
existing file 05-1. There is no extra trainer file and no duplicated files
for option combinations. The additional 163-byte group helper from build 16
is not included.

GAME INSTRUCTIONS / DOCS

DOCS is a separate normal PRG file on disk A and can be loaded on its own:
  LOAD"DOCS",8,1
  RUN

D opens the same instructions from the start menu and returns there
afterwards. In the viewer: SPACE next page, B previous page, RETURN quit.
The five pages cover mission, controls, display, disk version and hotkeys.
It is a newly written short manual based on the Retro Games game guide and
locally verified controls. It does not claim to be a scan of the original
printed manual. Source of the general game information:
  https://retrogames.biz/games/c64/rubicon/

FILES ON DISK A

File        Bytes   Blocks   Content / original target range
RUBICON     7,444      30    Start program, trainer menu and Krill installer
BASE        9,315      37    Packed initial state with startup fixes
DOCS        1,870       8    Standalone five-page short manual
01-0        4,461      18    Colour title/loading picture, $5818..$7F3F
02-0        2,310      10    Shared engine/game data, $3000..$41FE
02-1          730       3    Shared helper routines, $FB00..$FFFD
02-2        4,245      17    Shared engine/game data, $8000..$9FFF
02-3        2,454      10    Main game code, $0506..$0FFF
Total                  133

The byte counts are the actual file sizes including the PRG/Dali header.
All four 02 files are unpacked directly to their original target addresses.
There is no contiguous ENGINE buffer and no distributor or restorer
afterwards. The other level, menu and ending files are on disk B.

FILES ON DISK B

All 51 previous files stay separate on B. There is no new A1/B1/C1/E1 map
group, no small A1/C1 collection files and no merged 06 file. The complete
mapping of the 56 game segments of both sides with file name, target
address, size and hash is in build/segment_mapping.json. Every payload is
visible through a normal DOS directory entry; there are no hidden load
sectors and no IFFL files.

COMPRESSION AND THE DROPPED GROUPING

The 56 game segments and BASE stay Dali-packed. RUBICON is stored as a
self-extracting Dali SFX: 14,176 bytes or 56 DOS blocks unpacked become
7,444 bytes or 30 blocks. That saves 26 blocks without regrouping the game
segments.

The dropped A attempt needed 131 instead of 133 blocks. It required a
186-byte helper, a temporary shared load area and extra copy/restore steps.
The dropped B attempt saved four blocks net, but needed another 163-byte
helper and extra copy/memory backup logic. Build 17 contains neither helper.
No measured loading time or speed claim is derived from this.

The adapter is byte-identical again to the tested build 13 version: 02 loads
its four individual files, and the energy trainer writes directly to $0736
after that load. The original BASE call at $1CC7 is JSR $0120 again. The
rest of the automatic side change is unchanged.

Stage2 now needs only 453 bytes. The start program therefore copies two
pages to $E000..$E1FF instead of four; the former E200 group helper is gone.
Krill's resident part and drive code, the 318-byte hotkey core and DOCS are
unchanged. The loader configuration stays Krill r194 with Dali v0.3 and IRQ
loading. The original music code is kept.

CAPACITY

Both images have exactly 35 tracks and 174,848 bytes each.
Disk A: 8 files, 133 used data blocks, 531 free.
Disk B: 51 files, 594 used data blocks, 70 free.
All 59 payload files on both sides are visible in the normal directory.

133 + 594 = 727 data blocks. A normal 35-track D64 offers 664 data blocks;
this version is 63 blocks above that and needs two D64 images. The small
additional saving of the dropped groupings would not have changed that.

The current files contain 177,314 bytes in total. Even if all slack in the
last block of each file disappeared by simply concatenating these unchanged
packed bytes, at least 699 data blocks would still be needed. On the pure
payload level, 8,658 bytes are already missing compared to 664 x 254 bytes.
This is a calculation for the present files, not a claim about every
conceivable new compression or game rework. The exact calculation with all
59 files is in release_final17/capacity_analysis.json.

VERIFICATION - SEPARATED BY BUILD

Build 17, already done:
- All 56 original game segments are listed individually in the mapping.
  Newly generated patched Dali streams were fully unpacked with the generic
  6510 Dali depacker and compared byte for byte.
- All 59 files were read from the final images with c1541 through the normal
  DOS directory and compared with their build files. VALIDATE reports
  00, OK for both private image copies. The images stay byte-identical
  through VALIDATE; files, BAM and block chains are consistent.
- The complete disk B, the 318-byte hotkey core and DOCS are byte-identical
  to build 15. The 158-byte adapter is byte-identical to build 13.
- BASE differs from build 15 only in the two restored address bytes of the
  original JSR at $1CC7. The 31-byte autodisk hook is unchanged. Stage2
  matches the first 453 bytes of the previous initialisation; the grouping
  code is gone.
- The frozen build 15 and build 16 images stay unchanged.

Build 17, also passed natively:
Two independent cold starts with menu trainer flags $00 and $C1 reach the
active first level. All four original 02 files (16,887 unpacked bytes) are
exact, including the energy patch at $C1. The original load call and the
return registers are kept; there is no group buffer. Automatic A/B change
without FIRE, five DOCS pages and return to the menu passed. The 36 normal
input audits change keyboard/joystick state only. Both source disks and the
private test copies are unchanged. The clean source rebuild also produces
both images exactly and reads all 59 files back byte-identically via DOS.

Build 17, complete natural playthrough finished and accepted:
A new cold start from exactly the A/B images named here went through all
five levels, all five end bosses, all four level changes, the five original
ending pictures and the normal return to the menu. The name PLAYER was
chosen with normal joystick directions and confirmed with FIRE; the original
code wrote it to its actual target $04F9. Then the original menu was reached
and checked again after another 100,000 neutral instructions. The score was
24,620.

This current run used F3 ON once; all menu trainers stayed OFF. There was no
F1 refill, no level skip, no gameplay rewind and no externally imported save
state. No death was observed; the recorded game states had three lives and
28 energy. The 3,645 normal input hand-overs are audited individually. The
internal input round trips used for this keep the other snapshot bytes and
the CPU registers/time; they do not load an earlier game state. Both sources
and both private test disks stayed byte-identical. The emulator was shut
down afterwards.

Root independently checked the real cold start, the pure command sequence,
the one-to-one mapped input restores, the monotonic CPU time line and 74
named VSF checkpoints against their complete actual register recordings.
The five end bosses had positive budgets before and met the original
zero/underflow conditions afterwards. The five different ending return
points, the real name commit and the neutral menu round trip are bound
concretely as well. The five visible final pictures, the name prompt,
PLAYER and the returned Rubicon menu were also inspected directly.

A level 3 mid-boss used its original escape/progress path with seven HP left
after three hits. This is documented as normal progress and not counted as a
kill. All five level end bosses, however, were defeated regularly. A host
tool restart during a read-only level 2 query kept the same VICE session
running; there was no save state import and no loss of emulator time.

This is a complete F3-assisted playthrough, not a new trainer-free build 17
playthrough. The older trainer-free evidence below stays separate. The
authoritative record is release_final17/root_acceptance.json. Build and
rebuild reports keep the status from their creation time before the
playthrough; their full_playthrough=false fields are not changed afterwards.

Build 15, existing separate evidence:
Fresh start, DOCS call from the menu and return, automatic side change
without input, timely removal of the disk prompt and change to the original
menu are verified natively. Real music IRQ calls and SID writes were
observed while loading and while waiting for B. This is execution evidence;
no recorded audio track was assessed. The A group copier tested back then is
no longer used in build 17.

The native build 15 hotkey test reaches the complete ending, the normal
return to the menu and a restart with five level skips. F1/F3, held keys,
the distinction from cursor keys and the F3 reset on restart are verified
there. The skip chain is not a complete playthrough. In addition there is a
natural F3 partial run of levels 1 and 2 without level skip, gameplay rewind
or observed death; it ended at the active start of level 3.

DOCS is byte-identical to the separately verified standalone program; that
evidence covers all five pages, paging forward and back including wrap, and
RETURN to BASIC.

Build 13, historical playthrough evidence:
release_final13/root_acceptance.json binds the images of that time and the
accepted natural observation chain of all five levels with ending and return
to the menu. All trainers were off; no death and no gameplay rewind were
observed in the accepted path. This evidence is not presented as a complete
run of the new build 17 version.

Native test environment of the evidence so far: VICE 3.9/x64sc, PAL, 1541
with true drive emulation and normal external input. Real hardware and NTSC
are not covered by it. The implementation is based on local analysis; no
other group's crack implementations or external protection tips were used.

IMPORTANT EVIDENCE IN THE PROJECT

Build 17:
  integration_final17/build/build_result.json
  integration_final17/build/segment_mapping.json
  integration_final17/build/patch_manifest.json
  integration_final17/build/trainer_manifest.json
  integration_final17/build/base_patch_manifest.json
  integration_final17/build/source_changes.json
  integration_final17/directory_check/result.json
  integration_final17/source_origin.json
  integration_final17/playthrough17_native/result.json
  integration_final17/playthrough17_native/transcript_audit.json
  integration_hotkeys/invulnerability/startup17_check/recording_integrity.json
  release_final17/native_run_review.json
  release_final17/visual_review.json
  release_final17/root_acceptance.json
  release_final17/rebuild_work/rebuild_result.json
  release_final17/capacity_analysis.json

In the delivery archive the current images are under Disketten (disks), the
clean source rebuild under Nachbau (rebuild) and the acceptance under
Nachweise/Freigabe (evidence/approval). PATH_MAP.json maps the original
absolute evidence paths to the archive files. Build 16 stays explicitly
under Historie (history) as a dropped grouping attempt. The bulk evidence
workspace (Nachweise/workspace) is not part of the public repository.

Previous builds, explicitly separate:
  integration_hotkeys/startup15_off/result.json
  integration_hotkeys/hotkey_native15/native_result.json
  integration_hotkeys/diskchange/native15/result.json
  integration_hotkeys/diskchange/native15/visual-review.json
  integration_hotkeys/playthrough15_active/result.json
  integration_hotkeys/docs/native_run14/result.json
  release_final13/root_acceptance.json

SHA-256 OF THE BUILD 17 IMAGES DESCRIBED HERE

A 7a4c667b83dfcdce8c09806ff5a7c8fc81283df9ef63438ac4b6996610b44e4a
B 38fb978b32704fec31125e625e143b1645856e59cc409bfcf88528d8f767229f
DOCS b0cf8435d2705d0e0d4afcb1220ba997b4fc3e7a52e48535cb4cc68f1d5dc50a
318-byte hotkey core
  09f3c21223e5cde9becd19b80cade9295e9572dda70120063e18bd8a01dec662

BUILD17_NATIVE_STARTUP: Two fresh start cases $00/$C1 passed; see startup17_check/recording_integrity.json.
BUILD17_FULL_PLAYTHROUGH: Fully completed and accepted by Root;
F3 ON, menu trainers OFF, all five levels including ending/high score/menu, without skip/rewind.
BUILD17_FINALSTATUS: Released build 17 images within the described PAL/1541
emulation scope; authoritative complete evidence in root_acceptance.json.
