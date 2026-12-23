.encoding "petscii_upper"
// Rubicon game guide: viewer and text at $4000, returns with RTS.
// KERNAL screen and keyboard services must be active, IRQs enabled, $01=$37.
// Keys: SPACE or cursor right = next, B or cursor left = back, RETURN = leave.
// Joystick port 2: left/right = page, fire = leave.
.const DOCS_PAGE_COUNT = 6
* = $4000

.label CHROUT = $ffd2
.label GETIN = $ffe4
.label TEXT_PTR = $fb

// Preserve caller status, the two temporary zero-page bytes, and text colour.
// A/X/Y and the KERNAL cursor/screen state are clobbered by this UI.
docs_entry:
    php
    cld
    lda $fb
    pha
    lda $fc
    pha
    lda $0286
    pha
    lda #0
    sta docs_page_index
    lda #$8e                    // uppercase/graphics character set
    jsr CHROUT
    lda #5                      // white text
    jsr CHROUT

docs_redraw:
    lda #$93
    jsr CHROUT
    lda docs_page_index
    asl
    tax
    lda docs_page_table,x
    sta TEXT_PTR
    lda docs_page_table+1,x
    sta TEXT_PTR+1
    jsr docs_print
    ldx #23
    ldy #0
    clc
    jsr $fff0                   // footer position
    lda #<docs_footer
    sta TEXT_PTR
    lda #>docs_footer
    sta TEXT_PTR+1
    jsr docs_print
    lda docs_page_index
    clc
    adc #'1'
    jsr CHROUT
    lda #'/'
    jsr CHROUT
    lda #('0'+DOCS_PAGE_COUNT)
    jsr CHROUT

docs_stick_release:             // one page per push, and ignore the fire that opened the guide
    lda $dc00
    and #$1c
    cmp #$1c
    bne docs_stick_release
docs_key_wait:
    jsr GETIN
    cmp #$0d
    beq docs_exit
    cmp #' '
    beq docs_next
    cmp #'B'
    beq docs_previous
    cmp #$c2                    // shifted B also means previous
    beq docs_previous
    cmp #157
    beq docs_previous
    cmp #29
    beq docs_next
    tax
    bne docs_key_wait
    lda $cb                     // no key held: rows are idle, the port 2 stick can be read
    cmp #$40
    bne docs_key_wait
    lda $dc00
    lsr
    lsr
    lsr
    bcc docs_previous
    lsr
    bcc docs_next
    lsr
    bcc docs_exit
    jmp docs_key_wait

docs_next:
    inc docs_page_index
    lda docs_page_index
    cmp #DOCS_PAGE_COUNT
    bcc !+
    lda #0                      // wrap last page to first
    sta docs_page_index
!:
    jmp docs_redraw

docs_previous:
    lda docs_page_index
    bne !+
    lda #DOCS_PAGE_COUNT         // wrap first page to last
    sta docs_page_index
!:
    dec docs_page_index
    jmp docs_redraw

docs_exit:
    lda #$93                    // clean BASIC/menu return screen
    jsr CHROUT
    pla
    sta $0286
    pla
    sta $fc
    pla
    sta $fb
    plp
    rts

// Null-terminated PETSCII string. No assumptions about X/Y after CHROUT.
docs_print:
    ldy #0
    lda (TEXT_PTR),y
    beq docs_print_done
    jsr CHROUT
    inc TEXT_PTR
    bne docs_print
    inc TEXT_PTR+1
    jmp docs_print
docs_print_done:
    rts

docs_page_index:
    .byte 0

docs_footer:
    .byte 159
    .text "SPACE NEXT  B BACK  RETURN EXIT   "
    .byte 0

#import "docs_pages.asm"
docs_end:
.errorif docs_end > $6000, "DOCS viewer overlaps menu load staging"
