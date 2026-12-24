// Level 5, last part: the growing explosion fills up to 39 columns x 9 rows of the screen in every
// frame. The original loop at $d0 (copied from $e7d0) takes up to 5500 cycles for that. The $f1
// interrupt then ends after line $5f, the $60 interrupt is lost and the picture flickers: always on
// NTSC for wide explosions, now and then on PAL. This version takes about 2100 cycles.
// Loaded in front of the level 5 overlay E2-0; $156e-$1822 is unused in level 5.
.const ROWS = 9
.label COLUMNS = $d1            // operand of the original LDY #
.label SCREEN_PAGE = $d6        // $63 or $67, set for every frame at $2df5
.label OVERLAY = $1823          // first original byte of E2-0

* = $1794 "level 5 fill"
fill_start:
        lda #$ff                // the original also uses it for the colour
        ldx SCREEN_PAGE
        cpx #$67
        bne second
!:
        .for (var r = 0; r < ROWS; r++) sta $6747-40*r,y
        dey
        bne !-
        beq colours
second:
        .for (var r = 0; r < ROWS; r++) sta $6347-40*r,y
        dey
        bne second
// The colour RAM is neither scrolled nor double-buffered, so only new columns need their colour.
colours:
        ldy COLUMNS
        ldx #4
!:
        .for (var r = 0; r < ROWS; r++) sta $db47-40*r,y
        dey
        beq !+
        dex
        bne !-
!:      rts
        .fill OVERLAY-*, 0
.errorif * != OVERLAY, "level 5 fill too long"
