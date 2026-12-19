; Standalone C64 BASIC/SYS program. LOAD"DOCS",8,1 then RUN.
; It copies the separately linked viewer/text to $4000 and tail-jumps there.
; The viewer's RTS returns directly to BASIC's SYS caller.
.setcpu "6502"
.include "build/docs_size.inc"
.segment "CODE"
.org $0801
.export docs_boot, docs_payload, docs_prg_end

    .word basic_end
    .word 10
    .byte $9e,"2061",0
basic_end:
    .word 0

docs_boot:
    .assert docs_boot = 2061, error, "BASIC SYS entry must be 2061"
    lda $fb
    pha
    lda $fc
    pha
    lda $fd
    pha
    lda $fe
    pha
    lda #<docs_payload
    sta $fb
    lda #>docs_payload
    sta $fc
    lda #<DOCS_ENTRY
    sta $fd
    lda #>DOCS_ENTRY
    sta $fe
    ldx #>DOCS_PAYLOAD_SIZE
    beq copy_tail
copy_page:
    ldy #0
copy_page_byte:
    lda ($fb),y
    sta ($fd),y
    iny
    bne copy_page_byte
    inc $fc
    inc $fe
    dex
    bne copy_page
copy_tail:
    ldy #0
copy_tail_byte:
    cpy #<DOCS_PAYLOAD_SIZE
    beq copy_finished
    lda ($fb),y
    sta ($fd),y
    iny
    bne copy_tail_byte
copy_finished:
    pla
    sta $fe
    pla
    sta $fd
    pla
    sta $fc
    pla
    sta $fb
    jmp DOCS_ENTRY

docs_payload:
    .incbin "build/docs_viewer.bin"
docs_prg_end:
