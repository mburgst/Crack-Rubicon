// End of the $f1 interrupt (reached from $0b10 instead of LDA #$60 / JMP $0795).
// If the beam is already past line $5f, the $60 interrupt would be lost and the whole picture with
// it. Then the interrupt is set two lines ahead: the split comes a few lines late, nothing is lost.
// In: X/Y = address of the next interrupt. Imported by hotkeys.asm.
frame_guard:
        lda $d011
        bmi on_time             // lines 256 and up
        lda $d012
        cmp #$5f
        bcc on_time
        cmp #$f0
        bcs on_time
        adc #2                  // C = 0
        jmp $0795
on_time:
        lda #$60
        jmp $0795
frame_guard_end:
.errorif frame_guard_end > $156e, "frame guard overlaps original A2 overlay"
