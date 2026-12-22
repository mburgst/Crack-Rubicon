; Rubicon build 19 start program: build 17 boot with the TrainerMenuKit menu.
; Everything from $1000 on (low resident, stage 2, Krill installer) is taken
; unchanged from the build 17 start program. Only the menu below $1000 and
; the menu binary at TM_BASE are new.
.setcpu "6502"
.include "inputs/trainer_config.inc"
.include "inputs/docs_layout.inc"
.include "build/menu/trainer-menu.inc"
.segment "CODE"
.org $0801
.export boot, install_done, copy_done, boot_error, menu_flags, menu_docs_ready
.export menu_docs_returned, menu_docs_load_error, menu_docs_error_wait, boot_end
.export trainer_menu, menu_resume, start_game
    .word basic_end
    .word 10
    .byte $9e,"2061",0
basic_end:
    .word 0
boot:
    jsr trainer_menu
    sei
    lda #$7f
    sta $dc0d
    sta $dd0d
    lda $dc0d
    lda $dd0d
    lda #$00
    sta $d01a
    sta $d015
    sta $d020
    sta $d021
    lda #$0b
    sta $d011
    lda #$37
    sta $01
    jsr $2400
    bcs boot_error
install_done:
    sei
    lda #$7f
    sta $dc0d
    sta $dd0d
    lda $dc0d
    lda $dd0d
    lda #$00
    sta $d01a
    ldx #$1f
    txs
    lda #$35
    sta $01
    ; Copy staged initialization to RAM that BASE does not overwrite.
    ldx #$00
copy_stage2:
    lda stage2_image,x
    sta $e000,x
    lda stage2_image+$100,x
    sta $e100,x
    inx
    bne copy_stage2
    ldx #$00
copy_low:
    lda low_image,x
    sta $0120,x
    lda low_image+$100,x
    sta $0220,x
    inx
    bne copy_low
    ldx #$00
copy_low_tail:
    lda low_image+$200,x
    sta $0320,x
    inx
    cpx #(LOW_IMAGE_SIZE-$200)
    bne copy_low_tail
copy_done:
    lda menu_flags
    sta TRAINER_FLAGS
    jmp $e000
boot_error:
    sta $d020
    jmp boot_error

; Every option is OFF after a fresh LOAD (TM_COLD). The menu returns with
; A = 0 for START and A = 1 for DOCS; after DOCS it resumes with the same
; choices and cursor. The menu leaves the display blanked.
trainer_menu:
    jsr TM_COLD
menu_result:
    cmp #TM_RET_DOCS
    beq menu_open_docs
start_game:
    lda #0
    ldx TM_VAL_LIVES
    beq :+
    ora #TRAINER_LIVES
:   ldx TM_VAL_ENERGY
    beq :+
    ora #TRAINER_ENERGY
:   ldx TM_VAL_JETPACK
    beq :+
    ora #TRAINER_JETPACK
    ; The number item returns 1..5; bits 1..3 carry level-1.
:   sta menu_flags
    lda TM_VAL_LEVEL
    sec
    sbc #1
    asl
    ora menu_flags
    sta menu_flags
    rts
menu_resume:
    jsr TM_RESUME
    jmp menu_result

; DOCS is the same independently loadable PRG as on the disk directory.
; SA=0 makes LOAD use $6000, not the embedded $0801 load address; the latter
; would overwrite this running program. The KERNAL is still complete here.
menu_open_docs:
    lda #$37
    sta $01
    lda #0
    sta $d020
    sta $d021
    lda #1
    sta $0286
    cli
    lda #$93
    jsr $ffd2
    lda #$1b
    sta $d011
    ldx #<docs_loading_text
    ldy #>docs_loading_text
    jsr print_string
    lda #4
    ldx #<docs_filename
    ldy #>docs_filename
    jsr $ffbd                   ; SETNAM
    lda #1
    ldx $ba                     ; boot device
    bne :+
    ldx #8
:   ldy #0                      ; SA0: relocate the PRG body
    jsr $ffba                   ; SETLFS
    lda #0                      ; LOAD, not VERIFY
    ldx #<DOCS_MENU_LOAD_ADDRESS
    ldy #>DOCS_MENU_LOAD_ADDRESS
    jsr $ffd5
    bcs menu_docs_load_error
    cpx #<DOCS_MENU_LOAD_END
    bne menu_docs_load_error
    cpy #>DOCS_MENU_LOAD_END
    bne menu_docs_load_error
    lda $fd
    pha
    lda $fe
    pha
    lda #<DOCS_MENU_PAYLOAD_SOURCE
    sta $fb
    lda #>DOCS_MENU_PAYLOAD_SOURCE
    sta $fc
    lda #<DOCS_ENTRY
    sta $fd
    lda #>DOCS_ENTRY
    sta $fe
    ldx #>DOCS_PAYLOAD_SIZE
    beq menu_docs_copy_tail
menu_docs_copy_page:
    ldy #0
menu_docs_copy_page_byte:
    lda ($fb),y
    sta ($fd),y
    iny
    bne menu_docs_copy_page_byte
    inc $fc
    inc $fe
    dex
    bne menu_docs_copy_page
menu_docs_copy_tail:
    ldy #0
menu_docs_copy_tail_byte:
    cpy #<DOCS_PAYLOAD_SIZE
    beq menu_docs_copy_done
    lda ($fb),y
    sta ($fd),y
    iny
    bne menu_docs_copy_tail_byte
menu_docs_copy_done:
    pla
    sta $fe
    pla
    sta $fd
menu_docs_ready:
    jsr DOCS_ENTRY
menu_docs_returned:
    jmp menu_resume

menu_docs_load_error:
    lda #$93
    jsr $ffd2
    ldx #<docs_error_text
    ldy #>docs_error_text
    jsr print_string
menu_docs_error_wait:
    jsr $ffe4
    cmp #$0d
    bne menu_docs_error_wait
    jmp menu_resume             ; the menu waits for RETURN to be released

print_string:
    stx $fb
    sty $fc
    ldy #0
print_loop:
    lda ($fb),y
    beq print_done
    jsr $ffd2
    iny
    bne print_loop
print_done:
    rts
menu_flags: .byte 0
docs_filename:
    .byte "DOCS"
docs_loading_text:
    .byte 13,"  LOADING GAME DOCS...",0
docs_error_text:
    .byte 13,"  DOCS COULD NOT BE LOADED.",13,13
    .byte "  INSERT DISK A AND TRY D AGAIN.",13,13
    .byte "  PRESS RETURN TO GO BACK TO MENU.",0
.assert * <= $1000, error, "Boot menu overlaps resident staging"
    .res $1000-*,0
; Build 17 bytes $1000..$3F5E: low resident at $1000, stage 2 at $1400,
; Krill installer at $2400 (offset 2 + $1000-$0801 = $0801 in the PRG file).
low_image:
    .incbin "inputs/build17_RUBICON_unpacked.prg", $0801, $0400
stage2_image = $1400
LOW_IMAGE_SIZE = 666          ; build 17 low_resident.bin (JMP + Krill resident + adapter)
    .incbin "inputs/build17_RUBICON_unpacked.prg", $0c01
boot_end:
    .res TM_BASE-*,0
menu_image:
    .incbin "build/menu/trainer-menu.bin"
menu_end:
.assert menu_end = TM_END, error, "Menu binary length mismatch"
.assert DOCS_ENTRY >= boot_end, error, "DOCS viewer overlaps the running boot program"
.assert TM_BASE >= DOCS_VIEWER_END, error, "DOCS viewer overlaps the menu"
.assert TM_END <= DOCS_MENU_LOAD_ADDRESS, error, "DOCS load staging overlaps the menu"
.assert DOCS_VIEWER_END <= DOCS_MENU_LOAD_ADDRESS, error, "DOCS copy source/destination overlap"
.assert DOCS_MENU_LOAD_END < $a000, error, "DOCS load staging crosses BASIC ROM"
.assert DOCS_MENU_PAYLOAD_SOURCE+DOCS_PAYLOAD_SIZE = DOCS_MENU_LOAD_END, error, "DOCS copy length mismatch"
