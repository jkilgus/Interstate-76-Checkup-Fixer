# dgVoodoo2 setup (first working config)

Tested 2026-12-29 on James's PC (Windows, 4K screen) with the unpacked Nitro pack,
explorer.exe left running, no explorer-kill bat, no compatibility flags.

- dgVoodoo2 **2.87.8**, official release from dege.freeweb.hu
- Copy the x86 `DDraw.dll` and `D3DImm.dll` next to `nitro.exe`, plus `dgVoodoo.conf`
- Launch `nitro.exe -d3d`

`dgVoodoo.conf` is the stock file with these changes:

| Setting | Value | Why |
|---|---|---|
| `FullScreenMode` | `false` | windowed, so it can be screenshotted and alt-tabbed |
| `ScalingMode` | `stretched_ar` | keeps 4:3, black bars at the sides |
| `CenterAppWindow` | `true` | |
| `CaptureMouse` | `false` | |
| watermarks (both) | off | |

## Play-tested config (fullscreen)

James played this one on 2026-12-29: fullscreen, 3D forced to **2880x2160** (4:3 at 4K height),
**8x MSAA**, **16x anisotropic**, `ScalingMode = stretched_ar`, in-game 1024x768 or 1600x1200.
Windowed mode stretches forced resolutions to widescreen, so play fullscreen.

## Results

- [x] Intro scene and main menu render in full colour, 4:3 with side bars, no explorer bat
- [x] Alt+Tab several times, menu and mission
- [x] Story cutscenes look right
- [x] HUD and dash fine, clouds and physics at normal speed (2019 timing fix holds)
- [x] Two scenarios back to back, no crash between missions
- [ ] Mouse cursor on the main menu updates at about 1 fps
- [ ] Terrain pop-in still there (engine LOD, not the wrapper)
