# Shadow of the Colossus (CUSA08809 1.01), native 1440p with variable FPS

Status 2026-12-25: installed on the PS5 (own package, `sotc-build/`), game runs. Mod in test.

- **Freezes at "Sony Interactive Entertainment presents" with the extra 3 GB memory (8448 MiB).** Keep it off for this game. With 5376 MiB it runs. Two starts with, two without.
- First start with the mod: about 111 FPS measured for 4 seconds (9.0 ms per picture), but the output fell to 60 Hz (VRR 48 to 60). The two calls that change the output mode (`0x959a4`, `0x95a6e`) are now blocked. HDR must stay off in the game.
- With the FPS limit off, the game uses flip mode 2 (does not wait for the screen: tearing, no upper limit). `0x95f2b` = 01 selects flip mode 1 (waits for the screen), so the 120 Hz output is the limit.

- Native 1440p is in the game already: PS4 Pro mode, menu option "4K / 30 FPS".
- `CUSA08809.xml` is NeoEnabler's file plus our entry `Variable FPS up to 120`. Do not combine it with `60 FPS`.
- The entry removes the 30 FPS limit (`0x25af1f`) and makes the game clock and physics use the measured frame time (`0x25cd7a`).
- `research/clock.c` runs the game's own clock code: stock physics would run at 200 % at 120 FPS, with the entry at 100 %. It needs `text.bin` and `ro.bin`, cut from the program (see `img.py`).
- Limits per frame: game 0.1 s (stock value), physics 1/30 s.

## Plan

1. Pack and install the game without mods (`tools/ps4-pkg-builder`). Start it once.
2. Turn on only our entry. Check picture, 120 Hz, FPS.
3. If the output drops to 60 Hz: skip the calls at `0x959a4` and `0x95a6e` (Last Guardian lesson). HDR must then stay off.
4. Compare speed: 60 seconds of riding, grip, falling, cloth, one cutscene, one colossus.
5. Then decide on 1620p or more.

Expected: about 65 to 85 FPS at 1440p, not measured.
