# Object and shadow pop-in

James's report (2026-12-30, B2-LOD4): driving up to a box truck, the truck first switches from a
blocky model to the round one, and a bit closer its shadow appears. Same idea as the terrain rings,
just for objects.

## Where it lives in nitro.exe

- `0x4549e0` picks the detail level for every queued object. It compares the object's radius
  (`obj+0x10`) against `scale * depth * threshold[i]` for the three thresholds at `obj+0x1c..0x24`.
  Bigger than any threshold means full detail (0), otherwise low detail (3), or 11 for a few object
  classes when the object is under 0.4 of the last threshold. The in-between levels are never returned.
- `scale` is `1.0 / camera[+8]`, set at `0x454ade` and `0x45457e`. The 1.0 is the float at
  `0x4c4804` (file offset `0xC3004`) and nothing else reads it.
- Shadows are queued in `0x454a90` only when Shadow Detail is on and the object's depth is under the
  float at `0x4c4810` (file offset `0xC3010`), which is 50.0. Nothing else reads that either.
  Shadow Detail 1 draws the shadow from the low model, 2 uses the object's current model.

## The patch

`tools/patch_nitro_objlod.py nitro.exe out.exe FACTOR` divides the scale by FACTOR (full detail
holds FACTOR times further out) and multiplies the shadow range by FACTOR. It stacks on top of
`patch_nitro_lod.py`.

| Build | scale | shadow range | SHA-256 |
|---|---|---|---|
| LOD4 + OBJ4 | 0.25 | 200 | `f452deadcf5b38b5deb3cf964ee22c68ea5929c83a46e481783f2592a72a3f48` |

Status: **play-tested by James 2026-12-30 (B2-LOD4-OBJ4): "much better", now on par with the terrain pop-in.** Not checked: whether vehicles have a second, separate detail
switch from the distances stored in their .vdf files, and how far shadows can go before they flicker.
