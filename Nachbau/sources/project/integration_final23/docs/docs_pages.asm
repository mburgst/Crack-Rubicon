// Text of the Rubicon guide, written for this edition. At most 38 columns; title and 18 lines.
// Screen codes: $ff ends a line, $fe ends the page. The title is always the first line.
.encoding "screencode_upper"
.macro Line(text) {
    .errorif text.size() > 38, "guide line too long"
    .text text
    .byte $ff
}
.macro Title(text) {
    .errorif text.size() > 32, "guide title too long"
    Line(text)
}

docs_page_table:
    .word docs_page_0, docs_page_1, docs_page_2, docs_page_3, docs_page_4, docs_page_5, docs_page_6

docs_page_0:
    Title("RUBICON - THE MISSION")
    Line("FIGHT THROUGH FIVE CONTAMINATED AREAS")
    Line("AND REACH THE NUCLEAR BASE.")
    Line("")
    Line("DISARM THE WEAPONS BEFORE MUTANTS")
    Line("CAN USE THEM.")
    Line("")
    Line("COLLECT ALL SW UNITS ON THE WAY.")
    Line("THEY ARE NEEDED TO ENTER THE PLANT")
    Line("AND STABILISE THE WEAPONS.")
    Line("")
    Line("WATCH THE MESSAGE WINDOW FOR")
    Line("DANGER WARNINGS AND ENERGY ALERTS.")
    .byte $fe

docs_page_1:
    Title("RUBICON - PLAYING")
    Line("USE A JOYSTICK IN PORT 2.")
    Line("")
    Line("LEFT / RIGHT   WALK")
    Line("UP             JUMP")
    Line("DOWN           CROUCH")
    Line("FIRE           SHOOT")
    Line("")
    Line("RELEASE FIRE BETWEEN ORDINARY SHOTS.")
    Line("")
    Line("LATER SPECIAL WEAPONS CHARGE WHILE")
    Line("YOU HOLD FIRE. RELEASE TO SHOOT.")
    Line("")
    Line("P OR RUN/STOP  PAUSE")
    Line("P OR FIRE      GO ON PLAYING")
    Line("M              MUSIC ON/OFF")
    .byte $fe

docs_page_2:
    Title("RUBICON - STATUS PANEL")
    Line("SCORE: POINTS YOU HAVE EARNED.")
    Line("")
    Line("MESSAGES: WARNINGS AND INFORMATION.")
    Line("")
    Line("SW: HOW MANY UNITS YOU COLLECTED.")
    Line("")
    Line("WEAPON: CURRENT WEAPON AND ITS")
    Line("AVAILABLE ENERGY.")
    Line("")
    Line("ENERGY BAR: YOUR REMAINING HEALTH.")
    Line("")
    Line("LIVES: YOUR REMAINING LIVES.")
    .byte $fe

docs_page_3:
    Title("RUBICON - START MENU")
    Line("T  TRAINERS ON/OFF. OFF: THE ORIGINAL")
    Line("   GAME WITHOUT TRAINER KEYS.")
    Line("1  UNLIMITED LIVES")
    Line("2  UNLIMITED ENERGY")
    Line("3  LEVEL 1 JETPACK BONUS")
    Line("4  START LEVEL 1-5")
    Line("R  RESET HIGH SCORES")
    Line("F1 START THE GAME")
    Line("")
    Line("UNLIMITED ENERGY DOES NOT HELP AGAINST")
    Line("PITS AND CAPTURE. F3 IN THE GAME DOES.")
    Line("")
    Line("THE JETPACK MUST BE COLLECTED IN THE")
    Line("GAME.")
    .byte $fe

docs_page_4:
    Title("RUBICON - TRAINER KEYS")
    .byte 31                    // the arrow of the key
    Line("   SKIP LEVEL (TOP LEFT KEY)")
    Line("F1  REFILL ENERGY")
    Line("F3  INVINCIBLE ON/OFF")
    Line("F5  UNLIMITED LIVES ON/OFF")
    Line("F7  UNLIMITED ENERGY ON/OFF")
    Line("")
    Line("F3, F5 AND F7 FLASH THE BORDER:")
    Line("GREEN = NOW ON, RED = NOW OFF.")
    Line("")
    Line("F3 STAYS ON IN THE NEXT LEVEL. A NEW")
    Line("GAME STARTS WITH F3 OFF.")
    Line("")
    Line("THE KEYS NEED T ON IN THE START MENU.")
    Line("THEY DO NOT WORK DURING A PAUSE.")
    .byte $fe

docs_page_5:
    Title("RUBICON - HIGH SCORES")
    Line("THE BEST 30 SCORES ARE SAVED ON DISK")
    Line("(DISK B OF THE TWO-DISK VERSION).")
    Line("")
    Line("ONLY GAMES WITHOUT TRAINERS COUNT. A")
    Line("MENU TRAINER, ANOTHER START LEVEL OR A")
    Line("TRAINER KEY USED IN THE GAME MEANS NO")
    Line("ENTRY FOR THAT GAME.")
    Line("")
    Line("YELLOW BORDER AFTER THE NAME: THE LIST")
    Line("WAS NOT SAVED. CHECK THE WRITE")
    Line("PROTECTION OF THE DISK.")
    Line("")
    Line("MENU KEY R PUTS THE ORIGINAL LIST BACK")
    Line("WHEN THE GAME STARTS.")
    .byte $fe

docs_page_6:
    Title("RUBICON - DISKS AND LOADING")
    Line("START THE GAME FROM DISK A:")
    Line(@"LOAD\"RUBICON\",8,1  THEN RUN")
    Line("")
    Line("THIS GUIDE WITHOUT THE GAME:")
    Line(@"LOAD\"DOCS\",8,1  THEN RUN")
    Line("")
    Line("INSERT DISK B WHEN THE GAME ASKS.")
    Line("LOADING GOES ON BY ITSELF, NO KEY IS")
    Line("NEEDED. THE 1581 DISK HAS BOTH SIDES.")
    Line("")
    Line("RUNS ON PAL AND NTSC. NTSC MACHINES")
    Line("PLAY ABOUT 20 PERCENT FASTER, WITH THE")
    Line("MUSIC AT ITS ORIGINAL SPEED.")
    .byte $fe
