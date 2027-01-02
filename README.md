# Interstate '76 Checkup

A small Windows program you run on an installed copy of **Interstate '76** (and the
**Nitro Pack**). It checks the install for the stuff that breaks the game on modern
Windows, shows every item as OK or NEEDS FIXING, and fixes what you tick, with a
backup and an Undo button.

Same idea, same build setup as the
[Tribes: Vengeance Checkup](https://github.com/jkilgus/Tribes-Vengeance-Client-Checkup-Fixer).

> **Status:** just getting started. Nothing to download yet.

## Plan

- Plain WinForms `.exe` on .NET Framework 4.8 (built into Windows 10 and 11). No scripts.
- Starts without admin rights and only asks for admin when a ticked fix has to write
  into a protected folder.
- Works on the GOG and Steam releases and on old CD installs.
- Never ships game files. It only fixes the copy you already own.

## What to look into

Starting point is the patched Nitro pack, see [docs/nitro-inventory.md](docs/nitro-inventory.md).

- [x] Timing fix for fast CPUs (already in the pack: `nitpatch.dll`)
- [x] Modern multiplayer networking with UPnP (already in the pack: `anet2.dll`)
- [x] Palette bugs: garbled cutscenes and black home menu, the old "kill explorer.exe" bat.
      dgVoodoo2 fixes the menu and intro, see [docs/dgvoodoo-setup.md](docs/dgvoodoo-setup.md)
- [x] Renderer: both work through dgVoodoo2. Glide is the main path; Direct3D (`-d3d`) runs too, at a real
      1600x1200 since 2026-12-31 ([docs/resolution.md](docs/resolution.md))
- [ ] Music: still CD audio, so no disc means no funk. Plan: the MP3 player from the community Ultimate Patch
      ([docs/community-patches.md](docs/community-patches.md))
- [ ] `servers.dat` still points at dead Activision servers
- [ ] Hardcoded `C:\I76Nitro` in shortcuts and `A3D.reg`; missing `HKLM\SOFTWARE\Activision` keys
- [x] Terrain pop-in: detail-ring patch works, x8 play-tested.
- [x] Vehicle and shadow pop-in: x4 patch play-tested, on par with the terrain ([docs/object-popin.md](docs/object-popin.md)).
- [x] View distance: x2 play-tested clean in Glide and hides the far pop-in. Going further ran into a 4,500 terrain vertex ceiling in the game (texture coordinates get overwritten); `tools/patch_nitro_vtx.py` lifts it, play-tested clean at 8x rings + 2x view ([docs/view-distance.md](docs/view-distance.md)).
      See [docs/terrain-popin.md](docs/terrain-popin.md)
- [x] Crash between missions: none in testing with dgVoodoo2
- [x] Native 4:3 at high res (2880x2160) with 8x MSAA / 16x anisotropic
- [~] Menu mouse cursor big and ~1 fps under dgVoodoo2 (fake fullscreen + cursor scale fix, needs a check)
- [x] Glide mode via dgVoodoo2's own Glide wrapper, menus and cutscenes fine (nGlide still needs the bat)
- [~] Sound bug: last effect (hit / gun) loops ba-ba-bum while nothing else plays, stops on any new sound.
      Came back once on 2026-12-31: tire-slide noise kept looping after Esc was pressed mid-slide. Open.
      Game uses DirectSound directly plus A3D through `dll\a3d.dll` (a3dx5). The A3D wrapper was never
      registered, so the game ran the broken DirectSound fallback. Registered per-user: no loop in the first test
- [~] Glide texture corruption ("tires in the sky"): root cause found in `zglide.dll` (textures spill into a
      second texture unit that is never switched on, and freed textures are never forgotten). Patch built and
      harness-tested, see [docs/glide-texture-bug.md](docs/glide-texture-bug.md). Needs a play test
- [x] Frame rate: 60 FPS play-tested, game speed taken off the frame rate ([docs/frame-rate.md](docs/frame-rate.md))
- [ ] Jefferson Sovereign: wheels poke through the trunk/fenders in Glide (depth precision or model?)
- [x] Resolution and widescreen: real 1600x1200 inside (dashboard and HUD sharp), true 16:9 with the HUD kept in
      shape, Escape menu scaled to match; play-tested ([docs/resolution.md](docs/resolution.md))
- [x] Community kit: one zip, patches a copy of the player's own Nitro folder ([kit/](kit/README.md))
- [x] Settings file for the detail distances ([docs/settings.md](docs/settings.md))
- [~] Rear-view mirror: stopped cars missing, short range. Patch built, waiting on a drive ([docs/mirror.md](docs/mirror.md))
- [x] Things showing through hills: the game never turned its depth buffer on. Patched and played ([docs/depth-buffer.md](docs/depth-buffer.md))
- [x] Hills and road cuts changing shape as you drive, dirt coming through roads, potholes you don't see: patched, play-tested on Taurus's first mission and Ruins ([docs/terrain-mismatch.md](docs/terrain-mismatch.md))
- [x] Steering hand stuck at 60 FPS, roads folding differently as you pass, blurry red dirt, 48 ms hitches, vsync: patched, play-tested in 16:9 ([docs/settings.md](docs/settings.md))
- [x] Things that still ran per frame at 60 to 90 FPS: taking off at edges, computer drivers, bullet streaks; roads showing through buildings, building shadows coming and going (each `tools/patch_nitro_*.py` says what it does). Single player only so far, not tested online
- [ ] Joystick, wheel and modern gamepad input
- [ ] Find the install (GOG, Steam, CD, this pack) and tell I'76 apart from Nitro

## Building

Same as the Tribes tool. On Windows, `build.bat` with the C# compiler that ships in
Windows (keep the code C# 5). On Linux or macOS, `tools/build.ps1` under PowerShell 7
against the .NET Framework 4.8 reference assemblies. Both land here as the code does.

## Layout

| Path | What it is |
|---|---|
| `src/` | the program |
| `tools/` | release build and helpers |
| `test/` | tests that run under Mono on Linux |

## Credits and related projects

This is a community effort; other people's work on the game made ours faster and better.

- **[I76-Symbol-Research](https://github.com/InterstateSeventyFix/I76-Symbol-Research)** by
  Interstate SeventyFix: the original developers' names for about 1,600 functions and 800
  variables, matched from the February 1997 alpha builds to the Gold Edition exe. Our
  reference for finding our way around the engine ([docs/community-patches.md](docs/community-patches.md)).
- **Interstate '76 Ultimate Patch** by Andy (codingandy.com): the two rear-view mirror fixes
  were ported from it, and its music player is the plan for Nitro's CD music.
- **[i76-everywhere](https://github.com/therealjkvalentine/i76-everywhere)** by James
  Valentine: mirror distance and terrain fixes the Ultimate Patch builds on.
- **The 2019 Nitro patch** by UCyborg (timing fix, `nitpatch.dll`) with netcode by Shane:
  the starting point for everything here.
- **[dgVoodoo2](https://github.com/dege-diosg/dgVoodoo2)** by Dege and
  **[cnc-ddraw](https://github.com/FunkyFr3sh/cnc-ddraw)** by FunkyFr3sh: the wrappers that
  put Glide, Direct3D and the menus on a modern PC.
- Testing and direction: Chompo. Reverse engineering and code: Claude (Anthropic's AI).

## License

MIT, see [LICENSE](LICENSE). Interstate '76 itself is not included and belongs to its owners.
