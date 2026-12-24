.encoding "petscii_upper"
#import "inputs/trainer_config.asm"
// The NTSC-capable Krill resident is one byte longer than the build 17 one and
// ends at $031c. The segment lookup below is three bytes shorter in exchange, so
// everything from loaded_segment on keeps its build 17 address (BASE patches $035e).
* = $031f

// X/Y are the original two ASCII selector characters. Every option loads
// the same normal visible PRGs. Trainer flags do not select duplicate files.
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
    tya                         // ASCII '1'.. ; the table index allows for the $31
    clc
addbase:
    adc #0
    tax
    lda counts-$31,x
    sta remaining
    lda #'0'
    sta filename+3
retry_load:
    // Krill owns the serial bits through DDRA. Preserve the VIC bank.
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
    // At this point the low nibble is zero. Only logical02 retains $80,
    // only A2 retains $40// ordinary selectors retain zero. No new stack use.
    lda remaining
    and TRAINER_FLAGS
    beq restore7e
    bpl patch_jetpack
    ldx #8
copy_energy:
    lda energy_patch,x
    // All four logical02 segments have returned to their original targets.
    sta $0736,x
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
filename: .text "01-0"
    .byte 0
remaining: .byte 0
counts: .byte 1,$84,5,2,2,3,1,2,7,$42,4,2,7,2,4,2,4,2
energy_patch: .byte $a9,$00,$85,$35,$85,$36,$4c,$8f,$07
energy_patch_end:
    .fill TRAINER_FLAGS-*, 0
trainer_flags: .byte 0
adapter_end:
.errorif TRAINER_ENERGY != $80, "Energy marker must be bit 7"
.errorif TRAINER_JETPACK != $40, "Jetpack marker must be bit 6"
.errorif energy_patch_end-energy_patch != 9, "Energy patch length changed"
.errorif adapter_end > $03ba, "Adapter overlaps original menu data"
.errorif loaded_segment != $035e, "BASE patches the instruction at $035e"
