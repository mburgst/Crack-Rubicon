; s1_02_segment_03_0506_1000.bin SHA256 0b9c9d8c42fd7a87a3b3e8388958556cd12eddfa80ce221729433bccd52f2063
; $0506..$051B
0506  78        SEI
0507  a2 30     LDX #$30
0509  a0 33     LDY #$33
050B  20 20 01  JSR $0120
050E  20 11 49  JSR $4911
0511  a2 30     LDX #$30
0513  a0 34     LDY #$34
0515  20 20 01  JSR $0120
0518  4c 00 10  JMP $1000
; $063B..$0646
063B  a2 30     LDX #$30
063D  a4 d1     LDY $d1
063F  20 20 01  JSR $0120
0642  e6 d0     INC $d0
0644  d0 fe     BNE $0644

; s2_06_segment_01_1800_1b3e.bin SHA256 6fe20292ce826e55ccb2fb1bc28f0b30a06aceb2d26da0d97094ff18d76d6a8e
; $1800..$182C
1800  78        SEI
1801  a2 1f     LDX #$1f
1803  9a        TXS
1804  a9 35     LDA #$35
1806  85 01     STA $01
1808  20 07 e0  JSR $e007
180B  a9 0b     LDA #$0b
180D  8d 11 d0  STA $d011
1810  20 d6 1a  JSR $1ad6
1813  ae ff ae  LDX $aeff
1816  e0 03     CPX #$03
1818  f0 08     BEQ $1822
181A  a9 49     LDA #$49
181C  9d b9 cc  STA $ccb9,X
181F  ee ff ae  INC $aeff
1822  a9 8c     LDA #$8c
1824  8d fe ff  STA $fffe
1827  a9 19     LDA #$19
1829  8d ff ff  STA $ffff
; $1899..$18D9
1899  ad e9 cf  LDA $cfe9
189C  18        CLC
189D  69 54     ADC #$54
189F  8d d2 1a  STA $1ad2
18A2  58        CLI
18A3  ad e9 cf  LDA $cfe9
18A6  d0 0a     BNE $18b2
18A8  a2 30     LDX #$30
18AA  a0 35     LDY #$35
18AC  20 20 01  JSR $0120
18AF  ad e9 cf  LDA $cfe9
18B2  18        CLC
18B3  69 41     ADC #$41
18B5  aa        TAX
18B6  a0 31     LDY #$31
18B8  20 20 01  JSR $0120
18BB  a9 0b     LDA #$0b
18BD  78        SEI
18BE  8d 11 d0  STA $d011
18C1  20 03 e0  JSR $e003
18C4  20 d6 1a  JSR $1ad6
18C7  a9 05     LDA #$05
18C9  48        PHA
18CA  a9 1a     LDA #$1a
18CC  48        PHA
18CD  ad e9 cf  LDA $cfe9
18D0  18        CLC
18D1  69 41     ADC #$41
18D3  aa        TAX
18D4  a0 32     LDY #$32
18D6  4c 20 01  JMP $0120
; $1A44..$1A73
1A44  85 02     STA $02
1A46  86 03     STX $03
1A48  84 04     STY $04
1A4A  a9 60     LDA #$60
1A4C  8d e2 fb  STA $fbe2
1A4F  20 c8 fb  JSR $fbc8
1A52  a9 dd     LDA #$dd
1A54  8d e2 fb  STA $fbe2
1A57  20 00 e0  JSR $e000
1A5A  a9 6c     LDA #$6c
1A5C  a2 d9     LDX #$d9
1A5E  a0 18     LDY #$18
1A60  8d 12 d0  STA $d012
1A63  8e fe ff  STX $fffe
1A66  8c ff ff  STY $ffff
1A69  a5 02     LDA $02
1A6B  a6 03     LDX $03
1A6D  a4 04     LDY $04
1A6F  ee 19 d0  INC $d019
1A72  40        RTI
; $1AD6..$1B3E
1AD6  78        SEI
1AD7  c6 01     DEC $01
1AD9  a9 80     LDA #$80
1ADB  85 fa     STA $fa
1ADD  a9 d6     LDA #$d6
1ADF  85 fb     STA $fb
1AE1  a9 c0     LDA #$c0
1AE3  85 fc     STA $fc
1AE5  a9 1d     LDA #$1d
1AE7  a2 00     LDX #$00
1AE9  a0 d0     LDY #$d0
1AEB  20 13 1b  JSR $1b13
1AEE  e6 01     INC $01
1AF0  a9 c0     LDA #$c0
1AF2  85 fa     STA $fa
1AF4  a9 cf     LDA #$cf
1AF6  85 fb     STA $fb
1AF8  a2 80     LDX #$80
1AFA  86 fc     STX $fc
1AFC  a9 1b     LDA #$1b
1AFE  a0 cd     LDY #$cd
1B00  20 13 1b  JSR $1b13
1B03  a9 00     LDA #$00
1B05  85 fa     STA $fa
1B07  a9 cc     LDA #$cc
1B09  85 fb     STA $fb
1B0B  a2 40     LDX #$40
1B0D  86 fc     STX $fc
1B0F  a9 24     LDA #$24
1B11  a0 c0     LDY #$c0
1B13  85 fd     STA $fd
1B15  86 fe     STX $fe
1B17  84 ff     STY $ff
1B19  a0 00     LDY #$00
1B1B  b1 fc     LDA ($fc),Y
1B1D  aa        TAX
1B1E  b1 fe     LDA ($fe),Y
1B20  91 fc     STA ($fc),Y
1B22  8a        TXA
1B23  91 fe     STA ($fe),Y
1B25  e6 fc     INC $fc
1B27  d0 02     BNE $1b2b
1B29  e6 fd     INC $fd
1B2B  e6 fe     INC $fe
1B2D  d0 02     BNE $1b31
1B2F  e6 ff     INC $ff
1B31  a5 fe     LDA $fe
1B33  c5 fa     CMP $fa
1B35  d0 e4     BNE $1b1b
1B37  a5 ff     LDA $ff
1B39  c5 fb     CMP $fb
1B3B  d0 de     BNE $1b1b
1B3D  60        RTS

