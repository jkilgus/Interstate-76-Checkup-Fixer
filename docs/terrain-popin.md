# Terrain pop-in

Two separate things, both in `nitro.exe` (SHA-256 `cd0b7b20...2d58`).

## 1. Detail rings (the bad one)

The ground is a quadtree, drawn by `0x4961b0` (set up in `0x4959d0`). For a quad of size S
at distance d from the camera:

- d > S * sqrt(A): never subdivide. This is the hard ring.
- d < S * sqrt(A/2): always subdivide.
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

## 2. View distance

Far clip is set in `0x434af0`: Visibility Range "near" uses 150, otherwise the float at
`0x4f36b4` (default 600). That float is loaded per level at `0x4b4811`
(`fild [ebx+0x13f]`), which is why some maps let you see further. Not patched yet.

## Other terrain settings

- Terrain Detail (`0x5fb0e2`) gates a separate pass in `0x45f150`.
- Terrain Resolution byte `0x5fb0e7`, Visibility Range byte `0x5fb0ea`.
