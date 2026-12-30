# The old Windows 7 recipe vs. what we do now

Summary (in our own words) of the 2013 r/Interstate76 guide "How to run I'76 on Windows 7,
and how to play online multiplayer" by u/sirgallium, which is how James used to play.

| Problem | 2013 recipe | Now |
|---|---|---|
| Hardware acceleration | dgVoodoo 1.50 Beta2 (Glide only), launch `-glide` | dgVoodoo2 2.87.8 covers DirectDraw/D3D too; `-d3d` works. nGlide 2.10 or dgVoodoo2's Glide for `-glide` |
| Cutscene colour inversion | .bat: `taskkill explorer`, run game, restart explorer | not needed: wrapper owns the palette |
| Fast clouds / weird physics | compat XP SP3 + admin, or 30 FPS patch, or NVIDIA "highest available" refresh | 2019 `nitpatch.dll` timing fix; verify, and add a frame cap if needed |
| Crash between missions | compat mode Windows 95 | **to test** |
| Stretched on widescreen | unsolved; wished for 1440x1080 native 4:3 | dgVoodoo2 `ScalingMode = stretched_ar`; try forcing 1440x1080 / 2880x2160 |
| Jaggy mountains | driver AA / AF forced on | dgVoodoo2 MSAA + anisotropic filtering settings |
| Online | Melee > Multi-Melee > Host/Join > Internet > add server `play.interstate76.com` | already in `internet.lst`; `servers.dat` still has dead Activision hosts |
| Looks better | lowest in-game brightness | check with the wrapper |
