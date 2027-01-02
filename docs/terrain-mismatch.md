# Drawn ground vs driven ground, and hills that morph at road cuts

Found 2027-01-01. James: the ground you see never quite matches the ground you drive on, very
obvious in the pothole areas of Ruins; and where a road cuts into a hill, the hill polygons change
shape and the texture slides as you drive up to them (40 to 50 feet away, repeatable).

Both come from how one ground cell, a square with four different corner heights, is turned into
a surface. Neither is level of detail (at LOD8 everything within about 70 cells of the camera is
already single cells) and neither is the missing depth buffer.

Corner names for one cell: A = (x, z), B = (x+1, z), C = (x+1, z+1), D = (x, z+1).

## 1. The drawn cell flips between two diagonals (DIAG)

The terrain walker `0x496a00` builds the corner list A, B, C, D for each leaf of the quadtree and
works out the planes of triangles ABC and ACD (cut A-C).

- If both face the camera and land in the same shade bucket, it sends the cell as ONE 4-sided
  polygon through the emit callback (`0x497490` textured, `0x4972d0` flat). The callback copies the
  list back to front: D, C, B, A. The near/far clipper (`0x46bae0`) keeps that order, and the
  renderers fan a polygon from its first vertex (`zglide.dll` `0x10002880` / `0x10002a80`), so the
  card draws DCB + DBA: **cut B-D**.
- Otherwise it sends the triangles one at a time, fanned from A: **cut A-C**.

Shade depends on distance and on each triangle's angle to the light, so a steep cell changes from
one cut to the other as you move. A ridge becomes a valley, the shading changes with it, and the
texture (mapped straight down from above) slides. Flat cells look the same either way, which is
why it only shows where roads cut into slopes and on broken ground. The software renderer fills
the 4-sided polygon without any diagonal, which is probably why nobody noticed in 1997.

Fix, one byte: file `0x96450` (VA `0x497050`) `lea eax,[esp+0xa0]` becomes `lea eax,[esp+0xa4]`.
The callback then gets B, C, D, A (the list is closed with a copy of A), emits A, D, C, B, and the
fan starts at A: always cut A-C, the same as the triangle path.

That holds only while the whole cell is on screen. `0x497490` cuts the polygon to the view first
(call at `0x497588`), and when a corner is lost the fan starts somewhere else, so near the screen
edges the cell could still flip while turning. With the CLOCK code space, `--diag` adds 104 bytes at
VA `0x4c0f20`: when the cutting changed a 4-sided polygon it returns "nothing left", and the walker then
sends the two triangles one at a time, as it does for other cells. Checked on mission `p01`: same
picture otherwise, no crash in a short keyboard drive. Not yet tied to a flicker seen in play.

## 2. The physics drives on a different surface (TRIPHYS)

`0x4953e0(x, z)` is the ground height everything uses (49 callers: wheels, objects, scrub,
cameras). It reads the four corner heights (`word & 0xfff`, table `0x5fb660`) and blends them
bilinearly, then multiplies by 0.1. That is a smooth saddle, not the two flat triangles on
screen. At the middle of a cell the two differ by `((hA + hC) - (hB + hD)) / 4`: nothing on flat
ground, a quarter of the step on a pothole or a road-cut edge. The game's own ground-normal
function `0x495040` already uses the two triangles cut A-C, so stock physics mixes both.

Fix: the blend at `0x4955f0` jumps to 84 bytes of new code at VA `0x4c0a40` (file `0xBFE40`, in
the code space the CLOCK patch adds) that returns the height of the A-C triangle under the point:

    fz > fx:   h = hA + fz*(hD - hA) + fx*(hC - hD)
    else:      h = hA + fx*(hB - hA) + fz*(hC - hB)

With DIAG the drawn cell and the driven cell are then the same two triangles.

## Tools

- `tools/patch_nitro_terrain.py in.exe out.exe [--diag] [--triphys]`; pieces `DIAG` and `TRIPHYS`
  in `make_nitro_build.py`.
- `tools/terrharness` (x86 .NET): maps a nitro.exe at 0x400000, fills in a made-up pothole map and
  calls the exe's own `0x4953e0` on 200,000 points. Stock builds match the bilinear blend to 1e-5
  and miss the triangles by up to a quarter step; TRIPHYS builds match the triangles to 1e-5.

## Status

Built on the MIRROR + WIDE169C build:
`nitro.lod8obj8view4memvtx2tex3scrub2mirrordiagclock5res1600wide169c.exe` (5feef634...) and
`...mirrordiagtriphysclock5res1600wide169c.exe` (57f5ac66...). Harness passes, both start to the
main menu. **Not play-tested yet.** Things to watch with TRIPHYS: the ride over rough ground may
feel a little sharper (creases where there was a curve), and it has not been tried in multiplayer
against unpatched players.

## The depth buffer

Built later as its own piece, ZBUF: see [depth-buffer.md](depth-buffer.md). The morphing itself has
nothing to do with depth.
