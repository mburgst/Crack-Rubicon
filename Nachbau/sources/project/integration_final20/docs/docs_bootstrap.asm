.encoding "petscii_upper"
// Standalone C64 BASIC/SYS program. LOAD"DOCS",8,1 then RUN.
// It copies the separately linked viewer/text to $4000 and tail-jumps there.
// The viewer's RTS returns directly to BASIC's SYS caller.
#import "docs_size.asm"
* = $0801

    .word basic_end
    .word 10
    .byte $9e
    .text "2061"
    .byte 0
basic_end:
    .word 0

docs_boot:
    .errorif docs_boot != 2061, "BASIC SYS entry must be 2061"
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
    .import binary "docs_viewer.bin"
docs_prg_end:
