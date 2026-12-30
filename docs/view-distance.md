# View distance

James (2026-12-30): after the detail rings and object pop-in, push the actual view distance out,
even past what each map asks for.

## Where it lives in nitro.exe

- Each map carries its own view distance as an integer in its world header. The level loader reads
  it at `0x4b480a` (`fild [ebx+0x13f]`) and stores it as a float at `0x4f36b4` (600 by default).
- `0x434af0` builds the camera with `0x469dd0(out, viewport, fov = pi/2, aspect, far, near = 1.0)`.
  `far` is `[0x4f36b4]` when the Visibility Range option is on its top setting, otherwise a fixed 150.
  `0x469dd0` clamps `far` to 100..100000.
- The camera copy at `0x4f36c8` keeps `far` at `0x4f36d8`, and every later camera rebuild reuses it,
  so scaling the stored value once at load covers the lot.

## The patch

`tools/patch_nitro_view.py nitro.exe out.exe FACTOR` rewrites the loader tail to multiply the map's
value by a float stored in unused slack at the end of `.text` (`0x4c0300`, file offset `0xBF700`).

| Build | multiplier | SHA-256 |
|---|---|---|
| LOD4 + OBJ4 + VIEW2 | 2 | `33d1ac9ca235b307bc95e4e6154989abc2600350da38721a81894a6fc942a7cb` |
| LOD4 + OBJ4 + VIEW4 | 4 | `6821316baafad94fc8b191105f7ba54d4ddff896fbf589d5bf4bc332b25f442c` |

Status: **VIEW4 play-tested by James 2026-12-30: the view distance works**, but a few seconds
into the mission the ground and road textures drop to a flat colour with smeared strips, come
back, and drop again. See the next section.

Not checked yet:

- whether fog distance follows the camera's far value or is fixed,
- limits on how many scenery objects and terrain vertices fit in a frame (the per-frame lists for
  vehicles hold 128 entries with no bounds check, and terrain uses signed 16-bit vertex indices),
- depth precision at long range.

## Texture drop-out at VIEW4 and the cache patch

Suspects, both being tested:

1. The emulated card. The test copy's dgVoodoo.conf had `VideoCard = voodoo_banshee`, which
   dgVoodoo treats as a fixed 16 MB card whatever `MemorySizeOfTMU` says. Switched to
   `other_greater`, `OnboardRAM = 128`, `MemorySizeOfTMU = 65536` on 2026-12-30.
2. The game's own caches. `nitro.exe` creates fixed-size private heaps at start-up, sized from
   installed RAM, and tracks the bytes free (the debug line is
   `cache,geom,tex,video free: %d,%d,%d,%d`):

   | Cache | Created at | Size on a 64 MB+ PC | Bytes-free counter |
   |---|---|---|---|
   | textures | `0x43b880` | 6 MB | `0x652780` |
   | geometry | `0x43a70f` | 2,000,000 | `0x652784` |
   | file cache | `0x4671c0` | 11 MB, 2000 entries | `0x6520a0` |

   When a texture allocation fails the game purges unreferenced textures (`0x43c270`) and retries;
   if nothing can be purged it logs "Error: Texture cache overflow!" and the texture is not loaded.

`tools/patch_nitro_cache.py nitro.exe out.exe` raises the texture heap to 64 MB and the geometry
heap to 32 MB (two immediates). The file cache is left alone.

| Build | SHA-256 |
|---|---|
| LOD4 + OBJ4 + VIEW2 + MEM | `c0e775ac3aa616283cc65b26b76ae897bddb04e7ef91ef91c6c3e4c630407e9a` |
| LOD4 + OBJ4 + VIEW4 + MEM | `211fdc494c911c7c7f95ae0c7bdc35bac34e04ee710d41e3db3219ccddc36b5d` |

Status (2026-12-30): **neither was the cause.** A read-only sampler on the running game showed
under 1 MB of textures in use in both runs (texture bytes free 5.26 of 6 MB unpatched, 65.7 of
64+ MB patched), and VIEW4 still flickered with the bigger card and the MEM build. The MEM patch
is harmless and stays in the builds.

