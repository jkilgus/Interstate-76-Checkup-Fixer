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

## Alpha-to-gold symbol list (Interstate SeventyFix)

A CSV of about 2,500 original developer names for functions and variables. An early
alpha build of the game (I76INT.EXE) still carries the names; they were matched by
code to the retail ("gold") base-game exe, with both addresses, a C declaration and
the matching evidence per row. 1,651 functions and 890 variables, nearly all marked
trusted.

The addresses are for the base game, not nitro.exe. To use a name on Nitro, find the
same code there first (constants, call structure). Groups that will help here: sound
(StartEngineSound, StopEngineSound, SetSirenSound, UpdateSoundOrientation), menus
(InitMenu, OpenMenu, CreateTextBitmap), DDraw_LockBuffer, the ZSORT routines.

The list is its author's to publish, so it is not included in this repo.
