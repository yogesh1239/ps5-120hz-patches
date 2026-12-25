# inFAMOUS Second Son, EU CUSA00004 01.07

The supplied merged backup reports APP_VER 01.00 and VERSION 01.07. Its change log starts at 01.07. All eleven gasb07 resolution sites match the 01.07 layout and all four junminlee2004 graphics patterns each match once. The original package passed its PFS image check but reported mismatches for Content Digest, Major Param Digest and NPBIND_DAT. The separate local rebuild sets APP_VER to 01.07 so Patch Manager can match the executable. It passed 57 package checks, including NPBIND_DAT. This does not establish trophy functionality.

The game executable remains unchanged on disk. Run `python patches/infamous-second-son/build.py` from the workspace root with the extracted eboot in `iss-build/game/uroot` to regenerate the XML. The builder verifies its SHA-256 first.

| Switch | Initial state | Effect |
|---|---|---|
| 9007b85c | on | gasb07 checkerboard 3840×2160 in the higher resolution mode |
| fc981227 | on | NeoEnabler requests 120 Hz video output for this game |
| 5c0c8435 | off | Skip motion blur and a second post-processing pass |
| a5f87532 | off | Skip depth of field |
| 8d037a82 | off | Skip depth blur |

Use Higher Resolution and Unlimited in the game's settings. For a baseline, fully close the game and turn off the 120 Hz entry. For a high-refresh test at stock resolution, turn off the 4K entry and enable the 120 Hz entry. With both off the game uses stock video settings. Verify frame times during gameplay. A 120 Hz signal alone cannot confirm 120 FPS.

## Timing and verification

The 120 Hz switch relies on NeoRequires. Its single XML write repeats an existing instruction at 0x5f0d38 so the list is nonempty. No simulation constants change. The EU 1.07 flip-rate setter at 0x5f2eb0 selects rate zero when the limiter flag is clear and the temporary override count is zero. It selects rate one otherwise. This allows the game's existing restrictions to remain in effect. No sustained frame rate is claimed.

Local sources are the [NeoEnabler profile](../../tools/neoenabler-14.00/source/xml/inFAMOUSSecondSon_CUSA00004.xml) and the junminlee2004 switches in [shadPS4's patch collection](https://github.com/shadps4-emu/ps4_cheats/blob/main/PATCHES/InfamousSecondSon.xml). The four converted branches preserve their original destinations.

## Startup crash investigation

Do not reinstall the first 27,994,947,584-byte rebuild. It passes package consistency checks with incomplete data. The earlier statement about initial switches describes the first test only. Both resolution and refresh switches were turned off for diagnosis. Three launches failed with SIGSEGV at game address 0x84b3ed (offset 0x44b3ed from the runtime text base), callers 0x84b072, 0x69c6cd and 0x69c4c7. Both the unpatched run and the run without the 8 GB override failed in the same place. The global memory override was restored.

The loader looks up shader key 0x27e19c68a92873b4. The lookup returns null and the game reads offset 0x98 through it. The matching bytes occur in the original all_shaders.xpps but are absent in the initial build. A single DeflateStream.Read can return before the full decompressed sector has been read. The workspace's original PkgTool extractor uses one such read, leaving zeroes in the remainder. This also affects directory entries. Case checking alone cannot detect this.

Use the separate full-sector reader in iss-build/verify, which calls ReadExactly. Its comparison mode reads every original file and requires the same path, length and bytes in the rebuilt package. Check for a final line reporting zero changed files in iss-build/repaired/compare.log, then verify package consistency separately. Do not use the first upload or install scripts for a repaired package because they have the old size and path.

## Corrected build

The corrected install package is in `iss-build/repaired/` and is 31,249,006,592 bytes. The comparison in `iss-build/repaired/compare.log` verified all 1,868 inner game files (31,148,685,158 bytes) with no differences from the original backup. The original lookup key is present once at byte offset 0x1e3a0 in art/cache/all_shaders.xpps. Package verification passed all 57 checks. This verification covers original game content. It does not verify runtime performance.
