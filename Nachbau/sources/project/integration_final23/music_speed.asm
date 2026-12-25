// Build 23: music at its original speed on NTSC. The game plays one music step per picture, 60 instead
// of 50 a second, so every sixth step is left out there. TRAINER_NTSC is set by stage2.asm.
// Called instead of the play routine from interrupts that save A, X and Y.
.macro MusicSpeed(play, count) {
        lda TRAINER_FLAGS
        lsr                     // bit 0
        bcc !+
        dec count
        bne !+
        lda #6
        sta count
        rts
!:      jmp play
}
