# Ground texture rings and scrub brush distance

Found 2026-12-30 after James played LOD8 + OBJ8 + VIEW4 (`nitro.lod8obj8view4memvtx2.exe`, clean,
12,529 terrain vertices at peak). With the geometry pop-in gone, two more rings showed up.

## Ground texture levels (the "shade rings")

The terrain walker `0x496a00` is called with one of two callback pairs, picked by the option byte
`0x5fb0eb` at `0x495f3f`:

- `0x4972c0` / `0x4972d0`: untextured ground.
- `0x4973d0` / `0x497490`: textured ground. This is the one in use.

`0x4973d0` runs once per 8x8 block of cells and picks the block's texture:

```
value = width * 40 * scale            ; width = [[cam+0x3c]], the 640 the game renders at
level = 0x88 - (float bits of value >> 23)
level = clamp(level, 0, 6)
texture = 0x46f570(0x5ae8b8 + level*8, cam)
```

So there are 7 ground texture levels, level 0 nearest, and the switch points sit at fixed distances
around the camera. Coarser levels are flatter and lighter and carry the road as a blocky strip,
which is the shade change James saw on the road and all around the car. Under a Glide wrapper the
game still believes it is at 640x480, so at 2160 lines the switches come about 4.5 times too early.

`tools/patch_nitro_ground.py --tex N` lowers the `0x88` at `0x497442` (file `0x96843`) by N, which
moves every switch 2^N times further out. N = 2 restores the texel density the game was tuned for.
These textures have no GPU mip chain behind them, so a big N will shimmer in the distance.

## Scrub brush (ground clutter)

`0x45f150` (Terrain Detail option, byte `0x5fb0e2`) draws a fixed list of clutter items
(`[0x5909b4]`, positions inside a 100 unit tile). The tile is snapped to the camera and repeated
over the 9 offsets in the table at `0x4fa2e8` (3x3 tiles), each instance is dropped where the
ground type has no clutter (`0x497790`, table `0x4c49f8`), where the ground is more than 5 units
above the ground under the camera (`0x4c4a50`), or where depth is over 120 (`0x4c4a58`).

`tools/patch_nitro_ground.py --scrub` moves the tile table to the unused end of `.text`
(`0x4c0308`, 25 entries for 5x5 tiles), repoints the loop (`0x45f2ca`, `0x45f2d7`, end test at
`0x45f5f5`) and raises the cull depth to 240. 7x7 would need 392 bytes of table and `.text` only
has about 250 spare, so going further means computing the offsets in code instead of a table.

## Anti-aliasing

dgVoodoo's `[Glide] Antialiasing` is already `8x`. The jagged mesa outlines are the horizon
backdrop, a keyed (cut-out) picture; multisampling doesn't smooth keyed edges. No fix yet.

Status: TEX2 + SCRUB2 and TEX3 + SCRUB2 variants built on top of LOD8 + OBJ8 + VIEW4 + MEM + VTX2;
not play-tested yet.

## Play test of TEX2 + SCRUB2 (2026-12-30) and what is left

James: looks a lot better, nothing old came back, scrub now shows well ahead of where it did, the
ground rings are further out but still there. Two leftovers:

1. **The road's shade change did not move with TEX2.** So it is not the level picker at
   `0x4973d0`. Not found yet. It is not the "node bigger than 8 cells" switch either: at LOD8 a
   16-cell node can only be a leaf beyond about 800 cells.

2. **Hill polygons popping and textures sliding at road cuts, 40 to 50 feet away.** (Solved 2027-01-01,
   and the reading below is wrong: it is merging after all, see EDGES in [terrain-popin.md](terrain-popin.md).) Reading the
   quadtree (`0x4961b0`): a node is a leaf when `dist^2 > size^2 * ring'`, always splits when
   `2 * dist^2 < size^2 * ring'`, and in between splits on the height error at its edge midpoints
   and centre (`[0x5fb5ac]`). `ring' = |cam[8]| * ring / (width / 2)`, about equal to the ring
   value (2560 at LOD8), so everything within roughly 70 cells of the camera is already single
   cells. This close-up popping is therefore not LOD. Best reading, not proven: the game has no
   working depth buffer. It sorts polygons back to front into 4096 depth buckets by one depth per
   polygon (`0x498dc0`, terrain uses the farthest vertex) and draws them in that order, so big
   steep polygons next to flat ones swap order as the camera moves. `zglide.dll` has a W-buffer
   mode behind bit 0 of its init flags (`0x10001dea`: `grDepthBufferMode(2)`,
   `grDepthBufferFunction(3)`, `grDepthMask(1)`, one `grBufferClear` with depth 0xFFFF), but
   `grBufferClear` has no other call site, so nothing clears depth per frame and the mode can't be
   in use as shipped. A real fix means turning that on and clearing depth every frame, which is
   `zglide.dll` work. The sliding texture is likely the same family (non-flat quads drawn as fans,
   re-cut when clipped).

## Road shade band and road cut-off (found 2026-12-30)

The road is drawn by the loop at `0x494590`, one quad at a time, from the road segment list
(`0x5e5008`). Per quad it takes the view depth of the midpoint:

- depth > **450.0** (`0x4c4f68`): the quad is skipped. Beyond that you see only the road painted into
  the terrain texture, which is the blocky pavement in the distance.
- depth < **60.0** (`0x4c4f6c`): the quad uses the 10 near road textures of its road type, otherwise
  the 10 far ones (table `0x5006a0`, 20 per road type). The far set is a different shade. That is the
  band across the road, and why TEX2 / TEX3 never moved it.

`tools/patch_nitro_road.py` sets both (default 480 and 1800). Build ROAD = TEX3 + this; not play-tested.
Things to watch: shimmer on the lane stripes, and road showing through hills far away.

## Why the ROAD patch showed nothing on dirt roads (2026-12-30)

James ran the ROAD builds twice and the road looked the same. The road texture table at 0x5006a0 holds 3 road types with 20 texture indices each (10 used nearer than the 60.0 switch, 10 beyond it). Only type 0 has two different sets; types 1 and 2 list the same five textures in both halves. So on those roads, including the dirt road in his screenshot, the 60.0 switch changes nothing. The patch still moves the 450.0 draw cut-off, and it is harmless, but it is not the cause of the shade band.

Also ruled out: the per-vertex distance shade used by roads and terrain, `clamp(z * 0.000417 + 0.75, 0.75, 1.0)` (slope at [0x618000], base at [0x617ffc]). It is a smooth ramp over 600 units.

## Lead: hard mipmap steps in the Glide layer

zglide.dll's init (0x10001dbc-0x10001dd7) calls `grTexMipMapMode(tmu, mode, FXFALSE)` with mode = GR_MIPMAP_NEAREST when its flag at 0x1001ee68 is set, else GR_MIPMAP_DISABLE. LOD blending is never on and zglide does not import grTexLodBiasValue. Each texture therefore drops to its next smaller mip level along a hard line at a fixed distance, which is what a shade band on the road and ground looks like.

Test: dgVoodoo.conf `[Glide] DisableMipmapping = true` (launcher name with NOMIP). At 2880x2160 most textures are magnified, so running without mipmaps may simply look better; the risk is shimmer in the far distance. A proper fix would be LOD blending or a LOD bias in zglide.
