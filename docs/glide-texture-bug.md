# Glide "tires in the sky" texture corruption

**Symptom:** in `-glide` mode at high texture settings, after a few minutes the sky and ground
are drawn with the wrong textures (tires, fire). Esc clears it for a while. Lower texture
detail avoids it, a bigger emulated card only delays it, more terrain detail (the LOD4 build)
brings it on sooner. Seen for years, with nGlide and dgVoodoo2 alike.

**Status (2026-12-30):** root cause found, patch built (`tools/patch-zglide.ps1`), tested by
running the real DLL against a simulated 3dfx card (`tools/zgharness`). First play test on
2026-12-30: James played the LOD4 build well into a mission on the patched DLL with no tire sky
(before the patch LOD4 brought it on within minutes). One session so far.

The bug is in the game's own Glide renderer, `zglide.dll`
(132,608 bytes, SHA-256 `c3004f8c250a6f7b745791991aef4bd13214e188a6dd4307f632e449d8fe5cf7`).
It is not one bug but several in the same texture cache. Addresses below are for the DLL's
preferred base `0x10000000`.

## How the texture cache works

- The game keys every texture by the address of its pixel buffer (`gameTexture+8`).
- `zglide.dll` keeps a sorted table of up to 1024 entries (`[0x1001fd4c]`, 0x30 bytes each:
  TMU, key, LODs, aspect, format, converted data, **start address on the card**, width, height,
  last-used frame). Lookup is a binary search on the key (`fcn.10001850`).
- Texture memory on the card is handed out by a bump allocator (`[0x1001fd20]` = next free
  address) in `fcn.10001930`. Nothing is ever freed individually.
- When memory runs out, `fcn.10001320` tries, in order: move to the next texture unit (TMU);
  reuse the least recently used entry of the same width and height that was not used this
  frame; give up. On give up the caller sets a flag, leaves the previous texture bound, and
  `RefreshDisplay` throws the frame away and empties the whole cache before the next one.

## Cause 1 (the tire sky): spilling into a second texture unit

`FirstDevice` asks Glide how many TMUs the card has and stores it in `[0x1001fd40]`. dgVoodoo2
(as configured in the test copy) and a Voodoo 2 report **2**. When TMU 0 is full,
`fcn.10001320` bumps "current TMU" `[0x1001f750]` to 1 and starts allocating there.

But the renderer only ever sets up texture unit 0. `grTexCombine` is called once, in
`FirstDevice`, for TMU 0 with "local" combine, and nothing ever routes TMU 1 to the screen.
So every texture that lands on TMU 1 is uploaded and "bound" there, and the triangles are then
drawn with **whatever was last bound on TMU 0**: the tires, the fire.

It gets worse because `[0x1001f750]` is used both as "TMU of the texture just bound" and "TMU
to allocate from". After drawing a TMU 0 texture, the next new texture is uploaded to TMU 0 at
TMU 1's allocation address, on top of textures that are still in use.

This matches every observation: it starts when the first unit fills up (so more memory or
lower detail delays it and LOD4 hastens it), it is the same under nGlide, and Esc clears it
because the device is rebuilt and the cache starts empty.

## Cause 2: the renderer never forgets a freed texture

