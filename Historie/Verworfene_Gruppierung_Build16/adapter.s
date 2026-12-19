.setcpu "6502"
.include "trainer_config.inc"
.segment "CODE"
.org $031c
.export adapter, adapter_end, filename, remaining, retry_load, loaded_segment
.export apply_trainers, patch_jetpack, energy_patch, energy_patch_end
.export restore7e, restore7f, code_end, counts, trainer_flags

; X/Y are the original two ASCII selector characters. Every option loads
; the same normal visible PRGs. Trainer flags do not select duplicate files.
adapter:
    stx filename
    sty filename+1
    php
    lda $7e
    sta restore7e+1
    lda $7f
    sta restore7f+1
    txa
    eor #$30
    beq base_ready
    txa
    sec
    sbc #$3d
    asl
base_ready:
    sta addbase+1
    tya
    sec
    sbc #$31
    clc
addbase:
    adc #0
    tax
    lda counts,x
    sta remaining
    lda #'0'
    sta filename+3
retry_load:
    ; Krill owns the serial bits through DDRA. Preserve the VIC bank.
    lda $dd00
    and #$03
    sta $dd00
    ldx #<filename
    ldy #>filename
    jsr $0123
    bcs retry_load
loaded_segment:
    inc filename+3
    dec remaining
    lda remaining
    and #$0f
    bne retry_load
apply_trainers:
    ; At this point the low nibble is zero. Only logical02 retains $80,
    ; only A2 retains $40; ordinary selectors retain zero. No new stack use.
    lda remaining
    and TRAINER_FLAGS
    beq restore7e
    bpl patch_jetpack
    ldx #8
copy_energy:
    lda energy_patch,x
    ; Logical02 is one contiguous engine group. Its $0506 segment is
    ; staged at $b1ff and scattered only after this adapter returns.
    sta $b42f,x
    dex
    bpl copy_energy
    bmi restore7e
patch_jetpack:
    lda #$da
    sta $253b
restore7e:
    lda #0
    sta $7e
restore7f:
    lda #0
    sta $7f
    plp
    ldx #$ff
    ldy #$ff
    lda #$80
    sec
    rts
code_end:
filename: .byte "01-0",0
remaining: .byte 0
counts: .byte 1,$81,5,2,2,2,1,2,4,$42,3,2,4,2,4,2,3,2
energy_patch: .byte $a9,$00,$85,$35,$85,$36,$4c,$8f,$07
energy_patch_end:
    .res TRAINER_FLAGS-*,0
trainer_flags: .byte 0
adapter_end:
.assert TRAINER_ENERGY = $80, error, "Energy marker must be bit 7"
.assert TRAINER_JETPACK = $40, error, "Jetpack marker must be bit 6"
.assert energy_patch_end-energy_patch = 9, error, "Energy patch length changed"
.assert adapter_end <= $03ba, error, "Adapter overlaps original menu data"