## What limits VIEW4: per-frame buffers

**VIEW2 + MEM play-tested by James in Glide: clean for several minutes, far pop-in no longer
visible on that map.** Peaks sampled at about 50 Hz during that run (view distance 1200):

| Per-frame buffer | Where | Limit | Peak at VIEW2 |
|---|---|---|---|
| polygon queue arena | base `[0x5fb4c4]`, current `[0x5fb4ec]`, allocated at `0x498960` | 370,000 bytes, no bounds check found | 195,992 (53%) |
| depth node arena | base `[0x5fb4e8]`, current `[0x5fb4e4]` | 128,000 bytes | 27,392 (21%) |
| terrain vertices | base `[0x653fa4]`, current `[0x60b660]`, 12 bytes each | 32,767 (signed 16-bit indices) | 18,828 (57%) |

Terrain polygons go into the polygon queue at about 100 bytes a triangle (`0x4972d0`), and the
depth sort (`0x498dc0`) drops anything more than 4096 units past its near bound. VIEW4 shows about
four times the ground of VIEW2, so it would run past both the polygon queue and the vertex limit.
That is the likely cause of the flat ground at VIEW4, but it has not been measured in a VIEW4 run.

So: VIEW2 is the safe setting with LOD4. Going further needs the polygon queue enlarged (one
immediate at `0x498965`) and the terrain vertex indices widened or made unsigned, which is real work.


## LOD8 glitch and what the buffers really are (2026-12-30, later)

Plain LOD8 (`nitro.lod8.exe`, view 600) ran clean for a couple of minutes, then for about 5 seconds a
corner of the sky took the ground texture and the ground went flat, right as a single enemy car
spawned. At that moment the logs show a new model loading, about 30 new textures going into
`zglide.dll`'s cache (count 401 to 431, no flush), and the polygon queue at its run peak (272K of
370K bytes). Nothing tracked hit its limit. That looks like the texture upload/bind path and went
to the Glide texture thread; the VIEW4 flat ground may be the same bug hit more often, so the
"VIEW4 overruns the buffers" explanation above is unproven.

The per-frame arenas are `VirtualAlloc` regions from `0x4a3c00(commit, reserve)` that commit more
pages on demand up to the reserve. Measured in a running LOD8 game:

| Pointer | Initial commit | Reserve (hard end) | Notes |
|---|---|---|---|
| `[0x653fa0]` transformed vertices, 12 bytes each | 0x1A5E0 | 0x40000 = 21,845 vertices | had grown to 0x1D000; index counter `[0x5a6898]` peaked at 9,524 |
| `[0x653f6c]` | same block, `+0xD2F0` | | starts 4,500 vertices into the block above, so the two can overlap once the vertex index passes 4,500; second counter `[0x5a689c]` peaked at 2,350. Not yet understood |
| `[0x653fa4]` terrain arena | 0x80000 | 0x90000 | |
| `[0x5fb4c4]` polygon queue | 0x5A550 | 0x60000 | no growth seen |
| `[0x5fb4e8]` depth nodes | 0x1F400 | 0x40000 | |

The four regions sit back to back in memory, so running off the end of one lands in the next.


## The real limit: 4,500 terrain vertices (2026-12-30, found after the LOD8 + VIEW2 run)

LOD8 + VIEW2 (`nitro.lod8obj4view2mem.exe`) was wrong from the first frame of the mission while
`zglide.dll`'s texture cache sat calm (190 of 1024 entries, no flush). The cause is in the game:

- The terrain code (`0x4959d0` setup, `0x4961b0` recursion) numbers its vertices with the counter
  `[0x5fb5cc]`, reset each frame. Nothing checks it.
- Vertex positions go to `[0x653fa0] + i*12` (x, y, z floats).
- Their texture coordinates go to `[0x653f6c] + i*12` (u, v), written at `0x495c0a`, `0x49697b`,
  `0x496cd7` and read back when polygons are emitted (`0x497335`, `0x4974fa`).
