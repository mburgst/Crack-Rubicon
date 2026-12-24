// Rubicon build 19: keys F5/F7 switch unlimited lives/energy during play, and the
// start level chosen in the menu. Imported last by hotkeys.asm.
// Reached by JMP from the key scan like the F1/F3 code: no JSR, no stack use.
// from the other parts: pressed_edges, switches_done

.label UNLIMITED_LIVES = $0504  // the game's own flag, tested at $0934; $9f = on
.label ENERGY_CODE = $0736      // same nine bytes as the menu option patches
.label LEVEL_INDEX = $cfe9
.label LEVEL_DIGIT = $1ad2      // sprite digit of the "level" screen

switches_start:
flash_count: .byte 0
level_pending: .byte 1          // set by every fresh load of 05-1 (= new game)

toggle_switches:
// A = pressed_edges & $68: bit 6 = F5, bit 5 = F3, bit 3 = F7
        asl
        bmi lives
        asl
        bpl energy
        lda invulnerable_flag
        eor #1
        sta invulnerable_flag
        jmp flash
lives:  lda UNLIMITED_LIVES     // 0 or $9f
        eor #$9f
        sta UNLIMITED_LIVES
        jmp flash
energy:
        ldx #8                  // original code <-> trainer code
!:      lda ENERGY_CODE,x
        eor energy_change,x
        sta ENERGY_CODE,x
        dex
        bpl !-
        lda TRAINER_FLAGS       // the loader adapter repeats the choice in the next game
        eor #TRAINER_ENERGY
        sta TRAINER_FLAGS
        and #TRAINER_ENERGY
flash:
        beq !+                  // Z = switched off: red
        lda #5-2                // on: green
!:  clc
        adc #2
        sta $d020
        lda #10
        sta flash_count
        jmp switches_done
energy_change:                  // $a4,$35,$f0,$55,$a4,$33,$88,$d0,$07 is the original
        .byte $a4^$a9, $35^$00, $f0^$85, $55^$35, $a4^$85, $33^$36, $88^$4c, $d0^$8f, $07^$07

// Called at $18af of the level screen (06-1) instead of LDA $cfe9, right after
// 05-1 was loaded for a new game. Later level changes pass through unchanged.
start_level_hook:
        lsr level_pending
        bcc level_ready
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
.errorif switches_end > $156e, "switches overlap original A2 overlay"
