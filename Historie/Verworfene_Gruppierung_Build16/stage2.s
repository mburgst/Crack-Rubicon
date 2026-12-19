.setcpu "6502"
.include "trainer_config.inc"
.segment "CODE"
.org $e000
.export start, before_game, after_base, load_error
start:
    sei
    ldx #$1f
    txs
    lda #$35
    sta $01
    lda $dd00
    and #$03
    sta $dd00
    ldx #<base_name
    ldy #>base_name
    jsr $0123
    bcc after_base
    jmp load_error
after_base:
    sei
    ; Use the original game's existing unlimited-lives flag. No life-code
    ; patch is needed, and its original self-check remains byte-for-byte.
    lda TRAINER_FLAGS
    and #TRAINER_LIVES
    beq lives_ready
    lda #$9f
    sta $0504
lives_ready:
    ; Restore the original game's starting ZP and its small stack area.
    ldx #$fd
zp_loop:
    lda original_zp,x
    sta $02,x
    dex
    cpx #$ff
    bne zp_loop
    ldx #$1f
stack_loop:
    lda original_stack,x
    sta $0100,x
    dex
    bpl stack_loop
    lda #$2f
    sta $00
    lda #$35
    sta $01
    lda #$7f
    sta $dc0d
    sta $dd0d
    lda $dc0d
    lda $dd0d
    lda #$ff
    sta $dc02
    lda #$00
    sta $dc03
    sta $d01a
    sta $d015
    sta $d020
    sta $d021
    lda #$7f
    sta $dc00
    lda #$03
    sta $dd02
    lda #$03
    sta $dd00
    lda #$0b
    sta $d011
    lda #$d8
    sta $d016
    lda #$29
    sta $d018
    lda #$ff
    sta $d019
    cld
    ldx #$1b
    txs
    lda #$1a
    ldx #$0f
    ldy #$52
before_game:
    jmp $1c71
load_error:
    sta $d020
    jmp load_error
base_name: .byte "BASE",0
original_zp: .incbin "entry_reference/entry_ram.bin",2,$fe
original_stack: .incbin "entry_reference/entry_ram.bin",$100,$20
    .res $e200-*,0
engine_group_helper:
    .incbin "build/engine_group.bin"
    .assert * <= $e400, error, "Engine group helper exceeds transient stage2 allocation"
