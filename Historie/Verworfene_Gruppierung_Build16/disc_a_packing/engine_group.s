; One-time logical02 grouping helper, built entirely from local analysis.
; Parent wrapper includes this source from integration_hotkeys/.
;
; Enter ONLY through patched original JSR at $1CC7. Replace its existing
; return address with engine_loaded-1, then tail-JMP to the original low
; adapter. This adds no stack depth during the live title-music IRQ load.
; The adapter's ordinary RTS consumes that original frame. After scatter,
; JMP $1CCA therefore has exactly the original post-load stack pointer.
;
; Required adapter changes, otherwise identical: logical02 count $84->$81;
; energy trainer STA target $0736->$B42F in the staged engine3 payload.
; Keep the visible group named 02-0 with the current filename adapter.
;
; No SEI/CLI/PHP/PHA/JSR or zero-page scratch. The adapter preserves $7E/F.
; The helper itself preserves I, V, D and the IRQ vector at $FFFE/$FFFF.
; It returns A=$80, X=Y=$FF, C=1, N=1, Z=0 through the fixed continuation.

.setcpu "6502"
.include "engine_group_layout.inc"
.segment "CODE"
.org ENGINE_GROUP_ENTRY
.export engine_group_start, engine_loaded, engine_group_end
.export engine_copy_setup, engine_copy_read, engine_copy_write
.export engine_restore_read, engine_restore_write, engine_group_return
.export engine_copy_segment, engine_left_lo, engine_left_hi
.export engine_sources_lo, engine_sources_hi, engine_destinations_lo, engine_destinations_hi
.export engine_lengths_lo, engine_lengths_hi, engine_restore_pattern

engine_group_start:
        tsx
        lda #<(engine_loaded-1)
        sta $0101,x
        lda #>(engine_loaded-1)
        sta $0102,x
        ldx #'0'
        ldy #'2'
        jmp $0120

engine_loaded:
        lda #0
        sta engine_copy_segment
engine_copy_setup:
        ldx engine_copy_segment
        lda engine_sources_lo,x
        sta engine_copy_read+1
        lda engine_sources_hi,x
        sta engine_copy_read+2
        lda engine_destinations_lo,x
        sta engine_copy_write+1
        lda engine_destinations_hi,x
        sta engine_copy_write+2
        lda engine_lengths_lo,x
        sta engine_left_lo
        lda engine_lengths_hi,x
        sta engine_left_hi
        ldy #0
engine_copy_read:
        lda $ffff,y
engine_copy_write:
        sta $ffff,y
        iny
        bne engine_copy_no_wrap
        inc engine_copy_read+2
        inc engine_copy_write+2
engine_copy_no_wrap:
        dec engine_left_lo
        bne engine_copy_read
        dec engine_left_hi
        bne engine_copy_read
        inc engine_copy_segment
        lda engine_copy_segment
        cmp #3
        bcc engine_copy_setup

        ; Restore the exact original BASE bytes in temporary A000..C1F6.
        ; The whole 8695-byte region was checked to repeat 13 0B 19.
        lda #<ENGINE_RESTORE_START
        sta engine_restore_write+1
        lda #>ENGINE_RESTORE_START
        sta engine_restore_write+2
        lda #<ENGINE_RESTORE_SIZE
        sta engine_left_lo
        lda #>(ENGINE_RESTORE_SIZE+$ff)
        sta engine_left_hi
        ldx #0
        ldy #0
engine_restore_read:
        lda engine_restore_pattern,x
engine_restore_write:
        sta $ffff,y
        inx
        cpx #3
        bcc engine_restore_index_ready
        ldx #0
engine_restore_index_ready:
        iny
        bne engine_restore_no_wrap
        inc engine_restore_write+2
engine_restore_no_wrap:
        dec engine_left_lo
        bne engine_restore_read
        dec engine_left_hi
        bne engine_restore_read

engine_group_return:
        ldx #$ff
        ldy #$ff
        lda #$80
        sec
        jmp ENGINE_ORIGINAL_RESUME

engine_copy_segment: .byte 0
engine_left_lo: .byte 0
engine_left_hi: .byte 0
engine_sources_lo: .byte <ENGINE_STAGE_0, <ENGINE_STAGE_3, <ENGINE_STAGE_1
engine_sources_hi: .byte >ENGINE_STAGE_0, >ENGINE_STAGE_3, >ENGINE_STAGE_1
engine_destinations_lo: .byte <ENGINE_FINAL_0, <ENGINE_FINAL_3, <ENGINE_FINAL_1
engine_destinations_hi: .byte >ENGINE_FINAL_0, >ENGINE_FINAL_3, >ENGINE_FINAL_1
engine_lengths_lo: .byte <ENGINE_SIZE_0, <ENGINE_SIZE_3, <ENGINE_SIZE_1
; DEC-low first, so a partial first page requires ceil(length/256).
engine_lengths_hi: .byte >(ENGINE_SIZE_0+$ff), >(ENGINE_SIZE_3+$ff), >(ENGINE_SIZE_1+$ff)
engine_restore_pattern: .byte $13,$0b,$19
engine_group_end:
.assert engine_group_start = ENGINE_GROUP_ENTRY, lderror, "Helper start changed"
.assert engine_group_end <= ENGINE_GROUP_LIMIT, lderror, "Helper exceeds staged E000..E3FF image"
