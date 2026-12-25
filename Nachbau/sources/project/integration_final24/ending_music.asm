// Build 23: appended to the ending program 08-1 at $be68.
* = $be68
#import "inputs/trainer_config.asm"
#import "music_speed.asm"
ending_music:
        MusicSpeed($e000, ending_count)
ending_count: .byte 6
