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

## Results

- [x] Intro scene renders in full colour, hardware accelerated, 4:3 with side bars
- [x] Main menu draws (was black before)
- [x] Menu survives minimise/restore 3 times
- [ ] Story cutscene
- [ ] A mission in 3D
- [ ] Real Alt+Tab
- [ ] One run closed by itself after about a minute (cause unknown)
- [ ] Fullscreen 4:3 variant (`FullScreenMode = true`) for actual play
