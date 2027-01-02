# Settings you can change yourself

`launchers/i76-settings.ini` holds the detail numbers, and
`tools/i76-tune.ps1` (plain Windows PowerShell, nothing to install) writes them
into a copy of a built exe just before the game starts. The tuner adds no code:
it only rewrites numbers that the patches already put in place, and it checks
each spot first, so it refuses an exe that was not built with those patches.

| Setting | 1 means | What it writes (file offsets in a clock-patched build) |
|---|---|---|
| TerrainDetail (1-16) | 1997 pop-in rings | ring 40*n^2 at 0x94BD8 and 0x9748B, tolerance (1/576.6)/n^2 at 0x94BE2 and 0x97495 |
| ObjectDetail (1-32) | stock | detail scale 1/n at 0xC3C04 |
| ShadowDistance (1-32) | 50 units | 50*n at 0xC3C10 |
| ViewDistance (1-6) | each map's own | multiplier at 0xBF700 |
| GroundTexture (0-6) | 0 = stock | byte 0x88 - n at 0x96843 |
| ScrubDistance (1-2) | 120 units | 120*n at 0xC3E58 |
| RoadDistance (1-6) | 450 units | 450*n at 0xC4368 |
| FrameRate (20-120) | 20 = stock | 1/fps at nitpatch.dll 0x1A54 |
| VSync (on / off) | | off: the `nosync` zglide (`patch_zglide_nosync.py`) and the `nosync` dgVoodoo conf; both are needed (launcher) |
| AllCores (on / off) | | on: `ddraw.ini.multicore`, which has `singlecpu=false` under `[nitro]`. cnc-ddraw otherwise pins the game to one core, where the graphics driver's own thread held it up for about 33 ms at a time (launcher) |
| GroundFixes (on / off) | | picks the base build with or without `MIRROR-DIAG-TRIPHYS-ZBUF-EDGES-SMOKE`, `STEER`, `ROADTRI`, the eight pieces from `ARROWS` to `SHADOW` and, in 16:9, `HUDTEX` (launcher; `make_nitro_build.py`). Files: `nitro.fixed169grit.exe`, `nitro.fixed169.exe`, `nitro.fixed43grit.exe`, `nitro.fixed43.exe`. On by default. Not tested online |
| GroundGrit (on / off) | | the same build with or without `DETAIL2`: a grey grit layer on `tp07` ground near the camera, made from ambientCG Ground079S, CC0 (launcher) |
| Widescreen (16:9 / off) | | picks the widescreen or the 4:3 base build (launcher) |

The base must be a build with LOD, OBJ, VIEW, VTX2, TEX, SCRUB2 and CLOCK (see
`make_nitro_build.py`). With the shipped defaults and RoadDistance 1 the output
is bit-identical to the tested build.

Why the limits: at TerrainDetail 8 the full-detail ring (2,560 units) already
covers a ViewDistance 4 map (about 2,400), with about 12,500 terrain vertices
at the worst spot measured. The vertex block holds 65,536. ViewDistance 6 should
stay around half of that; past it nothing checks for overflow.

A launcher that uses it: read `Widescreen`, run the tuner
(`-Settings ini -BaseExe base.exe -OutExe nitro.custom.exe -BaseNitpatch
nitpatch.orig.dll -OutNitpatch nitpatch.custom.dll`), stop if it fails, then
swap the files in and start the game the same way the other launchers do.
