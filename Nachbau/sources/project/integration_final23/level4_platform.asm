// Build 23: fix for a dead end of the original game in level 4, on PAL and NTSC. Prepended to D2-0.
//
// Behind the pit with the moving platform the level goes on once the platform has left the picture on
// the left ($fd < $ec). It appears a fixed distance from the picture edge, not from the pit. If the
// player is already further right at that moment (camera column 110 instead of 106), it turns back at
// $f0 and never leaves: nothing moves on and there is nothing left that could end the life.
// Now its left turning point is enough. Called at $1f70. Out: C = 0 to go on.
.const PLATFORM_SIZE = 31
* = $16f7-PLATFORM_SIZE
platform_gone:
        lda $f7                 // steps until it turns; just set again when it turned
        cmp #$50
        bne moving
        lda $f6                 // new direction: 1 = right
        cmp #1
        bne moving
        clc
        rts
moving: lda $fd                 // the original test
        cmp #$ec
        bcs !+
        cmp #$a8
        bcc !++
        clc
        rts
!:      rts
!:      sec
        rts
        .fill $16f7-*, $ea
.errorif * != $16f7, "PLATFORM_SIZE"
