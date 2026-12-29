# PS5 120 Hz patches

These patches target higher frame rates and 120 Hz output on a jailbroken PS5. Actual FPS depends on the game and scene. Where available, try Illusion XML on the installed game first. Runtime switches take effect on relaunch without rebuilding the package. Some games also have scripts for editing your own dump.

| Game | Version | What it does | Status |
|-|-|-|-|
| [Elden Ring](elden-ring/) (PPSA04609) | 01.018.001 | Dynamic 1260p–1620p or fixed 1440p, optional 120 FPS target and 120 Hz request | Experimental. Dynamic mode tested locally only. |
| [Silent Hill f](silent-hill-f/) (PPSA21159) | 01.003.000 | 120 Hz output, frame rate unlocked up to 120 fps, optional lower automatic resolution | Tested on PS5 Pro, firmware 14.00. The resolution patch only in a short run. |
| [Silent Hill: Townfall](silent-hill-townfall/) (PPSA33286) | 02.003.000 | 120 Hz output, frame rate limit raised to 120 fps in Performance mode, optional lower automatic resolution | Experimental. One short run on PS5 Pro, firmware 14.00. Frame rate not measured. |
| [Lost Soul Aside](lost-soul-aside/) (PPSA26358) | 01.102.000 | 120 Hz output, frame rate unlocked up to 120 fps | Tested on PS5 Pro, firmware 14.00 |
| [Scarlet Nexus](scarlet-nexus/) (PPSA02174) | 01.008.000 | Requests 120 Hz output and adjusts frame timing for up to 120 fps | Tested on PS5 as a package |
| [Granblue Fantasy: Relink](granblue-fantasy-relink/) (PPSA06955) | 02.000.006 | 120 Hz output, frame rate limit raised to 120 fps | Tested on PS5 Pro, firmware 14.00, about 90 fps |
| [Yakuza Kiwami 3 & Dark Ties](yakuza-kiwami-3/) (PPSA30223) | 01.015.000 | 120 Hz output, frame rate unlocked up to 120 fps, optional render resolutions and no colour filter | Experimental. 120 Hz output and no colour filter confirmed on PS5 Pro, firmware 14.00 only |
| [Assassin's Creed Black Flag Resynced](ac-black-flag-resynced/) (PPSA28183) | 01.006.038 | 120 Hz output in Performance mode, limit raised from 60 to 120 fps, optional lower automatic resolution | Works on PS5 Pro, firmware 14.00. Frame rate not measured. PS5 Pro only. |
| [Demon's Souls](demons-souls/) (PPSA01341) | 01.007.000 | 120 Hz output, frame rate unlocked, game speed, physics and movies follow the real time | Experimental. Works on PS5 Pro, firmware 14.00 only, 102.7 fps measured in one place. Movies and long play not checked. |
| [Denshattack!](denshattack/) (PPSA29952) | 01.001.000 | 120 Hz output, frame rate limit removed | Works on PS5 Pro, firmware 14.00. Frame rate not measured. |
| [Ghost of Tsushima Director's Cut](ghost-of-tsushima/) (PPSA02225) | 02.024.000 | 120 Hz output, which also lifts the 60 fps limit | Experimental. Ran on PS5 Pro, firmware 14.00, 90+ fps seen, not measured. Clouds may move too fast. |
| [Saros](saros/) (PPSA07631) | 01.005.002 | 120 Hz output, frame rate unlocked, automatic resolution aims at 90 instead of 60 fps | Experimental. Works on PS5 Pro, firmware 14.00, 92.5 fps measured in one place. Long play not checked. |
| [Ghost of Yotei](ghost-of-yotei/) (PPSA26344) | 02.002.000 | Makes the greyed-out VRR section and Uncapped selectable | Works on PS5 Pro, firmware 14.00, 87 fps measured in one place. Also needs a Patch Manager that keeps the game's own VRR type. |
| [DRAGON BALL: Sparking! ZERO](dragon-ball-sparking-zero/) (PPSA15210) | 03.000.005 | 120 Hz output, frame rate unlocked, optional lower automatic resolution. Offline only | Experimental. An older version ran on PS5 Pro, firmware 14.00, at 80 to 85 fps. The current version is not checked on the PS5. |
| [Oblivion Remastered](oblivion-remastered/) (PPSA21203) | 01.512.105 | Stutter fixes, optional 120 Hz | Unfinished, only partly tested |

PS4 games on a PS5 Pro, as memory patches for Illusion Patch Manager:

| Game | Version | What it does | Status |
|-|-|-|-|
| [Bloodborne](bloodborne/) (CUSA03173) | 01.09 | 1440p or 4K, 90 fps limit or any frame rate up to 120, 120 Hz with VRR | Tested on PS5 Pro, firmware 14.00. 4K only in one short run. |
| [The Last Guardian](the-last-guardian/) (CUSA03745) | 01.03 | 1440p or 4K, unlocked frame rate, 120 Hz with VRR | First part of the game tested on PS5 Pro, firmware 14.00 |
| [Gravity Rush Remastered](gravity-rush-remastered/) (CUSA01130) | 01.00 | 1440p or 4K, up to 120 fps, 120 Hz with VRR | First part of the game tested on PS5 Pro, firmware 14.00 |

## Disclaimer

Unofficial, and not connected to Sony or any game publisher. For games you own. Modifying a console or a game is at your own risk: back up your saves first. Do not share patched game files.

## License

[MIT](LICENSE), by [yogesh1239](https://github.com/yogesh1239), for the scripts and texts.

The three XML files for the PS4 games also hold patches by other authors. They are named in each entry and in the README of the game. Their own licenses apply, for example GPL-3.0 for NeoEnabler.
