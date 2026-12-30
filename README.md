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

None of this is verified yet. It's the hit list to research and test, one by one.

- [ ] Find the install (GOG, Steam, CD) and tell I'76 apart from Nitro Pack
- [ ] Renderer: Glide / Direct3D paths on modern GPUs (dgVoodoo2 or nGlide wrappers)
- [ ] Music: the soundtrack plays as CD audio, so no disc means no funk
- [ ] Resolution and widescreen, plus FMV cutscenes
- [ ] Frame rate cap, since the old engine timing goes nuts on fast CPUs
- [ ] Windows compatibility shims and DEP / run-as settings
- [ ] Joystick, wheel and modern gamepad input
- [ ] Multiplayer: DirectPlay is an optional feature on Windows 10 and 11
- [ ] Saves and settings living under Program Files (VirtualStore)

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
