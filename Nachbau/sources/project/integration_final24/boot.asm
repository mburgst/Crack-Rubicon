.encoding "petscii_upper"
// Rubicon build 24 start program: build 17 boot with the TrainerMenuKit menu.
// $1000: image of $0120-$03b9 (JMP, Krill resident, adapter.asm), $1400: stage2.asm,
// $2400: Krill installer. The loader is built with NTSC_COMPATIBILITY and runs on both.
#import "inputs/trainer_config.asm"
#import "build/docs/docs_layout.asm"
#import "build/adapter_layout.asm"
#import "build/menu/trainer-menu-symbols.asm"
.const TOO_MANY_DEVICES = $fc    // Krill: another device on the bus is in the way
.const LOW_IMAGE_SIZE = 666   // JMP + Krill resident + adapter
* = $0801
    .word basic_end
    .word 10
    .byte $9e
    .text "2061"
    .byte 0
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
// Copy staged initialization to RAM that BASE does not overwrite.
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
// The loader could not be installed: say why. A = error of the loader.
boot_error:
    pha
    lda #$37
    sta $01
    lda #0
    sta $d020
    sta $d021
    lda #1
    sta $0286
    lda #$93
    jsr $ffd2
    lda #$1b
    sta $d011
    pla
    ldx #<drive_text
    ldy #>drive_text
    cmp #TOO_MANY_DEVICES
    bne !+
    ldx #<devices_text
    ldy #>devices_text
!:  jsr print_string
boot_stopped:
    jmp boot_stopped

// Every option is OFF after a fresh LOAD (TM_COLD). The menu returns with
// A = 0 for START and A = 1 for DOCS; after DOCS it resumes with the same
// choices and cursor. The menu leaves the display blanked.
trainer_menu:
    jsr TM_COLD
menu_result:
    cmp #TM_RET_DOCS
    beq menu_open_docs
start_game:
    lda #TRAINERS_OFF
    ldx TM_VAL_MASTER
    beq trainers_done
    lda #0
    ldx TM_VAL_LIVES
    beq !+
    ora #TRAINER_LIVES
!:  ldx TM_VAL_ENERGY
    beq !+
    ora #TRAINER_ENERGY
!:  ldx TM_VAL_JETPACK
    beq !+
    ora #TRAINER_JETPACK
// The number item returns 1..5; bits 1..3 carry level-1.
!:  sta menu_flags
    lda TM_VAL_LEVEL
    sec
    sbc #1
    asl
    ora menu_flags
trainers_done:
    ora #TITLE_PENDING
    ldx TM_VAL_RESET
    beq !+
    ora #TRAINER_USED           // before the first title: reset the high scores
!:  sta menu_flags
    rts
menu_resume:
    jsr TM_RESUME
    jmp menu_result

// DOCS is the same independently loadable PRG as on the disk directory.
// SA=0 makes LOAD use $6000, not the embedded $0801 load address; the latter
// would overwrite this running program. The KERNAL is still complete here.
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
    lda docs_loaded             // the guide stays in memory: load it only once
    bne menu_docs_ready
    lda #$1b
    sta $d011
    ldx #<docs_loading_text
    ldy #>docs_loading_text
    jsr print_string
    lda #4
    ldx #<docs_filename
    ldy #>docs_filename
    jsr $ffbd                   // SETNAM
    lda #1
    ldx $ba                     // boot device
    bne !+
    ldx #8
!:  ldy #0                      // SA0: relocate the PRG body
    jsr $ffba                   // SETLFS
    lda #0                      // LOAD, not VERIFY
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
    inc docs_loaded
menu_docs_ready:
    lda #$1b
    sta $d011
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
    jmp menu_resume             // the menu waits for RETURN to be released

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
docs_loaded: .byte 0
docs_filename:
    .text "DOCS"
docs_loading_text:
    .byte 13
    .text "  LOADING GAME DOCS..."
    .byte 0
drive_text:
    .byte 13
    .text " THIS DRIVE CANNOT RUN THE FAST LOADER."
    .byte 13
    .text " RUBICON NEEDS A 1541, 1571 OR 1581, OR"
    .byte 13
    .text " A DEVICE THAT EMULATES ONE COMPLETELY."
    .byte 0
devices_text:
    .byte 13
    .text "  ANOTHER DEVICE IS IN THE WAY."
    .byte 13, 13
    .text "  SWITCH OFF THE OTHER DRIVES AND"
    .byte 13
    .text "  PRINTERS, THEN LOAD RUBICON AGAIN."
    .byte 0
docs_error_text:
    .byte 13
    .text "  DOCS COULD NOT BE LOADED."
    .byte 13, 13
    .text "  INSERT DISK A AND TRY D AGAIN."
    .byte 13, 13
    .text "  PRESS RETURN TO GO BACK TO MENU."
    .byte 0
.errorif * > $1000, "Boot menu overlaps resident staging"
    .fill $1000-*, 0
low_image:
    .byte $4c, <ADAPTER, >ADAPTER
    .import binary "build/krill/ntsc/loader-c64.prg", 2
    .fill low_image+ADAPTER_START-$0120-*, 0
    .import binary "build/adapter.bin"
.errorif *-low_image != LOW_IMAGE_SIZE, "low image size"
    .fill $1400-*, 0
stage2_image:
    .import binary "build/stage2.bin"
    .fill $2400-*, 0
    .import binary "build/krill/ntsc/install-c64.prg", 2
boot_end:
    .fill TM_BASE-*, 0
menu_image:
    .import binary "build/menu/trainer-menu.bin"
menu_end:
.errorif menu_end != TM_END, "Menu binary length mismatch"
.errorif DOCS_ENTRY < boot_end, "DOCS viewer overlaps the running boot program"
.errorif TM_BASE < DOCS_VIEWER_END, "DOCS viewer overlaps the menu"
.errorif TM_END > DOCS_MENU_LOAD_ADDRESS, "DOCS load staging overlaps the menu"
.errorif DOCS_VIEWER_END > DOCS_MENU_LOAD_ADDRESS, "DOCS copy source/destination overlap"
.errorif DOCS_MENU_LOAD_END >= $a000, "DOCS load staging crosses BASIC ROM"
.errorif DOCS_MENU_PAYLOAD_SOURCE+DOCS_PAYLOAD_SIZE != DOCS_MENU_LOAD_END, "DOCS copy length mismatch"
