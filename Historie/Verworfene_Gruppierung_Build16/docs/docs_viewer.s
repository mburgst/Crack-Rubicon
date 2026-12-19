; Rubicon quick-guide viewer. Entry/return ABI is described in VIEWER_ABI.txt.
; The viewer lives at $4000 and returns with RTS. It never installs a loader.
; KERNAL default screen/keyboard services must be active, IRQs enabled,
; and I/O + KERNAL visible ($01=$37 in the startup menu).
.setcpu "6502"
.segment "CODE"
.org $4000
.export docs_entry, docs_end, docs_page_index
.export docs_key_wait, docs_exit, docs_redraw

CHROUT = $ffd2
GETIN  = $ffe4
TEXT_PTR = $fb

; Preserve caller status, the two temporary zero-page bytes, and text colour.
; A/X/Y and the KERNAL cursor/screen state are clobbered by this UI.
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
    lda #$8e                    ; uppercase/graphics character set
    jsr CHROUT
    lda #5                      ; white text
    jsr CHROUT

docs_redraw:
    lda #$93
    jsr CHROUT
    lda docs_page_index
    asl a
    tax
    lda docs_page_table,x
    sta TEXT_PTR
    lda docs_page_table+1,x
    sta TEXT_PTR+1
    jsr docs_print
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

docs_key_wait:
    jsr GETIN
    cmp #$0d
    beq docs_exit
    cmp #' '
    beq docs_next
    cmp #'B'
    beq docs_previous
    cmp #$c2                    ; shifted B also means previous
    beq docs_previous
    jmp docs_key_wait

docs_next:
    inc docs_page_index
    lda docs_page_index
    cmp #DOCS_PAGE_COUNT
    bcc docs_redraw
    lda #0                      ; wrap last page to first
    sta docs_page_index
    jmp docs_redraw

docs_previous:
    lda docs_page_index
    bne :+
    lda #DOCS_PAGE_COUNT         ; wrap first page to last
    sta docs_page_index
:
    dec docs_page_index
    jmp docs_redraw

docs_exit:
    lda #$93                    ; clean BASIC/menu return screen
    jsr CHROUT
    pla
    sta $0286
    pla
    sta $fc
    pla
    sta $fb
    plp
    rts

; Null-terminated PETSCII string. No assumptions about X/Y after CHROUT.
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
    ; The generated page has exactly 21 rows. Row 21 stays blank;
    ; controls appear on row 22 and the page counter on row 23.
    .byte 13,"SPACE NEXT / B BACK / RETURN EXIT",13,"PAGE ",0

.include "build/docs_text.inc"
docs_end:
.assert docs_end <= $6000, error, "DOCS viewer overlaps menu load staging"
