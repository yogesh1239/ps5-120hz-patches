# The Last Guardian: places that block or misbehave above 30 FPS

Source: github.com/tabnul/the-last-guardian-definitive (PC port that runs the PS4 1.03 program; same offsets as ours; license GPL-2.0), read 2026-12-25. Offsets are program offsets.

| Place | What happens | Cause | Their fix | For the PS5 |
|-|-|-|-|-|
| s06 falling bridge, tail catch (fb_110), #39 #131 | freeze in slow motion | speed 0.15 makes a step below 1/360 s, clock rounds to 0 | 30 FPS during slow motion, or no slow motion | our continuous clock + physics, or skip the slow motion in the script |
| s10 collapsing bridge (pi_160_p04_A), #38 | same, speed 0.10 | same | same | entry "Collapsing Bridge Freeze Fix" skips it already |
| s13 _055_Tunnel_Switch and other low gaps, #122 #58 | boy cannot crouch through | height pull 40 % per picture at 0x781f82 | scale by dt x 30 | program patch |
| s14 _000_Start, last pillar, #120 | Trico never jumps down | code counts pictures, not found | 30 FPS for a moment | open |
| s17 ST_010_BrainRoom, dome, #100 | dome heals too fast | heal value per picture | script scales darkDomeHealFastSpeed / SlowSpeed | script patch |
| s17 tower top, fans, #176 (open) | Trico disappears, no climb; 30 FPS + checkpoint reload helps | unknown | none | open |
| soldiers | fly too far | push per picture at 0x7c6ed2 | one push per 1/30 s | program patch |
| button holds | recognised too early | hold count per picture, 0x72d170 | count x dt x 30 | program patch |

slow.c runs the game's clock: original stands still at speed 0.10 from 60 FPS and at 0.15 from 90 FPS; text3.bin (safe.py) keeps 100 %.
They tried an exact clock without the matching physics change: the boy fell short of the tail (#131). Ours changes both; untested in the game.
At 30 FPS the original slow motion really runs at 0.083 instead of 0.15 (tail) and 0.083 instead of 0.10 (bridge); ours runs at the exact value, so it is shorter.
