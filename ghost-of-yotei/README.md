# Ghost of Yotei: VRR section selectable, Uncapped (PS5)

**Works on the console (2026-12-29, firmware 14.00, PS5 Pro):** PPSA26344 version 02.002.000, installed package. With Uncapped: 87 pictures per second, uneven by 0.6 ms, longest gap 16 ms (one 30 s measurement in one place). Graphics mode and long play not recorded.

## Two separate causes

1. **Patch Manager.** The official PR #57 build adds VRR type A to the game's own type B. The PS5 then turns VRR off (`unknown vrr parameter(0x4c0044)`). Our local build adds type A only if the game has no type B (`0x80000`). That build is not in this repository.
2. **This copy of the game.** Four display calls are replaced by empty bytes: one that enables the display status function and three that read it. The game then never learns the VRR range of the screen and greys out its VRR section. `PPSA26344.xml` puts the calls back.

Both fixes are needed.

## Use

Copy `PPSA26344.xml` to `/data/user/patches/xml_prospero`, switch on "VRR and Uncapped options selectable" (switch `40577dcf`), start the game, choose Uncapped in the graphics settings. The log must say `4 Patch Lines Applied`.

`build.py <memory image>` makes and checks the file. The image was read from the running game's memory, not over FTP: Saros crashed the PS5 with FTP, and this game is similarly new.
