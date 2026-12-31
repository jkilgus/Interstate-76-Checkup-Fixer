# Rear-view mirror fixes: `tools/patch_nitro_mirror.py` (build piece MIRROR)

Status 2026-12-31: built, not yet driven.

Both come from the community "Ultimate Patch" for the base game (Andy,
codingandy.com; mirror distance from i76-everywhere by James Valentine). That patch
changes the base game's i76.exe; these are the same two spots found in nitro.exe.

| fix | base i76.exe | nitro.exe | change |
| --- | --- | --- | --- |
| stopped car missing from the mirror | 0x49010e | VA 0x4990be, file 0x984BE | `05` -> `7a` |
| mirror far distance 100 -> 1000 | (done in memory by i76fps.dll) | VA 0x42c5cf, file 0x2B9CF | float 100.0 -> 1000.0 |

Stopped car: the render-record push (nitro 0x498dc0) looks every car record (type 5 =
mirror view, type 6 = main view) up in the per-frame vehicle table the main view fills
(count 0x5b0450, entries 0x5b03b4). When the car is there, the record is merged into
that entry instead of queued, so the mirror's copy is never drawn. The fix sends type 5
straight to the queue path (`je 0x4990c4` -> `je 0x499139`).

Mirror distance: the mirror camera is built at 0x42c5e8 by the common camera builder
0x469dd0(out, surface 0x654400, fov, aspect 1.0, far 100.0, near 1.0). A car following
at about 100 sits on the far plane and flickers. The mirror is software-rendered, so
ten times the distance costs some CPU; watch the frame rate.