; s1_02_segment_01_fb00_fffe.bin SHA256 383a804f81f7b37e006d3c421aaa06aab4b9449457e1342f05a7e65efe937619
; $FBC8..$FC27
FBC8  a9 d8     LDA #$d8
FBCA  a2 5b     LDX #$5b
FBCC  a0 f1     LDY #$f1
FBCE  cc 12 d0  CPY $d012
FBD1  b0 fb     BCS $fbce
FBD3  8e 11 d0  STX $d011
FBD6  8d 16 d0  STA $d016
FBD9  a9 36     LDA #$36
FBDB  8d 18 d0  STA $d018
FBDE  a9 00     LDA #$00
FBE0  8d 00 dd  STA $dd00
FBE3  ca        DEX
FBE4  8e 22 d0  STX $d022
FBE7  c8        INY
FBE8  8c 23 d0  STY $d023
FBEB  a2 1b     LDX #$1b
FBED  cc 12 d0  CPY $d012
FBF0  b0 fb     BCS $fbed
FBF2  8e 11 d0  STX $d011
FBF5  a2 10     LDX #$10
FBF7  9d 00 d0  STA $d000,X
FBFA  ca        DEX
FBFB  d0 fa     BNE $fbf7
FBFD  8e 1c d0  STX $d01c
FC00  8e fe cf  STX $cffe
FC03  a6 85     LDX $85
FC05  a5 84     LDA $84
FC07  49 01     EOR #$01
FC09  85 84     STA $84
FC0B  d0 09     BNE $fc16
FC0D  e8        INX
FC0E  e0 0c     CPX #$0c
FC10  d0 02     BNE $fc14
FC12  a2 00     LDX #$00
FC14  86 85     STX $85
FC16  bd db ff  LDA $ffdb,X
FC19  8d 2d d0  STA $d02d
FC1C  a9 c7     LDA #$c7
FC1E  8d 0c d0  STA $d00c
FC21  a9 3e     LDA #$3e
FC23  8d 0d d0  STA $d00d
FC26  60        RTS

