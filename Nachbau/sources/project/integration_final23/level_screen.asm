// Build 23: appended to the level screen program 06-1 at $1b3e; 06-2 is loaded from $1b80 on.
* = $1b3e
#import "inputs/trainer_config.asm"
#import "music_speed.asm"
#import "build/hotkeys_layout.asm"
.label LEVEL_INDEX = $cfe9
.label LEVEL_DIGIT = $1ad2      // sprite digit of the "level" screen

level_music:
        MusicSpeed($e000, level_count)
level_count: .byte 6

// Called at $18af instead of LDA $cfe9, right after 05-1 was loaded for a new game.
start_level_hook:
        lsr LEVEL_PENDING
        bcc level_ready
        lda TRAINER_FLAGS
        and #TRAINER_LEVEL
        beq level_ready
        lsr
        cmp #TRAINERS_OFF>>1
        beq keys_off
        sta LEVEL_INDEX
        adc #$54                // C = 0
        sta LEVEL_DIGIT
level_ready:
        lda LEVEL_INDEX
        rts
keys_off:
        lda #KEYS_NO_TRAINER    // only P and M work
        sta KEY_MASK
        bne level_ready
level_screen_end:
.errorif level_screen_end > $1b80, "level screen extension too long"
