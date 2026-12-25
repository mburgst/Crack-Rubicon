// Rubicon build 23: high scores on disk. Appended to the title program 03-4 at $1ad3.
// Hooks: $103b (start of the title, before the score is compared with the list) and
// $1a71 (name entered, new entry is in the list). Both run with interrupts off and a blank screen.
.encoding "petscii_upper"
#import "inputs/trainer_config.asm"
#import "music_speed.asm"
.label HIGHSCORES = $03ba       // 30 entries, 7 letters + 4 digits, rank 30 first
.const HIGHSCORE_SIZE = 330
.label UNLIMITED_LIVES = $0504
.label LOADED = $5000           // unused bitmap memory, cleared by the title afterwards
.label SAVER = $8000            // file HS, over title data that is loaded again

* = $1ad3
highscore_start:
        lda TRAINER_FLAGS
        and #TITLE_PENDING
        beq compare
        lda TRAINER_FLAGS       // first title after the start
        tax
        and #$ff-TITLE_PENDING-TRAINER_USED
        sta TRAINER_FLAGS
        txa
        and #TRAINER_USED       // here: reset chosen in the menu, the list still is the original one
        bne highscore_save
        ldx #<list_name
        ldy #>list_name
        jsr load
        bcs compare             // no file: keep the original list
        ldx #0
!:      lda LOADED,x
        sta HIGHSCORES,x
        lda LOADED+HIGHSCORE_SIZE-256,x
        sta HIGHSCORES+HIGHSCORE_SIZE-256,x
        inx
        bne !-
compare:
        lda TRAINER_FLAGS       // any trainer in the last game: no entry
        and #$ff-TRAINER_NTSC
        cmp #TRAINERS_OFF
        beq clean
        ora UNLIMITED_LIVES
        beq clean
        lda TRAINER_FLAGS
        and #$ff-TRAINER_USED   // the next game starts clean
        sta TRAINER_FLAGS
        jmp $111d               // title without comparison
clean:
        lda #$f9                // displaced
        sta $05
        jmp $103f

highscore_save:
        ldx #$1f                // called from the interrupt, never returns
        txs
        ldx #<saver_name
        ldy #>saver_name
        jsr load
        bcs !+
        jsr SAVER
!:      lda TRAINER_FLAGS       // the entry is made: do not ask for the name again
        ora #TRAINER_USED
        sta TRAINER_FLAGS
        jmp $0506               // load the title again

title_music:
        MusicSpeed($e1d0, title_count)
title_count: .byte 6
name_music:                     // the name entry
        MusicSpeed($ef10, title_count)

load:   lda $dd00               // as in the adapter
        and #$03
        sta $dd00
        jmp $0123

list_name:  .text "HI"
            .byte 0
saver_name: .text "HS"
            .byte 0
highscore_end:
.errorif highscore_end > $1c00, "title extension too long"
