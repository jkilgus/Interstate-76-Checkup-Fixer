# Things showing through hills: the missing depth buffer (ZBUF)

Nitro in Glide. Example: on Drag & Jump the purple club on top of the hill shows through the cliff
face below it (stand at 1615, 50200 facing east).

## Cause

The game is a pure painter's-algorithm renderer. Every polygon or object goes into one of 4096
distance slots (`0x498dc0`) and `0x498a70` paints the slots far to near. Big polygons sort wrong, so
far things get painted over near ones. `zglide.dll` opens Glide with a depth buffer and sends 1/w
with every corner, but nothing ever turns depth testing on or clears the buffer.

A second mistake: the three builders for untextured polygons (`0x48cfd2`, `0x48d442`, `0x48d8b2`)
send depth 1.0, the nearest possible, instead of the corner's 1/z.

## The patch: `tools/patch_nitro_depth.py` (piece `ZBUF`, needs a CLOCK piece)

1030 bytes at VA `0x4c0aa0` (up to `0x4c0f20`), scratch at `0x673e80` to `0x673eb7`. It finds the Glide functions by name
and does nothing when `glide2x.dll` is not loaded. Painting order is unchanged.

| Hook | What it does |
|---|---|
| `0x498a70` start of the world | clear depth, W-buffer, nearer-or-equal test (main hardware view only) |
| `0x498aef` each queue entry | depth offset by queue type, so flat things on the ground win |
| `0x488066` each polygon | road, solid, cut-out, see-through or sprite (below) |
| `0x498da6` end of the world | depth test off again for the dashboard, HUD and menus |
| the three untextured builders | send the real 1/z |

Offsets (`grDepthBiasLevel`): road (type 1) -48, skid marks (2) -56, shadows on roads (3) -128, road
paint (8) -64, shadows on ground (11) -96. With dgVoodoo, -16 was too little for roads and -32 enough.

Roads and what lies on them (types 1, 2, 3 and 8) need more than an offset. A road is a flat strip and
the ground under it is higher than the strip in places; the game hides that by painting the road later.
With only the offset, the ground came through as brown patches (Taurus's first mission, `p01`, the
curve near 2400, 48550). So they are tested at 2.5 times their 1/z and do not write depth: a road wins
over ground painted before it, and hills painted after it still cover it, as in the original. This is
only about the picture; the wheels follow the ground, so small bumps on a road remain.

Polygon classes, from flag bits 5 to 7:
- cut-out textures (fences, smoke): empty pixels are skipped, or they hide what is painted later;
- see-through (glass, flashes): tested, but not written to the depth buffer;
- sprites (bushes, smoke, explosions): cut-outs whose corners have only one or two different 1/z
  values, so they face the camera. The game sinks them half into the ground. They are tested at 1.6
  times their 1/z and not written, and nearer hills are painted later and still cover them.

## Checked

Same view with depth off and on, on Drag & Jump and Pursuit Valley: club, grandstands, gas station
sign, shadows on dirt and road, fences, bushes, smoke, napalm, rockets, cluster bombs, wrecked
buildings, outside view, cockpit, Escape menu, map change, replay, quit. 60 fps with the 60 fps cap
either way. With the road rule: roads, paint and shadows on Drag & Jump, the club, and the roads of
mission `p01`, by car along the route and in the opening scene. Not checked: other missions, Ruins, multiplayer, a real 3dfx card or another Glide wrapper.
The mirror and target view are software drawn and not changed.

Known limits: a sprite can still show over a hill that sits in the last third of the distance to it,
if the game also sorts the two wrong. A bush cut by the screen edge in a tilted view may lose its
lower half.

## Tools

`tools/depthrig` drives a running ZBUF build: `start.sh [ai cars]`, `zbuf_ab.py name` (one view, depth
off over on), `startp01.sh` (Taurus's first mission), `look.py name x,z,deg ...` (sheet of spots),
`sweep.py` (spots along a road from `roadpath.py`, each fix off and on), `camlog.py` (read only, logs
where the player goes), `burst.py name KEYS` (nine frames after key presses), `shadowbias.py type values...`,
`polylog.py` (what the cut-out polygons look like), `survey.py` (put the car somewhere). They write
to the game's memory only. The player's car is `[[0x5530c4]]` (the game's own `0x453fd0`); `0x54c7e8`
is another car when there are computer drivers, and writing there corrupts memory. Never swap a `call`
instruction while the game runs: a pending return lands inside the new bytes and crashes it.
