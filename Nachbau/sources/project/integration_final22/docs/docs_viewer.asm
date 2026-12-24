// Rubicon game guide: viewer and text at $4000, returns with RTS.
// KERNAL keyboard services must be active, IRQs enabled, $01=$37, screen at $0400.
// Keys: cursor right/down or SPACE = next page; cursor left/up, SHIFT+SPACE or B = previous page;
// RETURN, D, RUN/STOP or left arrow = leave. Joystick port 2: stick = page, fire = leave.
// Every cell is written once per page and nothing is cleared first, so turning a page does not flicker.
.const DOCS_PAGE_COUNT = 7
.const COLOR_TITLE = 7
.const COLOR_LINE = 9
.const COLOR_TEXT = 15
.const COLOR_FOOT = 12
.label GETIN = $ffe4
.label SCREEN = $0400
.label TEXT_PTR = $fb
.encoding "screencode_upper"
* = $4000

docs_entry:
    php
    cld
    lda $fb
    pha
    lda $fc
    pha
    lda $d020
    pha
    lda $d021
    pha
    lda $cc
    pha
    lda #$8e                    // uppercase/graphics character set
    jsr $ffd2
    lda #1                      // no blinking cursor over the page
    sta $cc
    lda #0
    sta docs_page_index
    jsr docs_render
    jsr docs_release            // the key or fire that opened the guide does nothing here
docs_key_wait:
    jsr GETIN
    ldx #docs_key_count-1
!:  cmp docs_keys,x
    beq docs_key
    dex
    bpl !-
    lda $cb                     // no key held: rows are idle, the port 2 stick can be read
    cmp #$40
    bne docs_key_wait
    lda $dc00
    lsr
    bcc docs_previous           // up
    lsr
    bcc docs_next               // down
    lsr
    bcc docs_previous           // left
    lsr
    bcc docs_next               // right
    lsr
    bcs docs_key_wait
docs_exit:                      // fire
    jsr docs_release            // the caller must not see the same key again
    pla
    sta $cc
    pla
    sta $d021
    pla
    sta $d020
    lda #$93                    // clean BASIC/menu return screen
    jsr $ffd2
    pla
    sta $fc
    pla
    sta $fb
    plp
    rts
docs_key:
    cpx #docs_keys_back-docs_keys
    bcc docs_exit
    cpx #docs_keys_next-docs_keys
    bcs docs_next
docs_previous:
    ldx docs_page_index
    bne !+
    ldx #DOCS_PAGE_COUNT        // wrap first page to last
!:  dex
    jmp docs_turn
docs_next:
    ldx docs_page_index
    inx
    cpx #DOCS_PAGE_COUNT
    bcc docs_turn
    ldx #0                      // wrap last page to first
docs_turn:
    stx docs_page_index
    jsr docs_render
    jsr docs_stick_release      // one page per push; held keys repeat as in BASIC
    jmp docs_key_wait

docs_release:
    lda $cb
    cmp #$40
    bne docs_release
    jsr docs_stick_release
    lda #0
    sta $c6                     // forget repeated keys
    rts
docs_stick_release:
    lda $cb                     // a held key also changes $dc00
    cmp #$40
    bne !+
    lda $dc00
    and #$1f
    cmp #$1f
    bne docs_stick_release
!:  rts

// ---- draw one page: rows 1 title, 2 line, 4-21 text, 22 line, 23 footer ----
docs_render:
!:  lda $d012                   // start below the picture
    cmp #$fb
    bne !-
    lda #0
    sta $d020
    sta $d021
    lda docs_page_index
    asl
    tax
    lda docs_page_table,x
    sta TEXT_PTR
    lda docs_page_table+1,x
    sta TEXT_PTR+1
    ldx #1
    lda #COLOR_TITLE
    jsr docs_text_row
    lda docs_page_index
    clc
    adc #'1'
    sta SCREEN+1*40+36
    lda #'/'
    sta SCREEN+1*40+37
    lda #'0'+DOCS_PAGE_COUNT
    sta SCREEN+1*40+38
    ldx #4
!:  lda #COLOR_TEXT
    jsr docs_text_row
    inx
    cpx #22
    bne !-
    lda #<docs_footer
    sta TEXT_PTR
    lda #>docs_footer
    sta TEXT_PTR+1
    ldx #23
    jsr docs_foot_row
    ldx #0                      // the text pointer now stands at an end mark: empty rows
    jsr docs_foot_row
    ldx #3
    jsr docs_foot_row
    ldx #24
    jsr docs_foot_row
    ldy #39
!:  lda #$40                    // the two lines
    sta SCREEN+2*40,y
    sta SCREEN+22*40,y
    lda #COLOR_LINE
    sta $d800+2*40,y
    sta $d800+22*40,y
    dey
    bpl !-
    rts

docs_foot_row:
    lda #COLOR_FOOT
// Draw the next text line into row X with colour A, padded with spaces. Keeps X.
docs_text_row:
    sta docs_color+1
    lda docs_row_lo,x
    sta docs_put+1
    sta docs_put_color+1
    lda docs_row_hi,x
    sta docs_put+2
    clc
    adc #$d4                    // $0400 -> $d800
    sta docs_put_color+2
    stx docs_row
    ldx #0
    ldy #0
    lda #$20                    // left margin
    bne docs_put
docs_next_char:
    lda (TEXT_PTR),y
    cmp #$fe
    bcs docs_pad                // end of line or page: the pointer waits there
    inc TEXT_PTR
    bne docs_put
    inc TEXT_PTR+1
    bne docs_put
docs_pad:
    lda #$20
docs_put:
    sta $ffff,x
docs_color:
    lda #0
docs_put_color:
    sta $ffff,x
    inx
    cpx #40
    bne docs_next_char
    lda (TEXT_PTR),y
    cmp #$ff                    // $fe: stay, the other rows stay empty
    bne !+
    inc TEXT_PTR
    bne !+
    inc TEXT_PTR+1
!:  ldx docs_row
    rts

docs_row_lo: .fill 25, <(SCREEN+i*40)
docs_row_hi: .fill 25, >(SCREEN+i*40)

docs_keys:       .byte $0d, $44, $03, $5f                 // leave: RETURN, D, RUN/STOP, left arrow
docs_keys_back:  .byte $9d, $91, $a0, $42                 // cursor left/up, SHIFT+SPACE, B
docs_keys_next:  .byte $1d, $11, $20                      // cursor right/down, SPACE
.label docs_key_count = *-docs_keys

docs_page_index: .byte 0
docs_row:        .byte 0

docs_footer:
    .text "LEFT/RIGHT PAGE     RETURN/FIRE EXIT"
    .byte $fe

#import "docs_pages.asm"
docs_end:
.errorif docs_end > $6000, "DOCS viewer overlaps menu load staging"
