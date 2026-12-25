// Rubicon build 23: file HS, loaded to $8000 for one save. Overwrites the file HI with the list,
// using the save plug-in of the loader. HI is a complete ZX0 stream with all bytes as literals, so the
// loader can read it back like every other file.
.encoding "petscii_upper"
.label HIGHSCORES = $03ba
.const HIGHSCORE_SIZE = 330
.const STREAM_ADDRESS = $5035     // stream and depacked data must end at the same address: that is the end mark
* = $8000
saver:
        ldx #0
        stx $d015
!:      lda HIGHSCORES,x
        sta list,x
        lda HIGHSCORES+HIGHSCORE_SIZE-256,x
        sta list+HIGHSCORE_SIZE-256,x
        inx
        bne !-
        ldx #<params
        ldy #>params
        jsr save
save_result:
        bcc saved
        lda #7                  // not saved (write-protected): yellow border until the title is back.
        sta $d020               // No waiting here: a 1581 that idles right after the error crashes,
                                // while the next load at once is fine.
saved:  rts

params: .word name, stream, stream_end-stream, STREAM_ADDRESS, $9000
name:   .text "HI"
        .byte 0
stream: .byte $50, $00          // depacked to $5000
        .byte $08, $a2, $29     // 331 literals
list:   .fill HIGHSCORE_SIZE, 0
        .byte $00, $1a          // last literal, a run of zeros, end
stream_end:
.errorif * > $8200, "saver too long"
        .fill $8200-*, 0
save:   .import c64 "build/krill/ntsc/save-c64.prg"
saver_end:
.errorif saver_end > $9000, "overlaps the drive code buffer"
