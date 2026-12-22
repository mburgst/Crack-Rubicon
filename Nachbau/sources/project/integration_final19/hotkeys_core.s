; Rubicon: locally derived gameplay hotkeys. ca65 source, raw append to 05-1.
; Link segment HOTKEYS at $12fb. It must end before first A2 byte $156e.
; Patch only operand $0ad4/$0ad5 of original JSR $0545 to hotkeys_scan.
;
; No added JSR, PHA, PHP, or game zero-page scratch. The original JSR's
; return frame is retained and consumed by the tail-called $0545 RTS.
; CIA1 DDRs are never written. The added scan establishes/restores the
; original next row $7f; $0545 retains its original final latch behavior.
;
; ABI for additional invulnerability code:
;   invulnerable_flag: 0=off, 1=on; read-only outside this toggle/init code.
;   Persist all five state bytes through normal level loads. Loading 05-1
;   for a new game initializes them to zero. Do not clear previous_keys on
;   each level: holding LEFT ARROW must not produce repeated level skips.
;
; Matrix: top-left LEFT ARROW row7/bit1 (NOT cursor-left row0/bit2).
; F1 row0/bit4; F3 row0/bit5; F5 row0/bit6; F7 row0/bit3. Keys are active low on CIA1 PB.

.setcpu "6502"
.export hotkeys_start, hotkeys_end, hotkeys_scan, invulnerable_flag
.export previous_keys, current_keys, pressed_edges, skip_pending

.import flash_tick, toggle_switches
.export scan_keys, switches_done

.segment "HOTKEYS"
hotkeys_start:
invulnerable_flag: .byte 0
previous_keys:     .byte 0
current_keys:      .byte 0
pressed_edges:     .byte 0
skip_pending:      .byte 0

hotkeys_scan:
        jmp flash_tick          ; build 19: border flash, continues at scan_keys
scan_keys:
        lda #$7f
        sta $dc00
        lda $dc01
        eor #$ff
        and #$02                ; LEFT ARROW
        sta current_keys
        lda #$fe
        sta $dc00
        lda $dc01
        eor #$ff
        and #$78                ; F1, F3, and build 19: F5 (bit 6), F7 (bit 3)
        ora current_keys
        tax
        sta current_keys
        eor previous_keys
        and current_keys
        sta pressed_edges
        stx previous_keys
        lda #$7f
        sta $dc00

        ; Normal overlay, or the original $0658 short-script wait.
        ; Exclude start, death, exit, and score/loader callbacks.
        lda $fc38
        cmp #$12
        bcs active_callback
        cmp #$06
        bne inactive_callback
        lda $fc37
        cmp #$58
        bne inactive_callback
active_callback:
        lda $49
        ora $37
        beq alive
inactive_callback:
        lda #0
        sta skip_pending
        jmp finish_scan

alive:
        lda pressed_edges
        and #$48
        beq switches_done
        jmp toggle_switches
switches_done:
        lda pressed_edges
        and #$20
        beq no_f3
        lda invulnerable_flag
        eor #1
        sta invulnerable_flag
no_f3:
        lda pressed_edges
        and #$10
        beq no_f1
        ; $33 is energy only while alive. Restore its visible bar and
        ; normal sprite palette/frame base, plus fractional damage state.
        lda #$1c
        sta $33
        lda #5
        sta $34
        lda #0
        sta $35
        sta $36
        sta $3f
        ldx #4
        lda #$ab
refill_middle:
        sta $cc44,x
        dex
        bpl refill_middle
        lda #$a6
        sta $cc43
        lda #$b0
        sta $cc49
no_f1:
        lda pressed_edges
        and #$02
        beq no_new_skip
        lda #1
        sta skip_pending
no_new_skip:
        lda skip_pending
        beq finish_scan
        ; Do not abandon a foreground bank/sprite swap. A2..D2 completion
        ; clears $48. E2 uses positive values for swaps and negative values
        ; for its ordinary renderer; that mode must be retired explicitly
        ; so the main loop can reach its $98 transition-load check.
        lda $48
        beq perform_skip
        bpl finish_scan
        ; E2 uses negative $48 as its normal foreground renderer mode.
        ; Positive values still mean a pending graphics swap; wait for it.
        lda $cfe9
        cmp #4
        bne finish_scan
        lda #0
        sta $48
        sta $04
perform_skip:
        lda #0
        sta skip_pending
        ; Switch the next original IRQ callback, without changing stack
        ; or the current raster chain. $0e43 performs the real transition,
        ; including the fifth-level distinction and original ending path.
        lda #<$0e43
        sta $fc37
        lda #>$0e43
        sta $fc38
finish_scan:
        ldx #$1b
        ldy #$7f
        lda #$80
        jmp $0545
hotkeys_end:
.assert hotkeys_start = $12fb, lderror, "hotkey append must start at $12fb"
.assert hotkeys_end <= $156e, lderror, "hotkeys overlap original A2 overlay"
