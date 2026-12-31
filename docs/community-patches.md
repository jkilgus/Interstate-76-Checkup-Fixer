# Other people's work on Interstate '76, and what we take from it

Notes from 2026-12-31. Nothing from these projects is copied into this repo; this page
says what they are, how they compare, and which ideas were ported (with credit).

## Interstate '76 Ultimate Patch (Andy, codingandy.com)

A patch for the **base GOG game** (i76.exe, software renderer through cnc-ddraw at
640x480 stretched to the screen). Not Nitro, not Glide. It builds on the 2019 AiO
patch (UCyborg, netcode by Shane) and on i76-everywhere by James Valentine
(github.com/therealjkvalentine/i76-everywhere, MIT). It ships with source for most of
its parts and thorough technical notes.

| area | Ultimate Patch (base game) | this project (Nitro) |
| --- | --- | --- |
| frame rate | 25 FPS cap; a 120 FPS simulation-tick layer was tried and switched off for one-frame glitches | 60 FPS, game speed taken off the frame rate (CLOCK patches) |
| widescreen | wider field of view on a stretched 640x480 picture; 2D stays stretched | real 1600x1200 in Glide, wider view, HUD kept in shape (WIDE169C) |
| view distance | far clip 1800, bigger render pools | 4x map view distance, 8x detail rings, vertex ceiling lifted |
| music | wmmhk.dll takes the place of winmm.dll and plays music\N.mp3 for CD track N; volume slider works | not done yet; nitro.exe asks for CD audio the same way, so this is portable |
| sound volume | audio session reset to full volume at start | not done |
| mirror: stopped car missing | one byte at base 0x49010e | ported: `tools/patch_nitro_mirror.py` ([mirror.md](mirror.md)) |
| mirror distance | 100 -> 1000 (i76-everywhere) | ported, same script |
| ground vanishing for one frame | terrain footprint recomputed (i76-everywhere) | not ported; needs that project's source |
| laptops with two GPUs | export flags added to the exe | not done; their script is generic |
| poem shuffle | fixed | not done |
| extra Melee vehicles | i76car.def + three .vcf | untested on Nitro (it uses nitcar.def / nitmcar.def) |

Useful cross-check: their frame limiter DLL (I76PATCH.dll) keeps its mission period as
a float at file offset 0x1A54, the same place `tools/patch_nitpatch_fps.py` changes in
Nitro's nitpatch.dll. Their physics sub-step fix (0.05 -> 0.07 s threshold; nitro.exe
has the same three pushes at 0x4474de, 0x4622ab, 0x4629dc) matters at 20 to 25 FPS
only; at 60 a frame never reaches the threshold.

Nothing in the patch or its notes deals with the looping-sound bug.

## Alpha-to-gold symbol research (Interstate SeventyFix)

**<https://github.com/InterstateSeventyFix/I76-Symbol-Research>**

The original developers' own names for about 1,600 functions and 800 variables. The
alpha builds of 10 February 1997 (I76INT.EXE and I76DBG.EXE) still carry debugging
symbols; Interstate SeventyFix matched them by behaviour, constants, callers, data
references and table positions to the same code in the Gold Edition v1.2 exe
(I76.EXE). The repository holds the mapping table (`alpha_gold_symbols.csv`) and a guide
with the SHA-256 of each exe. Only matches classed as trusted are in it; doubtful ones
were left out on purpose.

How we use it: the addresses are for the Gold base-game exe, not nitro.exe. To use a
name on Nitro, find the same code there first (constants, call structure), then the name
tells you what you are looking at. Groups that help here: sound (StartEngineSound,
StopEngineSound, SetSirenSound, UpdateSoundOrientation), menus (InitMenu, OpenMenu,
CreateTextBitmap), DDraw_LockBuffer, the ZSORT routines. It is also the map for porting
these fixes to the base game.

The table lives in its author's repository, linked above; it is not copied here. Send
corrections to him, in the form his README asks for.