- `0x431c22` sets `[0x653f6c] = [0x653fa0] + 0xD2F0`, which is 4,500 vertices into the SAME block.

So vertex 4,500 and up are written on top of the texture coordinates of vertex 0 and up. The
polygons are still sent textured, with world positions where u and v should be, which is the flat
colour with smeared strips. Stock settings stay under 4,500; longer rings and view distance don't.

How the runs line up (terrain arena records, 12 bytes each, run about 4.3 per vertex):

| Run | Arena records, peak | Est. vertices | Seen |
|---|---|---|---|
| LOD4 + VIEW2 | 18,841 | about 4,400 | clean (just under) |
| plain LOD8 | 23,558 during the glitch | 5,000 to 5,400 (block had grown to 0x1D000) | 5 s glitch |
| LOD8 + VIEW2 | 21,758 to 34,630 | 5,000 to 8,000 | broken from the start |

The earlier guesses in this file (texture heap, polygon queue, signed 16-bit overflow at 32,767,
"new car spawn") were wrong or only coincided with the busy stretch. The vertex count itself has
not been sampled yet; the estimates above come from the arena size and the committed block size.

### The fix: `tools/patch_nitro_vtx.py`

| File offset | Was | Now | What |
|---|---|---|---|
| 0x30FF5 | `68 00 00 04 00` | `68 00 00 0C 00` | vertex block reserve 0xC0000 |
| 0x30FFA | `68 E0 A5 01 00` | `68 00 00 0C 00` | commit it all up front |
| 0x31022 | `05 F0 D2 00 00` | `05 00 00 06 00` | texture coordinates at +0x60000 |
| 0x3102C, 0x31031 | `68 00 00 08 00` | `68 00 00 10 00` | terrain arena 0x80000 to 0x100000 |
| 0x97D60 | `68 00 00 04 00` | `68 00 00 10 00` | polygon queue reserve 0x100000 |
| 0x97D65 | `68 50 A5 05 00` | `68 00 00 10 00` | polygon queue commit 0x100000 |

Each array now holds 32,768 vertices, which is all the game's signed 16-bit vertex indices
(`movsx` loads all through `0x4961b0` to `0x4972ac`) can address. Past that needs the indices
widened. The arena and queue were at about 80% in the LOD8 + VIEW2 run, so they are doubled too;
depth nodes point at queue entries with full 32-bit pointers, so the bigger queue is safe.

Status: play-tested by James on 2026-12-30 with LOD8 + OBJ4 + VIEW2 + MEM + VTX
(`nitro.lod8obj4view2memvtx.exe`, SHA-256 `c920ac18...2b18`), the combination that was broken from
the first frame without it. Clean, no flat ground, no sky glitch.

### Going wider: `--wide`

`patch_nitro_vtx.py --wide` reads the vertex indices unsigned (`movsx` to `movzx` at 21 places), so
each array holds 65,536 vertices (block 0x180000, texture coordinates at +0xC0000), and gives the
terrain arena and polygon queue 4 MB each and the depth nodes 1 MB. The `movsx` at `0x496846` is
left alone: that word is a signed map coordinate in a 0x1C-byte quad record, not a vertex index.
The 12-byte records walked by `0x497240` / `0x497280` are edge-split trees (two vertex indices and
two child pointers). Built as LOD8 + OBJ8 + VIEW4 and LOD8 + OBJ8 + VIEW2; not play-tested yet.

Play-tested 2026-12-30: LOD8 + OBJ8 + VIEW4 + MEM + VTX2 (`--wide`) is clean. Peaks over a 6 minute
mission at view distance 2400: 12,529 terrain vertices (of 65,535), terrain arena 627,272 bytes and
polygon queue 533,204 bytes (of 4 MB each), depth nodes 36,016 bytes. LOD8 + VIEW2 peaked at 8,197
vertices. What is left to push is in [ground-detail.md](ground-detail.md).
