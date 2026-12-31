# Internal resolution and widescreen

James, 2026-12-30: the big wins left are (1) widescreen for the driving view without stretching or cropping and (2) a real high internal resolution. Today the 3D is sharp only because dgVoodoo upscales the Glide output to 2880x2160; the game still draws a 640x480 picture, so the dashboard, HUD and everything 2D is a stretched 640x480 image.

## Where 640x480 is pinned (Glide path)

- The engine has a screen mode table at 0x4fc39c: 9 entries of 0x1c bytes (enabled flag, 0, 0, screen W, screen H, view W, view H): 1600x1200, 1280x1024, 1024x768, 800x600, 640x480, 640x480 with a 480x360 view, 320x200, 640x480 with a 320x200 view, 640x480 with a 320x240 view. The options menu has a "Screen Resolution" item with matching strings.
- Screen size globals: [0x6173a0] width, [0x6173a4] height, [0x6173a8] bit depth.
- Display start-up dispatcher 0x4929d0(type, ...): type 0 = 0x492a10, type 1 = 0x493440. Both set width 640 / height 480 on the device object ([dev+0], a 29-bit height bitfield at [dev+4], window rect at +0xc4, +0x6c/+0x70), clear the mode table and enable only the entry whose screen and view are both 640x480.
- Device request (the struct handed to zglide's FirstDevice through [0x60b6c8]): filled at 0x4928f0 (width at +0x40, height at +0x44, flags 0x300) and at 0x493750 (same, plus a frame descriptor with pitch 1280 bytes and clip rect 0,0,639,479).
- zglide.dll: `push 7` (GR_RESOLUTION_640x480) before grSstWinOpen at 0x10001d9a (file 0x119a). zglide has no other 640 or 480 constants; it works from the width and height the game passes.

Other 640/480 constants seen and not yet understood: 0x48adc6 / 0x48add0 and 0x492474 / 0x492482 (pick the 640x480 entry from an enumerated display mode list), 0x4880f3 (another renderer's start-up), 0x4939d1, and float 640/480/639/479 vertices at 0x491e9e-0x49210a (full-screen quads).

## tools/patch_nitro_res.py (experimental)

Rewrites the 17 constants above for 800x600, 1024x768, 1280x1024 or 1600x1200 and prints the zglide byte to set (0x08, 0x0C, 0x0D, 0x0E at file offset 0x119B). The launcher swaps in a zglide copy for the run; the installed zglide.dll is not edited.

First test: 1024x768 on the CLOCK5 build. Open questions it should answer: does the mission start, does the 3D view fill the screen, and what do the dashboard and HUD do (scale, or stay 640x480 in a corner).

## Widescreen plan

Glide only has fixed modes, all 4:3 or 5:4 except 856x480. Two routes: (a) 856x480 logical with dgVoodoo scaling the output, simple but leaves the 2D at 480 lines; (b) anamorphic: keep a high 4:3 logical mode, widen the projection so a 16:9 field of view is squeezed into it, and let dgVoodoo stretch the output to the full 16:9 screen. Geometry comes out right; 2D elements need their own correction. Route (b) depends on the resolution work, so it comes second.

## Test results, 2026-12-30

- RES1024 (17 edits): mission starts, screen globals read 1024x768, the game picks mode 3 (1-based, the 1024x768 entry), but the 3D picture was a 640x480 area in the top-left corner (1792x1346 of the 2880x2160 output, i.e. 640 x 2.8125).
- Cause: the per-frame LockDisplay wrapper 0x493990 builds the frame surface with height 480 and clip rectangle 0,0,639,479. RES1024B patches those three constants: the picture fills the whole frame, and the cockpit dashboard, HUD and the in-mission options menu draw crisp and laid out across the full 1024 width. James: "The dashboard looks very good." So the engine's 2D scales by itself once it knows the real size.
- Leftover in RES1024B: thin dark lines along the old 640x480 right and bottom edges. That is the game's own screen border, routine 0x491e70 (called from 0x430e27), which draws lines from float coordinates 640/480/639/479. RES1024C patches those 12 floats.
- RES1600 = the same 32 edits for 1600x1200 with zglide byte 0x0E. Untested at the time of writing.

## Results, 2026-12-30

- 1024x768 and 1600x1200 both work. Two more groups of constants were needed
  beyond the first 17 edits, and `patch_nitro_res.py` now has all 32:
  - the per-frame frame-buffer lock wrapper at 0x493990 builds the frame surface
    with height 480 and clip 0,0,639,479; left alone, the 3D sits in a 640x480
    corner of the bigger frame;
  - the screen border lines drawn by 0x491e70 use float 640/480/639/479; left
    alone, a thin black outline stays at the old picture size.
- The dashboard, HUD and the in-mission options menu scale by themselves
  (2D is laid out in 640x480 units and multiplied by width/640 and height/480:
  see 0x46e2d7, 0x4a02a8, 0x4a37f6).
- Played at 1600x1200 on a 4K screen: full frame, about 60 fps, clean exit.
  This is the highest entry in the game's mode table and the highest size Glide
  has a name for.
- The main menus are a separate DirectDraw 640x480 system and are unchanged.

## Widescreen (experimental): `tools/patch_nitro_wide.py`

Glide has no wide screen sizes worth using, and the game paints its 2D straight
into the Glide frame buffer (the lock wrapper 0x493990 is a real `grLfbLock`
every frame), so the game keeps a 4:3 frame and the wrapper stretches it:
dgVoodoo `[Glide] Resolution` = the screen's own size with
`ScalingMode = stretched_ar`. (Plain `stretched` hands scaling to the display
and made dgVoodoo switch a 4K TV to 2560x1600.)

How the engine's cameras work:

- Every camera is built by 0x469dd0(out, surface, fov, aspect, far, near):
  fov is clamped to 45..135 degrees, `tan(fov/2)` goes to camera+0x2c and the
  aspect number to camera+0x30. 0x469fb0 then sets
  `focal_x = (W/2) * zoom / tan(fov/2)` (camera+8) and
  `focal_y = -aspect * focal_x` (camera+0xc), and 0x46a0e0 copies the surface's
  clip rectangle to camera+0x1c..0x28 and derives the frustum planes from
  (edge - centre) / focal.
- The main view (0x434af0) asks for fov 90 degrees and
  aspect = (clip height * 4) / (clip width * 3): the engine corrects for
  non-square pixels by itself. The other cameras reuse the main camera's
  aspect and surface.
- A surface is 13 dwords: width, height (29-bit field), depth flag, sizes,
  data pointer at +0x14, clip rectangle at +0x1c..0x28. There is no pitch
  field: pitch = width.
- The rear-view mirror is rendered in software into its own small surface and
  blitted, which is why it looks chunky at any resolution.

First experiment (`--stretch-only`): multiply `tan(fov/2)` and the aspect of
every camera by K = screen aspect / (4/3) at 0x469ed3. The 3D came out right
(wider view, round wheels) but all 2D was K times too wide (tall thin
crosshair).

Current design (default mode): tell the game its screen is only LW pixels wide
inside the frame (1200 of 1600 for 16:9). The aspect formula above then gives
4/3 without any camera patch.

- Lock wrapper: the game gets a private LW x H buffer as its frame surface.
  On unlock, every pixel that is not the key colour 0xF81F is copied to the
  real frame buffer, MARGIN = (frame width - LW) / 2 columns to the right, and
  reset to the key. The HUD becomes a centred 4:3 block with square pixels.
- zglide.dll adds MARGIN to every X it hands to Glide. It already adds the
  snap bias 786432.0 (a multiple of 4096, which the hardware drops) to X and Y
  from one constant; the 11 X sites get their own constant 786432 + MARGIN.
- Frustum builder hook (0x46a169): cameras on the frame surface get clip
  x0 - MARGIN and x1 + MARGIN, so the 3D covers the whole frame.
- The screen border lines (0x491e70) are switched off.

Needs the clock patch's code cave (routines from 0x4c0740; source in
`tools/asm/nitro_wide.asm`), so apply it last.

Status 2026-12-30: played on a 4K TV. Display stays at 3840x2160, picture edge
to edge, no seams at the old screen edges, 57-60 fps, clean exit. One thing had
to be added after the first drive: zglide clips polygons itself, and its clip
rectangle started at x = 0.5, which left the left margin empty
(`tools/patch_zglide_screen.py` moves it). The in-car dashboard frames the same
as in the 640x480 game. Known leftovers: the floating-dash gauges are raw
1997-size bitmaps the game never scales, so they are small and, in widescreen,
a third too wide; 2D drawn at projected positions (target brackets) cannot
reach into the side margins.

Build it: `make_nitro_build.py nitro.exe LOD8-OBJ8-VIEW4-MEM-VTX2-TEX3-SCRUB2-CLOCK5-RES1600-WIDE169B`
and `patch_zglide_screen.py zglide.dll zglide.wide169b.dll 1600 1200 16 9`.

## Direct3D (`nitro.exe -d3d`, zdx5draw.dll): `tools/patch_nitro_res_d3d.py` (experimental)

Status 2026-12-31: the mode patch works (mission loads at 1600x1200 16 bit, 60 fps, no crash). The renderer's clip rectangle was still 640x480; with that fixed too, Direct3D at 1600x1200 was driven and confirmed good the same day.

Glide and Direct3D take different start-up routes in nitro.exe. Glide is start-up
type 1 (0x493440): zglide opens the screen. Direct3D is type 0 (0x492a10): nitro.exe
opens the screen itself through DirectDraw with code from the DirectX 5 "D3DApp"
sample (0x492e90), then hands the DirectDraw objects to zdx5draw's FirstDevice in the
request built at 0x4928f0. zdx5draw has no size of its own (and no LockDisplay
export; the 2D goes through nitro.exe's own DirectDraw lock at 0x488d60, which takes
its size from the locked surface).

That D3DApp code only knows 640x480:

| where | what |
| --- | --- |
| 0x48ae50, EnumDisplayModes callback | drops modes wider than 1024 or taller than 768, then keeps only modes found in a table |
| 0x4ffc28 (.data) | the table: 16 bit {640,480} {800,600}; at 0x4ffc40 the 8 bit one {640,480} for the menus |
| 0x48adc6 | after sorting the list, start-up mode = 640x480 16 bit (falls back to entry 0) |
| 0x492474 | "mode this driver can do" search, also 640x480 16 bit |

With only `patch_nitro_res.py`, the type 0 window, mode table and device request said
1600x1200 while the screen was opened at 640x480. First mission load: access violation
in the Direct3D layer (dgVoodoo's D3DImm.dll +0x3dfef), shown by the game as
"Unhandled Exception". The 640x480 build runs fine in Direct3D, with the pop-in and
60 FPS patches working.

`patch_nitro_res_d3d.py in.exe out.exe W H` (after `patch_nitro_res.py`, same size)
raises the two limits, swaps 800x600 for WxH in the 16 bit table and points both
searches at WxH. Build helper piece: `D3DRES` (e.g. `...-CLOCK5-RES1600-D3DRES`).
The DirectDraw layer must offer WxH in 16 bit. With dgVoodoo, add
`ExtraEnumeratedResolutions = 1600x1200` under `[DirectX]` to be sure; if the mode is
missing the game falls back to 640x480 and the mismatch is back.

First drive with the mode patch (2026-12-31): DirectDraw offered 1600x1200x16 and
640x480x16, the game picked 1600x1200, 60 fps, no crash. But the picture was only the
top left 640x480 of the 1600x1200 frame. Cause: zdx5draw.dll's two polygon clippers
(0x10001600 and 0x10001fa0) start from a hard-coded rectangle
{left 0, bottom 480.0, right 640.0, top 0} (floats at file 0xA25/0xA2C and
0x13C5/0x13CC). `tools/patch_zdx5draw_screen.py in.dll out.dll W H` writes a copy with
the right size; the launcher swaps the copy in for the run, like the zglide copies.

## Escape menu in widescreen: `patch_nitro_wide.py --menu` (build piece WIDE169C)

Status 2026-12-31: driven and confirmed ("escape looked good").

The in-mission Escape menu ("Spanner's Cafe" ticket) is a fixed 296x425 picture.
The menu code (draw at 0x49da00.., open at 0x49ca10) paints it with GDI into its own
surface (0x5fafcc, overlay 0x5fb000), centres it in the screen clip rectangle
(rectangle kept at 0x5faf9c/a0/a4/a8, also used for the mouse hit test at 0x49e50c)
and blits it 1:1 with 0x469680 inside its own lock/unlock. It never scales, so:

- at 1600x1200 it is small (stock 640x480: 46% of the width; 1600: 18%),
- in the widescreen build each game pixel is 2.4 x 1.8 screen pixels, so it is also
  1.33x too wide. Measured on a 4K screen: 711x765 against 1332x1912 in stock.

`--menu` replaces the menu's unlock call (0x49dc1f) with one that sets a flag; the
widescreen unlock hook then draws the menu rectangle from the private 2D buffer into
the frame scaled 2x across and 2*FW/LW down (2.667 for 16:9), centred, nearest
neighbour, and wipes the 1:1 copy. Taller panels are scaled down to fit the frame
height with the same shape. Result for 16:9: 592x1133 frame pixels = 1421x2039 on a
4K screen, shape 0.70 like stock. Checked in an emulator (geometry, registers, buffer
reset). Known gap: the mouse hit test still uses the unscaled rectangle (keyboard and
pad are unaffected). The 4:3 RES1600 build has no private buffer, so its menu is
still small; it needs its own scaled blit.
