# Gravity Rush 2 US 1.11 • experimental PS5 v6

On 2026-12-25 the console accepted [the 24-entry XML](CUSA03694.xml). The previous 23 entries are unchanged. The last verified switch state was **Native 4K (PS4 Pro mode)** (8919962e) and **Variable 120 FPS v6 (GR2port, experimental)** (28d2be4b). All other Gravity Rush 2 switches were off. 4K requests 3840 × 2160 for both rendering and the game framebuffer. It needs the PS5 set to 2160p. Check the actual signal on the display. The requested refresh rate is 120 Hz. The actual frame rate remains unmeasured.

## First run and rollback

1. Launch Gravity Rush 2 from the PS5 home screen when the other game session is finished. Expect two patches. Confirm 120 Hz and VRR on the display. Check the first cutscene, speech and comic page timing, then try a gravity slide, a Lunar kick, rapid turns and free fall.
2. Compare the same challenge timer against a stopwatch for 30 seconds at native 4K, then 1440p if needed. Record sustained FPS separately from display Hz. Long frame times can slow simulation below 30 FPS. The v6 timing filter can also drift slightly around its target.
3. Close the game before changing switches in [Patch Manager](http://192.168.0.245:23900/xml_orbis/CUSA03694.xml). For the previous setup, turn off v6 and Native 4K, then enable 1440p (0a2894b7) and Variable FPS up to 120 (VRR test) (3f6cf14f). Never enable two FPS or two resolution entries. The v6 patch includes the GNF check.
4. For the 60 FPS baseline, close the game and select only Illusion 60 FPS (79242759). Keep forced 120 Hz off.

Do not regenerate the parent directory's XML over this profile. The pre-v6 file remains on the console as CUSA03694.xml.20261225-022729.bak. The local snapshots in gr2-build/console-before-v6-20261225-022729 are for comparison. Settings are shared with other games. Avoid restoring the entire settings file.

## Scope

The base is Junmin Lee's [120fps v6.0 test](https://github.com/junminlee2004/GR2port/blob/6d0a82bbefc007507bd032991d4ba2b784b99ad5/src/resources/patches/GravityDaze2-Orbis.xml). The offline adapter emits 107 additional hook sites from [GR2port](https://github.com/junminlee2004/GR2port/tree/6d0a82bbefc007507bd032991d4ba2b784b99ad5/src/graphics/gr2port). [The map](sites.txt) groups the addresses, overwritten lengths and destinations by source module. A Lunar slide-kick correction and a two-pass facial animation sampler bring the total to 109 local sites. The two comic caption hooks replace existing v6 writes.

- Movement covers Kat's movement steps, gravity kick sweep, slide handling, Quake Stomp, airborne lean, landing and wall behavior.
- Camera changes cover following, obstructions, slides, Surge Kick landing and rotation smoothing.
- Timing corrections cover frame windows, the paused-world job budget, layout rounding and comic caption speed, path stepping, Raven's crow and floating NPCs.
- Visual changes cover facial keys, scarf rotation, hair chain springs and speed streaks.

The PC port's full Lua mission and challenge fixes, Episode 23 scripted motion, per-contact damage history, cloth simulation, particle simulation and sound pre-delay callbacks are outside this build. These depend on additional runtime state or renderer behavior. Do not assume mission or audio timing is resolved. No DLC, save or global display changes were made by this build.

## Checks and limitations

The reviewed XML SHA-256 is `1a8a86ac5721b95ef94e32edc79073e2afff97befbbad86b909eec05c5c34d85`. The v6 entry contains 1,458 writes, 44,825 bytes. Static checks cover the US executable hash, patch collisions, two generated code placements, source signatures and branch targets. Independent review identified a rotation lane error, fixed before deployment. The native harness exercises the generated movement of the camera, rotation weights and stopped-world budget at 91 rates, plus interpolated and exact face keys. It uses synthetic inputs. It does not execute the game or validate PS5 memory mappings.

The additional code uses the tail of the final 16 KiB executable page, starting at 0x1a5c600, after the file-backed part. Upstream also places code at 0x1a5ff00. Upstream state uses padding beyond the declared writable segment. Actual availability and stability require hardware testing. The Xbyak adapter substitutes game-relative references and the game's powf for host pointers. The local face sampler uses stack space instead of host thread-local storage.

## Rebuild locally

The upstream GR2port code is credited to Junmin Lee and contributors under GPL-2.0-or-later. See [license](LICENSE.txt). The Xbyak checkout used was 44a72f369268f7d552650891b296693e91db86bb. Use a clean GR2port checkout at 6d0a82bbefc007507bd032991d4ba2b784b99ad5. Run these commands from this directory on x86-64 Linux with AVX, GCC and GNU binutils.

```bash
python -B build_v6.py '/mnt/games3/Games/Gravity Rush 2/CUSA03694/eboot.bin' /tmp/gr2port-review-25 <GR2fork-source>/externals/xbyak
python -B test_v6.py
sha256sum CUSA03694.xml
```

Both scripts operate locally. Compiler versions can affect emitted bytes. Recheck the artifact before deployment.
