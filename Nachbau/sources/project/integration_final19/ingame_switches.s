; Rubicon build 19: keys F5/F7 switch unlimited lives/energy during play, and the
; start level chosen in the menu. Linked after invulnerability.o in HOTKEYS.
; Reached by JMP from the key scan like the F1/F3 code: no JSR, no stack use.
.setcpu "6502"
.include "inputs/trainer_config.inc"
.import pressed_edges, switches_done
.export switches_start, switches_end, flash_tick, toggle_switches, start_level_hook
.import scan_keys

UNLIMITED_LIVES = $0504         ; the game's own flag, tested at $0934; $9f = on
ENERGY_CODE     = $0736         ; same nine bytes as the menu option patches
LEVEL_INDEX     = $cfe9
LEVEL_DIGIT     = $1ad2         ; sprite digit of the "level" screen

.segment "HOTKEYS"
switches_start:
flash_count:    .byte 0
border_colour:  .byte 0
level_pending:  .byte 1         ; set by every fresh load of 05-1 (= new game)

; Entry of the per-frame scan: end a running border flash first.
flash_tick:
        lda flash_count
        beq :+
        dec flash_count
        bne :+
        lda border_colour
        sta $d020
:       jmp scan_keys

toggle_switches:
        ; A = pressed_edges & $48: bit 6 = F5, bit 3 = F7
        ldx flash_count
        bne :+
        ldx $d020
        stx border_colour
:       asl
        bpl energy
        lda UNLIMITED_LIVES
        beq :+
        lda #$9f
:       eor #$9f
        sta UNLIMITED_LIVES
        jmp flash
energy:
        lda TRAINER_FLAGS       ; the loader adapter repeats the choice in the next game
        eor #TRAINER_ENERGY
        sta TRAINER_FLAGS
        ldx #8                  ; the original bytes
        and #TRAINER_ENERGY
        beq :+
        ldx #17                 ; the trainer bytes
:       tay
        lda #8
        sta copy_count
copy:
        lda energy_bytes,x
        stx copy_index
        ldx copy_count
        sta ENERGY_CODE,x
        ldx copy_index
        dex
        dec copy_count
        bpl copy
        tya
flash:
        beq :+                  ; Z = switched off: red
        lda #5-2                ; on: green
:       clc
        adc #2
        sta $d020
        lda #10
        sta flash_count
        jmp switches_done
copy_count:     .byte 0
copy_index:     .byte 0
energy_bytes:
        .byte $a4,$35,$f0,$55,$a4,$33,$88,$d0,$07
        .byte $a9,$00,$85,$35,$85,$36,$4c,$8f,$07

; Called at $18af of the level screen (06-1) instead of LDA $cfe9, right after
; 05-1 was loaded for a new game. Later level changes pass through unchanged.
start_level_hook:
        lda level_pending
        beq level_ready
        lda #0
        sta level_pending
        lda TRAINER_FLAGS
        and #TRAINER_LEVEL
        beq level_ready
        lsr
        sta LEVEL_INDEX
        clc
        adc #$54
        sta LEVEL_DIGIT
level_ready:
        lda LEVEL_INDEX
        rts
switches_end:
.assert switches_end <= $156e, lderror, "switches overlap original A2 overlay"
