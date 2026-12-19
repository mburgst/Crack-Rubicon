; Build16 grouping wrapper; Build15 remains unchanged.
; Called instead of the existing JSR$0120 at transition$18B8, after05-1 exists.
; Reuse that existing return frame, then continue at original$18BB.
; Mini groups are ordinary Dali PRGs, loaded into transient$1600..$178E.
; No JSR, PHP, PHA, SEI, CLI, zero-page scratch, or additional stack depth.
;
; Assemble MAP_GAPS=0 for only the small A1/C1 groups; MAP_GAPS=1 also supports
; direct map groups for A/B/C (preserve$AEFF) and E (preserve$AEE4..$AEFF).
; D's3328-byte gap is deliberately NOT supported as a grouped map.

.setcpu "6502"
.ifndef MAP_GAPS
MAP_GAPS = 1
.endif
.segment "CODE"
.org $1439
.export group_wrapper, groups_loaded, group_resume, group_wrapper_end
.export restore_selector, scatter_a_last, scatter_c_last

group_wrapper:
        stx restore_selector+1
.if MAP_GAPS
        ldx #27
save_gap:
        lda $aee4,x
        sta saved_gap,x
        dex
        bpl save_gap
.endif
        tsx
        lda #<(groups_loaded-1)
        sta $0101,x
        lda #>(groups_loaded-1)
        sta $0102,x
restore_selector:
        ldx #0
        jmp $0120

groups_loaded:
        lda restore_selector+1
        cmp #'A'
        beq scatter_small
        cmp #'C'
        bne restore_map_gap
scatter_small:
        ldx #37
copy_first:
        lda $1600,x
        sta $1b80,x
        dex
        bpl copy_first
        ldx #103
copy_second:
        lda $1626,x
        sta $cd18,x
        dex
        bpl copy_second
        ldy #0
        lda restore_selector+1
        cmp #'C'
        beq scatter_c_last
scatter_a_last:
        lda $168e,y
        sta $1cbb,y
        iny
        cpy #188
        bne scatter_a_last
        jmp restore_map_gap
scatter_c_last:
        lda $168e,y
        sta $1cbd,y
        iny
        bne scatter_c_last
        lda $178e
        sta $1dbd

restore_map_gap:
.if MAP_GAPS
        lda restore_selector+1
        cmp #'E'
        bne restore_one
        ldx #26
restore_e_gap:
        lda saved_gap,x
        sta $aee4,x
        dex
        bpl restore_e_gap
restore_one:
        lda saved_gap+27
        sta $aeff
.endif
group_resume:
        ldx #$ff
        ldy #$ff
        lda #$80
        sec
        jmp $18bb
.if MAP_GAPS
saved_gap: .res 28,0
.endif
group_wrapper_end:
.assert group_wrapper_end <= $156e, lderror, "Must stay within proven free persistent gap"
