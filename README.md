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
- [ ] Renderer: D3D mode is DirectX 5 and fails on modern Windows; Glide needs nGlide
- [ ] Music: still CD audio, so no disc means no funk. Needs tracks plus a CD-audio emulator
- [ ] `servers.dat` still points at dead Activision servers
- [ ] Hardcoded `C:\I76Nitro` in shortcuts and `A3D.reg`; missing `HKLM\SOFTWARE\Activision` keys
- [x] Terrain pop-in: detail-ring patch works, x4 play-tested and looks much better (x8 to try).
- [x] Vehicle and shadow pop-in: x4 patch play-tested, on par with the terrain ([docs/object-popin.md](docs/object-popin.md)).
- [x] View distance: x2 play-tested clean in Glide and hides the far pop-in. Going further ran into a 4,500 terrain vertex ceiling in the game (texture coordinates get overwritten); `tools/patch_nitro_vtx.py` lifts it, play-tested clean at 8x rings + 2x view ([docs/view-distance.md](docs/view-distance.md)).
      See [docs/terrain-popin.md](docs/terrain-popin.md)
- [x] Crash between missions: none in testing with dgVoodoo2
- [x] Native 4:3 at high res (2880x2160) with 8x MSAA / 16x anisotropic
- [~] Menu mouse cursor big and ~1 fps under dgVoodoo2 (fake fullscreen + cursor scale fix, needs a check)
- [x] Glide mode via dgVoodoo2's own Glide wrapper, menus and cutscenes fine (nGlide still needs the bat)
- [ ] Sound bug: last effect (hit / gun) loops ba-ba-bum while nothing else plays, stops on any new sound.
      Game uses DirectSound directly plus A3D through `dll\a3d.dll` (a3dx5). The A3D wrapper was never
      registered, so the game ran the broken DirectSound fallback. Registered per-user: no loop in the first test
- [~] Glide texture corruption ("tires in the sky"): root cause found in `zglide.dll` (textures spill into a
      second texture unit that is never switched on, and freed textures are never forgotten). Patch built and
      harness-tested, see [docs/glide-texture-bug.md](docs/glide-texture-bug.md). Needs a play test
- [ ] Frame rate: the 2019 patch caps it at 20 FPS on purpose. Plan in [docs/frame-rate.md](docs/frame-rate.md)
- [ ] Jefferson Sovereign: wheels poke through the trunk/fenders in Glide (depth precision or model?)
- [ ] Resolution and widescreen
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

## License

MIT, see [LICENSE](LICENSE). Interstate '76 itself is not included and belongs to its owners.
