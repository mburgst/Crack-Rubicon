.label TRAINER_FLAGS = $03b9
.const TRAINER_LIVES = $01
.const TRAINER_LEVEL = $0e    // start level 0..4 in bits 1..3
.const TRAINER_JETPACK = $40
.const TRAINER_ENERGY = $80
.const TRAINER_USED = $10     // a trainer was used in this game; at the start: reset the high scores
.const TITLE_PENDING = $20    // first title after the start: load or reset the high scores