; s2_06_segment_00_e000_ec73.bin SHA256 0c90d31456be81e85a201a1591896521ded45b340dd0303e38631036aeae105a
; $E000..$E052
E000  4c b9 e1  JMP $e1b9
E003  4c aa e1  JMP $e1aa
E006  00        BRK
E007  a0 00     LDY #$00
E009  8c ba e1  STY $e1ba
E00C  8c 58 e0  STY $e058
E00F  8c 59 e0  STY $e059
E012  8c 5a e0  STY $e05a
E015  a9 01     LDA #$01
E017  8d 57 e0  STA $e057
E01A  a9 00     LDA #$00
E01C  8d 5b e0  STA $e05b
E01F  a9 02     LDA #$02
E021  8d db e1  STA $e1db
E024  a9 fe     LDA #$fe
E026  8d 62 e2  STA $e262
E029  a9 f1     LDA #$f1
E02B  8d 8f e7  STA $e78f
E02E  a9 0f     LDA #$0f
E030  8d 88 e7  STA $e788
E033  98        TYA
E034  a2 1f     LDX #$1f
E036  95 9f     STA $9f,X
E038  ca        DEX
E039  d0 fb     BNE $e036
E03B  a2 6a     LDX #$6a
E03D  9d 5b e0  STA $e05b,X
E040  ca        DEX
E041  d0 fa     BNE $e03d
E043  8d 06 e0  STA $e006
E046  a2 14     LDX #$14
E048  9d 00 d4  STA $d400,X
E04B  ca        DEX
E04C  10 fa     BPL $e048
E04E  8e ba e1  STX $e1ba
E051  60        RTS
; $E1AA..$E229
E1AA  a9 00     LDA #$00
E1AC  8d 04 d4  STA $d404
E1AF  8d 0b d4  STA $d40b
E1B2  8d 12 d4  STA $d412
E1B5  8d ba e1  STA $e1ba
E1B8  60        RTS
E1B9  a9 00     LDA #$00
E1BB  30 01     BMI $e1be
E1BD  60        RTS
E1BE  ad 06 e0  LDA $e006
E1C1  f0 10     BEQ $e1d3
E1C3  ce a2 e0  DEC $e0a2
E1C6  10 0b     BPL $e1d3
E1C8  8d a2 e0  STA $e0a2
E1CB  ad 88 e7  LDA $e788
E1CE  f0 da     BEQ $e1aa
E1D0  ce 88 e7  DEC $e788
E1D3  a2 02     LDX #$02
E1D5  ce 9e e0  DEC $e09e
E1D8  10 07     BPL $e1e1
E1DA  a9 06     LDA #$06
E1DC  8d 9e e0  STA $e09e
E1DF  d0 0b     BNE $e1ec
E1E1  ce 5b e0  DEC $e05b
E1E4  10 06     BPL $e1ec
E1E6  ad 57 e0  LDA $e057
E1E9  8d 5b e0  STA $e05b
E1EC  86 a2     STX $a2
E1EE  ad 57 e0  LDA $e057
E1F1  cd 5b e0  CMP $e05b
E1F4  f0 03     BEQ $e1f9
E1F6  4c f8 e3  JMP $e3f8
E1F9  de bd e0  DEC $e0bd,X
E1FC  30 03     BMI $e201
E1FE  4c c8 e3  JMP $e3c8
E201  8a        TXA
E202  0a        ASL A
E203  7d 58 e0  ADC $e058,X
E206  aa        TAX
E207  bd 94 e7  LDA $e794,X
E20A  18        CLC
E20B  6d 52 e0  ADC $e052
E20E  8d 20 e2  STA $e220
E211  bd 95 e7  LDA $e795,X
E214  6d 53 e0  ADC $e053
E217  8d 21 e2  STA $e221
E21A  a6 a2     LDX $a2
E21C  bc a8 e0  LDY $e0a8,X
E21F  b9 ff ff  LDA $ffff,Y
E222  c9 fe     CMP #$fe
E224  d0 03     BNE $e229
E226  4c aa e1  JMP $e1aa

