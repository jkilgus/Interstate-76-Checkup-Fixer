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
