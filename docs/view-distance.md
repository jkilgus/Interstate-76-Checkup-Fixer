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

