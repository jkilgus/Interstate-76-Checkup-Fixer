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

Status: built, **not play-tested**.

Not checked yet:

- whether fog distance follows the camera's far value or is fixed,
- limits on how many scenery objects and terrain vertices fit in a frame (the per-frame lists for
  vehicles hold 128 entries with no bounds check, and terrain uses signed 16-bit vertex indices),
- depth precision at long range.
