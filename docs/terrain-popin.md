# Terrain pop-in

Two separate things, both in `nitro.exe` (SHA-256 `cd0b7b20...2d58`).

## 1. Detail rings (the bad one)

The ground is a quadtree, drawn by `0x4961b0` (set up in `0x4959d0`). For a quad of size S
at distance d from the camera:

- d > S * sqrt(A): never subdivide. This is the hard ring.
- d < S / sqrt(2), so the camera is over the square: always subdivide. (Corrected 2027-01-01: an
  earlier version said S * sqrt(A/2), but the compare at `0x496334` is against S^2, without the ring.)
- in between: subdivide when the midpoint height error times S is bigger than
  `d^2 * tol` (d^2 is rounded down to a power of two first, which makes the bands even blockier).

There's no blending between levels, so every switch is a visible pop. `A` scales with the
float at `0x5009a8`, the tolerance with `0x5009ac`. **Terrain Resolution** sets them:

| Setting | ring `0x5009a8` | tol `0x5009ac` |
|---|---|---|
| Low | 6.4 | 1/256 |
| Medium | 16 | 1/384 |
| High | 40 | 1/576.6 |

Ring distance goes with sqrt(ring). Rough numbers on High with a 90 degree view: full detail
(2-cell quads, 5 m cells) only out to about 60 m, then rings near 125 m, 250 m and 500 m.

The values are written in two places: the options handler `0x4957b0` and the level-load
function `0x498060`. `tools/patch_nitro_lod.py nitro.exe out.exe FACTOR` multiplies the High
ring by FACTOR^2 and divides the tolerance by FACTOR^2, so the rings sit FACTOR times further out.

| Variant | ring | tol | SHA-256 |
|---|---|---|---|
| x2 | 160 | 1/2306 | `38ab2842...afd4` |
| x4 | 640 | 1/9225 | `8a55fc70...ac5a` |
| x8 | 2560 | 1/36900 | see script output |

Risks to watch: triangle count grows with FACTOR^2, the terrain code uses signed 16-bit
vertex indices (`movsx` at `0x4961c5`) and a per-frame bump arena (`0x60b660`), and nothing
checks either for overflow. x2 should be well inside the limits; x4 is the stress test.

Status: **x4 play-tested by James on 2026-12-29 (Glide, B2 launcher): "looked so much better", no crash.**
It does bring on the Glide texture corruption sooner (more terrain textures in view), see
[glide-texture-bug.md](glide-texture-bug.md). x2 and x8 not tested yet.

### Squares merged next to the camera (EDGES, 2027-01-01)

The height error test looks at the centre of the square and, for squares bigger than 2x2, at four
points halfway to the corners, all against the average of two opposite corners. The middles of the
four edges are never checked. At the foot of a road cut the fold can run so that those points pass
exactly. The square then stays merged at any distance, until the camera is within about 7 units
(2x2) and the "always subdivide" rule splits it. It snaps into its real shape beside the car: a
triangle of ground pops in or changes shade. This is an original bug, the detail setting doesn't help.

`tools/patch_nitro_edges.py` adds the four edge midpoints to the test, with the game's own
tolerance (hook at `0x496511`, code at VA `0x4c0f88` and `0x4c0f00`, needs the CLOCK code space).

Measured on Taurus's first mission, 150 steps over about 75 units of the corner: two big patches
popped with the old check, none with the new one. About 2 to 6 percent more ground corners at most
spots, still 60 fps. Checked on that mission and on Drag & Jump. Not checked: Ruins, multiplayer.
Merging with distance remains, so far ground can still change shape a little.

**Full detail around the camera (same patch, second part).** A square can be flat and still change
brightness when it splits, because only its corners carry light. With the edge test alone such squares
still jumped in brightness 80 to 160 units ahead. The "always subdivide" rule (`2 * dist^2 < size^2`,
hook at `0x49632e`, code at VA `0x4c0eb0`) is now `dist < 40 cells` (200 units) for every size, set by
the patch's third argument.

Calculated with `popsim.py` from the map heights and the merge rule, over about 330 units of that corner:

| | changes within 60 units | nearest change |
|---|---|---|
| original test | 36 | 6 units |
| patched | 0 | 199 units |

Lines 14 units left and right of the drive gave the same for the patched build. In the game, both ways
through the corner in steps of about 1 unit: no ground pops in the frames that changed most. 60 fps at
five spots there and on Drag & Jump with the radius at 36 and 42 cells; at 50 cells one spot fell to 55.
A radius that grows with the square's size cost far more (45 fps and less for a similar distance).

**Corner limits (same patch, third part).** Every small square beside a merged one adds its corners to
it. The view cutting code (`0x46bae0`) copies the polygon to a stack buffer for 68 corners without a
check, and the screen cutting code after it (`0x46a990`) adds up to four copies in room for 134. Full
detail beside a flat 32-cell square made 70 corners and crashed on Ruins (`c0000005` at `0x46beea`).
The original has the same weakness, it just rarely puts that much detail beside a big square. Now:

- squares of 32 cells and up are always split (one byte at `0x4962a5`, the game did that from 64), so a
  square can't have more than 64 corners;
- a square with more than 24 corners is drawn as triangles by the game's own fallback (`0x49706c`, room
  for 97), hook at `0x496de3`, code at VA `0x4c0ec8`.

Tested at the crash spot in 84 views and in 220 views along Ruins' roads: no crash (also 940 views on the bumpiest ground, pothole field included), never more than 25
corners. With the limits switched off in the running game it crashed there at the same address. 50 to 54
fps in one view near that spot, the detail radius makes no difference to it. Tools: `corners.py`,
and `ruinz.py` with `startruins.sh`, which load a race's ground in Instant Melee.

`drive.py` and `drivecheck.py` step along a curved path and score the frames (the score is noisy, look at
the sheet), `nearab.py` weighs radius against frame rate in the running game.

Tools in `tools/depthrig`: `jumps.py` (tiny steps, flags picture tiles that jump instead of slide),
`polys.py` (the ground polygons really queued at two spots), `mergeab.py` and `mergesw.py` (old and
new check in the running game). Don't use `depth.py off/on` on a ZBUF build: `on` installs an old
live experiment, not the code in the build, and ground then shows through roads.

## 2. View distance

Far clip is set in `0x434af0`: Visibility Range "near" uses 150, otherwise the float at
`0x4f36b4` (default 600). That float is loaded per level at `0x4b4811`
(`fild [ebx+0x13f]`), which is why some maps let you see further. Not patched yet.

## Other terrain settings

- Terrain Detail (`0x5fb0e2`) gates a separate pass in `0x45f150`.
- Terrain Resolution byte `0x5fb0e7`, Visibility Range byte `0x5fb0ea`.