The game keeps its textures in a fixed-size private heap (6 MB on machines with 64 MB RAM or
more, `HeapCreate` at `nitro.exe` texture init). When a texture's reference count reaches zero
the game asks the renderer `SetState(11, key)` ("do you hold this one?"), and when the heap is
full it frees the oldest unused texture and tells the renderer `SetState(12, key)` ("forget
it"). The freed buffer address is then reused for a different texture.

The Direct3D renderer (`zdx5draw.dll`) implements states 11 and 12. `zglide.dll`'s `SetState`
(`0x10002dd0`) only handles 2 to 10 and ignores the rest. So after the game recycles a buffer
address, `zglide.dll` finds the old entry under that key and draws the **old image for the new
texture**. This is why D3D mode never had the problem.

## Smaller bugs in the same code

3. **2 MB boundary.** A Voodoo texture may not cross a 2 MB boundary. On a crossing the
   allocator always jumped to `0x200000` (right only for the first crossing; later ones sent it
   back on top of live textures), did not redo the end-of-memory check, and the entry kept the
   address from before the jump (`mov [esi+1Ch], ecx` happens earlier), so that one texture was
   read from the wrong place even on the first crossing.
4. **UpdateTexture** (`0x10003460`, used for the HUD textures): when the size changes it removes
   the entry, zeroes it, then increments the count again (`inc edx` at `0x100034f5`). That
   leaves a dead zero-key entry inside the sorted table and breaks the binary search.
5. **Table full.** With all 1024 entries used, `fcn.10001850` simply returned without binding
   anything and without asking for a flush: wrong texture, permanently.
6. **Give-up path freezes the picture.** `RefreshDisplay` (`0x10002ec0`) drops the frame,
   flushes, and if the very next frame also runs out it shows nothing for 21 frames, flushes,
   and repeats. If one frame needs more texture memory than the card has, the screen never
   updates again.

## The patch

`tools/patch-zglide.ps1 -In zglide.orig.dll -Out zglide.patched.dll` (PowerShell 5.1, checks
the input hash and every byte it replaces, never touches the original). The DLL is relocated
at run time, so new code is position independent and the relocation table is edited where
absolute addresses were added or removed.

| Fix | Where | What |
|---|---|---|
| `one-tmu` | `FirstDevice`, RVA `0x1d7e` | store TMU count 1, whatever the card says. The single-unit path is the one that works. |
| `free` | `SetState`, RVA `0x2dd7` + new code at RVA `0x17b7c` | implement state 11 (return 1 if the key is cached) and state 12 (remove the entry, reusing UpdateTexture's removal code) |
| `boundary` | `fcn.10001930`, RVA `0x1a95` | jump to the *next* 2 MB boundary, recompute the end address, store the new address in the entry |
| `count` | `UpdateTexture`, RVA `0x34f5` | drop the stray `inc edx` |
| `table-full` | `fcn.10001850`, RVA `0x189f`, `0x1901` | when the table is full take the out-of-memory path (reuse or flush) |
| `flush-now` | `fcn.10001850`, RVA `0x18f3` + new code at RVA `0x17bd0` | when nothing can be reused, empty the cache on the spot and load the texture, instead of dropping the frame. Glide draws each triangle as it is sent, so textures of triangles already drawn are no longer needed. |

New code goes in the 132 zero bytes after the end of `.text` (VirtualSize `0x16B7C` to
`0x16C00`). `-Skip name,name` leaves fixes out, for testing.

Patched file SHA-256: `3ee88445b612b37f30a6434bdc0ea38cb82465fa40a7bdf473119143f4671e89`.

The first patch (boundary only, old `tools/patch_zglide.py`, SHA-256 `5e3079e1...028f0`) is
superseded. It fixed part of bug 3 only, which is why it bought about a minute.

Known and left alone: the largest LOD is computed from the width only, so a texture taller than
wide would be wrong (none seen); entries dropped by state 12 leave their card memory unused
until the next flush.

## Test harness

`tools/zgharness` is a 32-bit .NET program that loads the real `zglide.dll`, points its 39
Glide imports at a simulated card (texture memory per TMU, download, bind, buffer swap), calls
`FirstDevice` with the settings `nitro.exe` uses, and then plays "missions": a set of
always-visible textures, a sliding window of world textures, bursts of effects, and a HUD
texture rewritten through `UpdateTexture`. The game side is modelled the way `nitro.exe` does
it: a fixed pool of buffers that get reused, with the state 11/12 calls. After every texture
request it checks that the memory bound on TMU 0 (the only unit that reaches the screen) holds
that texture's pixels. `-reloc` forces Windows to relocate the DLL.

```
dotnet build tools/zgharness -c Release
zgharness <zglide.dll> <any glide2x.dll> [tmus] [tmuKB] [frames] [seed] [pool] [window] [-reloc] [-v]
zgharness probe <folder with dgVoodoo Glide2x.dll and dgVoodoo.conf>
```

Results (wrong = texture requests that would show the wrong image on screen):

| Scenario | original | first patch | new patch |
|---|---|---|---|
| 2 TMU x 4 MB, game never frees (pure spill) | wrong | wrong | pass |
| 2 TMU x 4 MB, game heap recycles | wrong | wrong | pass |
| 2 TMU x 16 MB, 30,000 frames | wrong | wrong | pass |
| 2 TMU x 4 MB, heavy load (frame needs more than 4 MB) | wrong + frozen 80% | wrong + frozen 90% | pass, no dropped frame |
| 2 TMU x 16 MB / 64 MB, heavy load | wrong | wrong | pass |
| 1 TMU x 64 MB, game never frees (table fills) | wrong | wrong | pass |
| 1 TMU x 2 MB (smallest card, settings only) | right picture, frozen 94% | same | pass, no dropped frame |
| 1 TMU x 4, 16, 64 MB (settings only) | wrong | wrong | pass |

Leaving one fix out at a time makes the matching scenario fail again (`one-tmu`: wrong from the
frame TMU 0 fills; `free`: wrong from the first reused buffer; `table-full`: wrong once 1024
entries are used), so each fix is doing its job.

The harness proves the DLL's logic. What it cannot show is how often the real game recycles
buffer addresses, or how dgVoodoo2 copes with a cache flush in the middle of a frame. That
needs a play test.

## dgVoodoo2 settings

Settings alone do not fix it with the original DLL:

- `NumberOfTMUs = 1` removes cause 1, but then a full card means dropped frames and freezes
  (bug 6), any size above 2 MB hits the boundary bug, and cause 2 is untouched.
- A huge `MemorySizeOfTMU` only delays the spill and makes the boundary bug certain.

With the patched DLL the settings no longer matter for correctness, only for how often the
cache is flushed and re-uploaded. The test copy now runs `MemorySizeOfTMU = 16384` (was 4096).
dgVoodoo2 2.87.8 reports up to 64 MB per TMU (`65536`); its control panel offers that only
with `VideoCard = other_greater`.

## Watching it live

`tools/zgwatch` reads a running `nitro.exe` (read only). Three modes:

```
dotnet build tools/zgwatch -c Release
zgwatch [logdir] [--once] [--interval ms]    cache state every 5 seconds, plus events
zgwatch [logdir] --dump                      one pass over every cached texture
zgwatch [logdir] --trace                     what the game asks the renderer to draw, per second
```

- Default: logs the state of the cache every 5 seconds, plus events (duplicate key, overlap,
  table full). Its "ghost" count is not a fault count: only about 60 of the cached textures
  are in the game's named texture cache (64x64 `*.vqm`). The rest, about 260 in a mission, are
  unnamed textures in another game heap, and they show up as ghosts.
- `--dump`: for each cache entry, checks that the game's 8-bit pixels at that address still
  map consistently onto the 16-bit copy the renderer uploaded. A mismatch means the renderer
  holds an old picture for that address.
- `--trace`: samples the renderer about 2000 times a second and logs, each second, the share of
  each colour-combine mode (`[0x1001fd2c]`, one per polygon type) and of each bound texture
  (`[0x1001ee60]`), and every 2 seconds runs the `--dump` check on the whole cache.

### What the checks found on 2026-12-30 (patched DLL, 64 MB TMU)

- A dump during a long-view mission: 326 cached textures, all 326 matched the game's pixels.
- The tracer ran through 19 game sessions (about 10:45 AM to 12:37 PM). Two mismatches:
  - A 256x128 texture bound for under a second at mission start, then freed by the game and
    its memory reused. The renderer kept the old copy for a minute, until the next menu flush.
    It did not show among the bound textures again. This is the remaining hole: unnamed
    textures are never reported to the renderer when freed (state 11/12 only cover the named
    cache), so if the game put a new texture of the same size at that exact address the old
    picture would be drawn. Not seen happening. The original DLL has the same hole.
  - A 256x64 texture that differed in one check and matched 2 seconds later: the game was
    repainting it between two `UpdateTexture` calls.
- Flat or smeared ground at long view distance and LOD is a different bug, in `nitro.exe`
  itself (the terrain point buffer overflows), not in the renderer. See
  `tools/patch_nitro_vtx.py`.
- The game never turns on the renderer's depth buffer: both `FirstDevice` call sites in
  `nitro.exe` (0x4929c1, 0x49383f) pass device flags 0x300, so the depth block at 0x10001dea
  (flag bit 0) and the fog block at 0x10001e1d (bit 1) are skipped. Glide mode draws in the
  game's own sorted polygon order.
