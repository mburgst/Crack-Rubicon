// Rubicon: locally derived gameplay hotkeys. KickAssembler source, raw append to 05-1.
// Assembled by hotkeys.asm at $12fb. It must end before first A2 byte $156e.
// Patch only operand $0ad4/$0ad5 of original JSR $0545 to hotkeys_scan.
//
// No added JSR, PHA, PHP, or game zero-page scratch. The original JSR's
// return frame is retained and consumed by the tail-called $0545 RTS.
// CIA1 DDRs are never written. The added scan establishes/restores the
// original next row $7f; $0545 retains its original final latch behavior.
//
// ABI for additional invulnerability code:
//   invulnerable_flag: 0=off, 1=on; read-only outside this toggle/init code.
//   Persist all five state bytes through normal level loads. Loading 05-1
//   for a new game initializes them to zero. Do not clear previous_keys on
//   each level: holding LEFT ARROW must not produce repeated level skips.
//
// Matrix: top-left LEFT ARROW row7/bit1 (NOT cursor-left row0/bit2).
// P row5/bit1: pause. M row4/bit4: music.
// F1 row0/bit4; F3 row0/bit5; F5 row0/bit6; F7 row0/bit3. Keys are active low on CIA1 PB.


// from the other parts: flash_count, toggle_switches

.label MUSIC_CALL = $07ee        // JSR game_music in the $f1 interrupt, original JSR $af03

hotkeys_start:
invulnerable_flag: .byte 0
previous_keys: .byte 0
current_keys: .byte 0
pressed_edges: .byte 0
skip_pending: .byte 0

hotkeys_scan:
        lda flash_count         // end a running border flash
        beq !+
        dec flash_count
        bne !+
        lda #0                  // the border is always black in play
        sta $d020
!:
        lda #$7f
        sta $dc00
        lda $dc01
        eor #$ff
        and #$02                // LEFT ARROW
        sta current_keys
        lda #$fe
        sta $dc00
        lda $dc01
        eor #$ff
        and #$78                // F1, F3, and build 19: F5 (bit 6), F7 (bit 3)
        ora current_keys
        sta current_keys
        lda #$df                // build 23: P (row5/bit1) becomes bit 2
        sta $dc00
        lda $dc01
        and #$02
        eor #$02
        asl
        ora current_keys
        sta current_keys
        lda #$ef                // M (row4/bit4) becomes bit 7
        sta $dc00
        lda $dc01
        and #$10
        bne no_m
        lda current_keys
        ora #$80
// A stick in port 2 selects key rows too: FIRE + M also looks like F1, UP + F1 also like M.
        bit f1_bit
        beq m_done
        ldx #$ff
        stx $dc00
        ldx $dc00
        tay
        txa
        and #$10                // FIRE
        bne !+
        tya
        and #$ef
        tay
!:      txa
        lsr                     // UP
        tya
        bcs m_done
        and #$7f
m_done: sta current_keys
no_m:   lda current_keys
        tax
        eor previous_keys
        and current_keys
        .byte $29               // AND #: all keys, or only P and M with the trainers off
key_mask: .byte $ff
        sta pressed_edges
        stx previous_keys
        lda #$7f
        sta $dc00

// Normal overlay, or the original $0658 short-script wait.
// Exclude start, death, exit, and score/loader callbacks.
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
        bpl no_music
        lda MUSIC_CALL          // music on/off: JSR (play) <-> BIT. Sound effects use voice 1.
        eor #$20^$2c
        sta MUSIC_CALL
        and #$0c
        beq no_music
        lda #0
        sta $d40b
        sta $d412
no_music:
        lda pressed_edges
        and #$7a                // not P and M
        beq !+
        lda TRAINER_FLAGS       // build 23: this game gets no high score entry
        ora #TRAINER_USED
        sta TRAINER_FLAGS
        lda pressed_edges
!:      and #$68
        beq switches_done
        jmp toggle_switches
switches_done:
        lda pressed_edges
        and #$10
        beq no_f1
// $33 is energy only while alive. Restore its visible bar and
// normal sprite palette/frame base, plus fractional damage state.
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
// Do not abandon a foreground bank/sprite swap. A2..D2 completion
// clears $48. E2 uses positive values for swaps and negative values
// for its ordinary renderer; that mode must be retired explicitly
// so the main loop can reach its $98 transition-load check.
        lda $48
        beq perform_skip
        bpl finish_scan
// E2 uses negative $48 as its normal foreground renderer mode.
// Positive values still mean a pending graphics swap; wait for it.
        lda $cfe9
        cmp #4
        bne finish_scan
        lda #0
        sta $48
        sta $04
perform_skip:                   // A = 0
        sta skip_pending
// Switch the next original IRQ callback, without changing stack
// or the current raster chain. $0e43 performs the real transition,
// including the fifth-level distinction and original ending path.
        lda #<$0e43
        sta $fc37
        lda #>$0e43
        sta $fc38
finish_scan:
        ldx #$1b
        lda pressed_edges
        and #$04
        bne pause               // P works like RUN/STOP
        ldy #$7f
        lda #$80
        jmp $0545
pause:  ldy #$ff
        lda #0
        jmp $054f

// Called at $0afd in the pause loop instead of LDA $dc00 / AND #$10. Z = go on playing:
// FIRE, or P pressed again. The P that started the pause must be released first.
resume_check:
        lda $dc00
        .byte $29               // AND #$10
f1_bit: .byte $10
        beq resume_done
        lda #$df
        sta $dc00
        lda $dc01
        and #$02
        beq p_down
        ldx #0                  // released
        stx previous_keys
        tax                     // not Z
        rts
p_down: lda previous_keys
        and #$04
        bne resume_done
        ldx #$04
        stx previous_keys
        tax                     // Z
resume_done:
        rts
hotkeys_end:
.errorif hotkeys_start != $12fb, "hotkey append must start at $12fb"
.errorif hotkeys_end > $156e, "hotkeys overlap original A2 overlay"
