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
