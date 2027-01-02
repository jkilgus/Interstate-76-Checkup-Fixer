# Community tools, file formats and other people's I'76 code (survey of 2027-01-02)

James asked for a look at the I'76 Terrarium resource page
(<https://route380.stars.ne.jp/i76/resource_i76/index.html>, by DIVER in Japan) and a wider
search for patches, decompilation, symbol work and format docs, so we stop reinventing what
others already found. Nothing from these projects is copied into this repo. This page says
what exists, whether it is for the base game or Nitro, and what it means for our work.
[community-patches.md](community-patches.md) covers the Ultimate Patch and the symbol table.

The route380 files were downloaded on James's PC into `tribes-claude\i76-research\route380\`
(53 files, 17.4 MB, `MANIFEST.txt` has URLs and SHA-256) and unpacked, without running
anything, into `route380-unpacked\` (`SUMMARY.txt`, `BINARIES.txt`, text pulled from the
.doc/.xls files, the HME workbook's VBA modules as plain text).

## From route380 (DIVER's I'76 Terrarium)

| item | for | what it is |
| --- | --- | --- |
| `I76edit.zip` | base | Activision's own multiplayer mission builder, `I76edit.exe` 1997, + `Builder.doc` |
| `NITRO.ZIP` | Nitro / Gold / Arsenal | the same editor updated, `arsedit.exe` 1998, + full "editor guide.doc", `objects.xls`, `mission info.xls` |
| `i76palette.zip` | both | 23 blank-world palette projects (`.I76`, about 12.5 MB each, T01-T17, P01-P05, M15); the editor starts every map from one |
| `i76_hme_v20260321.zip` | both | "eXcel HeightMap Editor", an Excel/VBA workbook (about 12,000 lines of macros) that reads and writes every map format, converts classic maps to Nitro, and rebuilds an editable `.I76` from a finished map |
| `i76mp_v015.zip` | both | `i76map_print.exe` (2026, 64-bit, Rust/egui, MIT or Apache-2.0, no source): drop a mission on it, get a height-map picture |
| `i76cab4.zip`, `asset.zip` | both | the object "asset bible" (every object class and ID, with pictures), plus the original 1998 one |
| `patch_obj76.zip` | base | two fixed `.pak` textures (Texas billboard, intersection) |
| `patch_8bit_roads.zip` | Nitro / Gold | unfinished: 8-bit road textures so roads take the level palette (icy roads look icy); intersections stay 16-bit |
| 38 map zips | both | fan race/combat/story maps, including `ruins.zip` (the Ruins we test on, `b01ruins.rac` + `.ter`) and `nr380.zip` (78 zones) |

### The editors are 32-bit, not 16-bit

Both `I76edit.exe` and `arsedit.exe` are plain PE32 i386 GUI programs that import only
Windows system DLLs (no VB runtime, MFC, VBX or OCX), so they load on 64-bit Windows 10.
Two things can still stop them:

1. Both check the colour depth at start: "The I-76 Editor requires a 16-bit color palette."
   They refuse only when Windows reports fewer than 16 bits of colour (256-colour modes, or
   the compatibility option "Reduced color mode: 8-bit"). On a normal 32-bit desktop both
   start fine (opened on James's PC 2027-01-02). The message is easy to misread as "needs
   16-bit Windows".
2. Both shell out to `fsmcomp`, the AI/mission-script compiler, for "Choose FSM to compile".
   It is not in any route380 download or in nitro.zip. Only scripted missions need it; plain
   multiplayer maps (race, combat) do not.

Either could be the wall James hit years ago. Workflow from the docs: palette `.I76` ->
editor (elevation, terrain paint, surface, roads, objects, spawns/checkpoints, world
settings) -> Render -> Export -> mission (`.LVL` classic, `.MSN`/`.RAC`/`.CBT` Nitro) +
`.TER`. Nitro installs the mission into both `miss8` and `miss16` and the `.ter` into
`addon`. The editor makes the `.TER` itself; no separate converter is needed.

## File formats (from the HME macros, checked against Nitro's own files)

- **World** = up to 80 x 80 zones, each 640 m square, 128 x 128 cells of 5 m.
- **`.TER`**: no header. Zones one after another, 32,768 bytes each (128 x 128 little-endian
  16-bit words, rows south to north). Low 12 bits = height (0..4094), high 4 bits = surface
  type. Checked here: every `.ter` in nitro.zip is a multiple of 32,768; `addon/B01.TER` =
  23 zones, heights 0..1454, surface codes 0-9, 12, 14, 15. This is the same word our terrain
  patches read in nitro.exe (table `0x5fb660`, `word & 0xfff`, see
  `docs/terrain-mismatch.md` on the terrain-mismatch branch), so the top 4 bits there are the surface type.
- **Missions** (`.LVL .MSN .RAC .CBT .CFX`): tagged chunks, file starts `BWD2`, each chunk a
  4-character tag + 32-bit length: `REV`, `WDEF`/`WREV`, `WRLD` (map name, palette, luma,
  tables, objectives, sky, scrounge, surface, level map, horizon `.HZD` on Nitro, time of
  day), `TREV` + `ZMAP` (80 x 80 bytes, zone index into the `.TER` or 255 for none, stored
  bottom-up), road layer `RDEF`, object layers `OREV`/`ODEF`/`LDEF`, `AREV`, each closed by
  `EXIT`. `WREV` is 8 on the base game and 9 on Nitro; the extra `.HZD` name is why Nitro
  offsets sit 13 bytes later. (Open76 says Nitro missions are "a different format"; this is
  most of the difference.)
- **`.I76`** (editor project): height layers 1-3 (combined incl. roads, hand-painted,
  generated mountains) and surface layers 1-2; mountain caps cannot be recovered from a `.TER`.
- Surface physics values (friction, rolling resistance, roughness, damage per second) and
  object class IDs are all in the HME macros.

**Lead for the cliff-physics work** (`docs/cliff-physics.md` on the terrain-mismatch branch): DIVER warns that
terrain in zones below a diagonal line across the ZMAP (drawn red in HME) behaves oddly,
slopes "wall grab" and cars climb when going downhill (his `ncrossing` map demonstrates it).
That sounds like the grab and suck-up we saw; worth testing whether our wall cases sit in
those zones.

## Other projects found on the web

| project | for | what it is | use to us |
| --- | --- | --- | --- |
| [Open76](https://github.com/r1sc/Open76) (fork [rob518183/Open76](https://github.com/rob518183/Open76)) | base | Unity re-implementation, GPL-3.0. Reads ZFS (compressed too), levels, terrain, cars; runs mission scripts partly; `i76dasm` mission-script disassembler. Nitro missions not supported | readable C# parsers for every format; the script VM names line up with nitro.exe's "FSM ..." error strings |
| I26 by vahokif ([wiki](https://github.com/vahokif/I26/wiki), [GOG thread](https://www.gog.com/forum/interstate_series/interstate_76_reimplemented)) | base data | Godot re-implementation announced 2026-10-07: campaign + multiplayer + co-op, modern/1997 look toggle (F12), **3D map editor**, 3D garage. Release 0.1.0 binaries; author says source "soon" | a modern map editor may already exist; pass to the map thread |
| SR static recompile by teepean ([GOG thread](https://www.gog.com/forum/interstate_series/i76_recompiled), github teepean/SR branch `I76_64bit`) | base | i76.exe statically recompiled to native 64-bit Linux with its own Voodoo/Glide code; campaign completable, multiplayer broken | the recompiled code is a readable version of the base exe; could not open the repo from here (GitHub blocks the fetcher) |
| InterstateSeventyFix ([symbol research](https://github.com/InterstateSeventyFix/I76-Symbol-Research)) | base Gold 1.2 | developers' names for ~2,400 functions/variables; per Crossgen116 also "a reassemblable disassembly of i76.exe" with high frame rates and aspect fix (not public) | already credited; the disassembly would be worth asking about |
| Crossgen116 "Gold Unofficial Patch" ([GOG thread](https://www.gog.com/forum/interstate_series/patch_for_i76_to_run_on_windows_1011)) | base Gold | UCyborg + Shane patches, cnc-ddraw, random poems on C, optional music + volume slider, Trip vehicle editing tool, 8 extra Melee vehicles | same ground as the Ultimate Patch |
| i76-everywhere (James Valentine, MIT, github therealjkvalentine/i76-everywhere) | base | 120 fps claim, 2.3 km draw distance, widescreen, controller and wheel layouts, Steam Deck/Mac | its terrain "ground vanish" fix is the one we still want; its controller layouts are a cross-check for our binding app |
| UCyborg AiO patch ([VOGONS](https://vogons.org/viewtopic.php?p=774356)) | both | memory/stability fixes, 20 FPS limiter, music fixes, mirror every frame, GDI windowed, manifests | already the base of our nitpatch.dll |
| Shane Peelar netcode ([project page](https://inbetweennames.net/projects/interstate76anet/), [history](https://inbetweennames.net/blog/2021-05-04-interstate-76-reverse-engineering-efforts-the-story-so-far/)) | Nitro: new anet2.dll/winets2.dll with UPnP; base: DLL patch | Nitro uses ANet2, whose source Dan Kegel released (kegel.com/anet); page also offers OllyDbg .udd files and data-structure notes | relevant to the netcode thread (NETRATE): the network layer has public source |
| That Tony (2016-17) | base | first reverse-engineering of models, terrain, mission state machine; `i76_exporter` / `i76_converter` (DIVER used the converter for textures) | his blog no longer shows the I'76 posts; Open76 carries his format work |
| ZFS archive tools | both | Battlezone ZFS Specialist, UNZFS, Dragon UnPACKer, Game Extractor open I'76 archives (Battlezone 98 grew out of this engine) | extraction without writing our own |
| DxWnd "RReady" builds ([VOGONS](https://www.vogons.org/viewtopic.php?p=1412500)) | both | 2026 DxWnd builds tested on I'76 and Nitro; reports of AI wheel jitter and wandering cars on some systems | another wrapper to compare if a player has trouble |
| [PCGamingWiki](https://www.pcgamingwiki.com/wiki/Interstate_%2776) | both | Unofficial Nitro Patch IV, NITRO.EXE 30 FPS patch, palette fix, mission 13 crash fix, force-feedback folder rename | checklist of known issues |

## What the code of three of them holds (read 2027-01-02, clones on James's PC)

Shallow clones in `tribes-claude\i76-research\repos\` with `REPORT.txt` and
`i76-everywhere-notes.txt` (the ground-fix code and addresses verbatim). Nothing built or run.

### i76-everywhere (therealjkvalentine/i76-everywhere, MIT, 8f842e7 of 2026-11-05)

A large fix project doing the same kind of work as ours, and it **already supports Nitro**.
A proxy `Strlkup.dll` patches `i76.exe` or `nitro.exe` in memory before the game starts,
behind about 100 opt-in `I76_*` switches set by launcher presets. Each patch compares the
expected bytes first and refuses on a mismatch.

- **Gold-to-Nitro address map**: `music-fix/sites_nitro.h`, 736 rows with signature bytes.
  Together with the symbol table this turns the developers' Gold names into Nitro
  addresses. Their Nitro map agrees with ours where we overlap: terrain height query Gold
  `0x493550` = Nitro `0x4953e0` (our TRIPHYS target), main camera `0x4c2730` = `0x4f36c8`.
- **Which Nitro they recognise**: PE stamp `0x351c24ce` and .text CRC32 `0xaedfe1bc` over
  `0xbf295` bytes (GOG nitro.exe, 1,070,080 bytes). Our baseline (nitro.zip, with the 2019
  patch) has the same stamp but .text `0xbf2f5` bytes and a different CRC, 1,071,104 bytes,
  so their proxy would fall back to its Gold path and its byte checks would refuse. The
  individual sites are still good leads: checked here, the terrain setup call at Nitro
  `0x495aee` is `e8 9d 1e 00 00` -> `0x497990` in our exe, exactly the site they patch.
- **Camera under the ground** (`I76_CAM_GROUND_FIX`): the terrain setup (Gold `0x4929b0`)
  gives up when the eye is less than 0.01 m above the ground, and the whole frame shows sky.
  Their wrapper on the call at Gold `0x490b1e` (Nitro `0x495aee`) lifts the camera to 0.05 m
  above the ground for that one call and puts it back. Measured: zero sky frames with the
  camera held 3 m under ground.
- **Ground vanishing for one frame in the cockpit** (`I76_TERRAIN_HULL_FIX`): the setup
  builds the view's ground footprint as a convex hull of the eye and four far corners; in
  some poses the gift wrap drops the eye and all near terrain is culled. Their fix rebuilds
  the hull with a monotone chain in doubles and rewrites the planes in the exe's format.
  Measured 16 losses in 5 runs -> 0 in 5. This is the "ground vanish" fix the Ultimate
  Patch relies on.
- **Terrain geomorph** (`I76_TERRAIN_MORPH`, `terrainmorph.c`): blends a newly split vertex
  from its parents' mean to its true height, drawn only. Their notes also say the physics
  height query is bilinear and never sees the drawn mesh: the drawn-vs-driven split we found.
- Also: fixed sim step, render interpolation, collision windows, AI gains, far clip, aspect
  and HUD squeeze, mirror options, MP3 music with true pause, Win11 24H2 winmm crash fix,
  force feedback to XInput rumble, pad menus, Steam Deck and Mac kits, and Nitro-only
  switches (pit skip, font guard, DS3D, AI and game types).
- Reverse-engineering snapshot in `re/`: 159 named Gold globals, 83 function notes, 14
  subsystem tables, a 991-line Ghidra memory map. The full function-name list is held back.
- Controller material: a 366-line `input.map`, AHK pad/wheel layers, Steam Deck layouts,
  pad-diagram tools. Useful to check our binding app against.

### SR (teepean/SR, branch I76_64bit, e52b7b0 of 2026-10-01)

M-HT's static recompiler, forked. It turns the GOG Gold `i76.exe`, `i76shell.dll`,
`ZGLIDE.DLL` and the network DLLs into NASM assembly (labels by address) plus a C runtime:
Glide emulated over OpenGL 3.3 or Direct3D 11, SDL2, DirectSound and CD music emulated, a
native WINET with NAT traversal. **The recompiled game code is not in the repository**; it
is generated from the player's own exe. Only 15 names (9 globals, 6 shell). Capped at 20 fps
because the game logic is tied to frame rate. Its sound runtime never stops looping buffers
on pause or Esc, so it would have our tire-noise loop too. Base game only.

### Open76 (r1sc/Open76, GPL-3.0, e39db6e of 2020-03-11)

Readable C# parsers under `Assets/Scripts/System/`: ZFS (LZO1X/LZO1Y), mission + `.ter`,
GEO models, VCF/VDF/VTF/WDF vehicles and wheels, SDF objects, GDF weapons, ACT palettes,
MAP and VQM textures (CBK codebooks), GPW sounds, fonts and shell art, the mission-script VM,
and `i76dasm` (disassemble and reassemble a mission's script). No LUM, TBL or HZD. Its car
physics is a stand-in, not the real simulation. Nitro missions not supported.

No public full decompilation of nitro.exe exists that we found. The closest are the Gold
symbol table (map across by code), the SR recompile and Open76 (both base game).

## Suggested next steps

1. Map making (own thread): `arsedit.exe` starts on Windows 10 as is; work on a copy of a palette; ask around for
   `fsmcomp`; check whether I26's map editor can save Nitro missions.
2. Cliff physics: check DIVER's "diagonal" zones against our wall cases.
3. Port i76-everywhere's camera-under-ground and hull fixes to our Nitro (site checked, see
   above), with credit.
4. Netcode: read Kegel's ANet2 source alongside NETRATE.
5. Use `sites_nitro.h` with the symbol table to put the developers' names on Nitro addresses.
6. Ask InterstateSeventyFix whether the reassemblable disassembly can be shared.
