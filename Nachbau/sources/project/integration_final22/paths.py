"""Tools used by the build and the tests. Every path can be set as an environment variable."""
from pathlib import Path
import os


def tool(name, default):
    return Path(os.environ.get(name, default))


KIT = tool('TRAINER_MENU_KIT', r'C:\C64\Source\TrainerMenuKit')              # github.com/mburgst/TrainerMenuKit
DALI = tool('DALI', r'C:\C64\Tools\dali035-win_x64\dali035.exe')              # Dali 0.3.5, packs the start program
DALI_KRILL = tool('DALI_KRILL', r'C:\C64\Source\Crack_Katakis\build\krill-dali-tool\dali-krill-r194.exe')
#            Dali as it comes with Krill's loader r194 (Nachbau/third_party); reproduces the build 17 files exactly
C1541 = tool('C1541', r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\c1541.exe')
VICE = tool('VICE', r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe')        # tests only
