!cpu 6510
* = $0200
entry:
    sei
    cld
    lda #$35
    sta $01
    ldx #$06
    lda #$93
    jsr depack
success:
    jmp success
* = $0300
depack:
!source "configured_depacker.asm"
depack_end:
