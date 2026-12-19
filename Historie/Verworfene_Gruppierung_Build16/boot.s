.setcpu "6502"
.include "trainer_config.inc"
.include "docs/build/docs_layout.inc"
.segment "CODE"
.org $0801
.export boot, install_done, copy_done, boot_error, trainer_menu_wait, menu_flags
.export redraw_menu, menu_open_docs, menu_docs_ready, menu_docs_returned
.export menu_docs_load_error, menu_docs_error_wait, boot_end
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
    lda stage2_image+$200,x
    sta $e200,x
    lda stage2_image+$300,x
    sta $e300,x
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
    cpx #(low_image_end-low_image-$200)
    bne copy_low_tail
copy_done:
    lda menu_flags
    sta TRAINER_FLAGS
    jmp $e000
boot_error:
    sta $d020
    jmp boot_error

; The full KERNAL is still available here, before Krill installation and
; before its resident overwrites the system vectors. Every option is OFF
; after a fresh LOAD. Selection survives only within this running game.
trainer_menu:
    lda #0
    sta menu_flags
    sta $d020
    sta $d021
    lda #1
    sta $0286
redraw_menu:
    lda #$93
    jsr $ffd2
    ldx #<menu_title
    ldy #>menu_title
    jsr print_string
    ldx #<lives_text
    ldy #>lives_text
    jsr print_string
    lda menu_flags
    and #TRAINER_LIVES
    jsr print_status
    ldx #<energy_text
    ldy #>energy_text
    jsr print_string
    lda menu_flags
    and #TRAINER_ENERGY
    jsr print_status
    ldx #<jetpack_text
    ldy #>jetpack_text
    jsr print_string
    lda menu_flags
    and #TRAINER_JETPACK
    jsr print_status
    ldx #<menu_footer
    ldy #>menu_footer
    jsr print_string
trainer_menu_wait:
    jsr $ffe4
    cmp #'D'
    beq menu_open_docs
    cmp #$c4                    ; shifted D / uppercase in lowercase mode
    beq menu_open_docs
    cmp #'1'
    beq toggle_lives
    cmp #'2'
    beq toggle_energy
    cmp #'3'
    beq toggle_jetpack
    cmp #$0d
    beq start_game
    cmp #' '
    beq start_game
    lda $dc00
    and #$10
    beq start_game
    jmp trainer_menu_wait
toggle_lives:
    lda #TRAINER_LIVES
    bne toggle_option
toggle_energy:
    lda #TRAINER_ENERGY
    bne toggle_option
toggle_jetpack:
    lda #TRAINER_JETPACK
toggle_option:
    eor menu_flags
    sta menu_flags
    jmp redraw_menu
start_game:
    rts

; DOCS is the same independently loadable PRG as on the disk directory.
; SA=0 makes LOAD use $6000, not the embedded $0801 load address; the latter
; would overwrite this running menu. Generated offsets exclude the PRG header
; after KERNAL LOAD. No loader has been installed at this point.
menu_open_docs:
    lda menu_flags
    pha
    lda #$37
    sta $01
    cli
    lda #$93
    jsr $ffd2
    ldx #<docs_loading_text
    ldy #>docs_loading_text
    jsr print_string
    lda #4
    ldx #<docs_filename
    ldy #>docs_filename
    jsr $ffbd                   ; SETNAM
    lda #1
    ldx #8
    ldy #0                      ; SA0: relocate the PRG body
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
    pla
    sta menu_flags
    jmp redraw_menu

menu_docs_load_error:
    pla
    sta menu_flags
    lda #$93
    jsr $ffd2
    ldx #<docs_error_text
    ldy #>docs_error_text
    jsr print_string
menu_docs_error_wait:
    jsr $ffe4
    cmp #$0d
    bne menu_docs_error_wait
menu_docs_error_release_fire:
    lda $dc00
    and #$10
    beq menu_docs_error_release_fire
menu_docs_error_drain_keys:
    jsr $ffe4
    bne menu_docs_error_drain_keys
    jmp redraw_menu             ; never fall through to start_game

print_status:
    beq status_off
    ldx #<on_text
    ldy #>on_text
    jmp print_string
status_off:
    ldx #<off_text
    ldy #>off_text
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
menu_title:
    .byte "             RUBICON",13
    .byte "           KRILL IRQ",13,13,0
lives_text: .byte "  1  UNLIMITED LIVES        ",0
energy_text: .byte "  2  UNLIMITED ENERGY       ",0
jetpack_text: .byte "  3  LEVEL 1 JETPACK BONUS  ",0
on_text: .byte "ON",13,13,0
off_text: .byte "OFF",13,13,0
menu_footer:
    .byte "  D  GAME DOCS",13,13
    .byte "  SPACE / RETURN / FIRE: START",13,13
    .byte "  DURING PLAY:",13
    .byte "  ",$5f,"  LEVELSKIP",13
    .byte "  F1 REFILL ENERGY",13
    .byte "  F3 INVINCIBLE ON/OFF",13,13
    .byte "  ENERGY DOES NOT STOP ALL HAZARDS.",13
    .byte "  COLLECT THE JETPACK IN THE GAME.",0
menu_footer_end:
.assert menu_footer_end-menu_footer <= 256, error, "Menu footer exceeds print_string capacity"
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
low_image:
    .incbin "build/low_resident.bin"
low_image_end:
    .res $1400-*,0
stage2_image:
    .incbin "build/stage2.bin"
    .res $1800-*,0
    .res $2400-*,0
installer:
    .incbin "../dali_capacity/resident_builds/compact_noio_compdonly/install-c64.prg",2
boot_end:
.assert DOCS_ENTRY >= boot_end, error, "DOCS viewer overlaps the running boot program"
.assert DOCS_VIEWER_END <= DOCS_MENU_LOAD_ADDRESS, error, "DOCS copy source/destination overlap"
.assert DOCS_MENU_LOAD_END < $a000, error, "DOCS load staging crosses BASIC ROM"
.assert DOCS_MENU_PAYLOAD_SOURCE+DOCS_PAYLOAD_SIZE = DOCS_MENU_LOAD_END, error, "DOCS copy length mismatch"
