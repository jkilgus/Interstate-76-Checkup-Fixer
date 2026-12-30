# What's in the patched Nitro pack

Inventory of James's `nitro.zip` (146,716,960 bytes, files dated 2019-12-23). This is the
"known good" starting point the checkup compares against. Full file list with hashes:
[nitro-manifest.md](nitro-manifest.md).

## Top level

| Folder | What it is |
|---|---|
| `I76Nitro/` | the full Nitro game, 1,821 files. Shortcuts expect it at `C:\I76Nitro` |
| `Interstate76/` | only `I76.EXE`, `I76SHELL.DLL`, `I76PATCH.DLL`, `DLL\WINET.DLL`: patched I'76 Gold exes to drop on a base install |
| `nGlide/` | `nGlide210_setup.exe` installer, not installed |
| `A3D/` | `A3D.reg`, registers `C:\I76Nitro\DLL\a3d.dll` as the Aureal A3D COM object |

## Already patched (2019 community work)

- **Timing fix.** `nitpatch.dll` / `I76PATCH.DLL` hook QueryPerformanceCounter, timeGetTime and
  GetTickCount (Detours). That's the fast-CPU fix. Author unknown; looks like UCyborg's patch.
- **Exes hex-patched.** `nitro.exe` and `I76.EXE` import the patch DLLs and carry a DPI-aware
  manifest. No CD-check strings found, so probably no-CD too (not confirmed by running).
- **New networking.** `anet2.dll` plus `dll\WINETS2/WIPX2/WMODEM2/WSERIAL2.DLL` replace the
  1998 drivers. WINETS2 uses `miniupnpc.dll` for automatic router port forwarding.
  - `internet.lst` lists live community servers: battlezone1.com, bz911.net, play.interstate76.com
  - `servers.dat` still points at dead Activision servers (us1/us2.alink.activision.com, uk1.activision.co.uk)
- **Consolidated Map Pack** (2017, Lightfoot [FD]): `addon\` (428 files) and `Map Text Files\`.

## Not fixed yet

- **Graphics.** Only the stock 1998 renderers: `zdx5draw` (DirectX 5 D3D/DirectDraw), `zglide`
  (Glide 2, needs nGlide), `zredline`, `zpowervr`. No dgVoodoo2, cnc-ddraw or DXWnd.
  `VIDEOLOG.TXT` shows a failed D3D probe. Shortcuts: `nitro.exe -d3d | -gdi | -glide`, or none for software.
- **Palette bugs.** Menus (`nitshell.dll`) and cutscenes are 256-colour DirectDraw. On Windows 7+
  explorer and the compositor stomp the palette: garbled cutscenes, black home menu. The old
  workaround was a .bat that killed explorer.exe. A ddraw wrapper should make that unnecessary.
- **Music.** Still CD audio through mciSendCommand. No ogg tracks, no CD-audio emulator, so silence without a disc.
- **Hardcoded paths.** `C:\I76Nitro` in all four shortcuts and in `A3D.reg`.
- **Registry.** The game reads `HKLM\SOFTWARE\Activision`; the zip ships no .reg for it.
- **No widescreen / resolution hack**, no launcher. Obsolete extras kept: `splash\`, DirectX 5
  DSETUP, `dkupddll.dll` auto-updater (updater.activision.com).
