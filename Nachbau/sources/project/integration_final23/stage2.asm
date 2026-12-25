.encoding "petscii_upper"
#import "inputs/trainer_config.asm"
* = $e000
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
    // Use the original game's existing unlimited-lives flag. No life-code
    // patch is needed, and its original self-check remains byte-for-byte.
    lda TRAINER_FLAGS
    and #TRAINER_LIVES
    beq lives_ready
    lda #$9f
    sta $0504
lives_ready:
    // Lives are done, bit 0 now tells the music which system this is.
    lsr TRAINER_FLAGS
!:  lda $d012                   // low byte of the last raster line: PAL $37, NTSC $05 or $06
!w: cmp $d012
    beq !w-
    bmi !-
    cmp #$20                    // C = 1 on PAL
    rol TRAINER_FLAGS
    lda TRAINER_FLAGS
    eor #TRAINER_NTSC
    sta TRAINER_FLAGS
    // Restore the original game's starting ZP and its small stack area.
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
base_name: .text "BASE"
    .byte 0
original_zp: .import binary "../../../inputs/entry_reference/entry_ram.bin", 2, $fe
original_stack: .import binary "../../../inputs/entry_reference/entry_ram.bin", $100, $20
    .errorif * > $e200, "Stage2 exceeds its two copied pages"
