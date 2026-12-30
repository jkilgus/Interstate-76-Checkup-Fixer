# Frame rate

`nitpatch.dll` (2019 patch, SHA-256 `a9a1898e...1d51`) is a frame limiter built with Detours.

- `0x10001000` is the limiter: waits (Sleep(1), then spins under 2 ms) until the target
  interval has passed since the last frame, timed with QueryPerformanceCounter.
- Two intervals, from floats in `.rdata`: `0x10003054` = 0.05 s (**20 FPS**, file offset
  `0x1A54`) and `0x10003050` = 1/60 s. The 60 FPS one is used only while a Smacker video
  is playing (`nitro.exe` `[0x5b22b8]` is the Smacker handle).
- Hooks: the renderer's flip pointer `[0x653f60]`, `0x4a2d40`, `0x43348a`, `0x4a1c20`, and
  two functions in the shell DLL.

So in-mission the game is hard-capped at 20 FPS on purpose (the old physics-vs-frame-rate fix).

The game's own frame time is computed in `0x4a2d40` from `GetTickCount` (ms * 0.001),
clamped to 0.001 .. 0.2 s, so the simulation does take a variable time step. But
GetTickCount only moves in ~15.6 ms steps, so at a steady 50 ms the game sees frames of
47 and 62 ms alternating. That jitter is a likely source of judder.

Ideas, none built yet:

1. Make the cap adjustable: change the float at file offset `0x1A54` (25 FPS = `0A D7 23 3D`,
   30 FPS = `89 88 08 3D`) and find where physics starts to misbehave.
2. Precise clock: point `nitro.exe`'s GetTickCount import (`0x4c111c`) at a QPC-based
   millisecond counter, and call `timeBeginPeriod(1)` so the limiter's `Sleep(1)` isn't
   rounded up to 15.6 ms. There's a 240-byte code cave in `nitpatch.dll` at `0x10002510`,
   and its DllMain already has the import page writable at `0x10001461`.


## 2026-12-30: what is actually tied to the frame rate

James's memory: past about 24 FPS the clouds race, and that was the tell that the whole engine was
running fast. Community reports (GOG forum) at high frame rates: mortars and cluster bombs fall
short, flamethrowers sputter, wheels wobble, Taurus can't drive straight, the mission 2 jumps fail;
25 to 30 FPS is called safe.

What the code does:

- The simulation is NOT fixed-step. `0x4a2d40` computes `dt` (`[0x503fd0]`, seconds, clamped
  0.001 to 0.2; game `dt` at `[0x503fc8]`, game time `[0x5b2338]`), and the rest of the game reads
  it through accessors: `0x4a2bc0` dt (21 callers), `0x4a2cd0` raw dt (38), `0x4a2be0` game time
  (68), `0x4a2bd0` fps (11), `0x4a2bf0` frame counter (5). `0x4a3000` / `0x4a3040` split a frame
  into up to 20 sub-steps for physics.
- The clock is `GetTickCount() & 0x7fffff` times 0.001, held in a float. GetTickCount moves in
  15.6 ms steps. At 20 FPS dt alternates 47 and 62 ms. At 60 it alternates 15.6 and 31.2. Above
  64 FPS most frames measure 0 and get clamped up to 0.001. That jitter, not the frame rate as
  such, is a strong suspect for the wobble and the weapon ranges. Unproven until tested.
- **Clouds are per frame.** The sky code at `0x4345d5` does
  `offset = fmod(offset - k / d, 1.0)` for both cloud axes (`[0x529b20]`, `[0x529a98]`, doubles)
  once per frame with no dt in it.

### `tools/patch_nitro_clock.py` (apply last)

- Grows `.text` by 0xC00 bytes (new space at VA `0x4c0400` to `0x4c1000`); `.rdata`, `.data` and
  `.rsrc` move up 0xC00 in the file, so the other patch tools must run before this one.
- `tick` at `0x4c0400` replaces the two GetTickCount calls in the timer (`0x4a2d47`, `0x4a2c7d`):
  QueryPerformanceCounter divided down to 1/8 ms units, fetched with GetProcAddress on first use,
  plus `timeBeginPeriod(1)` so the limiter's `Sleep(1)` is about 1 ms. The two `fmul 0.001` become
  `fmul 0.000125` (`0x4c04b8`). The 23-bit mask now wraps every 17.5 minutes, which costs one
  1 ms frame. Scratch variables sit at `0x673e00` to `0x673e17`, in the zero tail of `.data`.
- `cloud` at `0x4c049f` scales the cloud drift by `dt / 0.05`, so 20 FPS looks as it does now.
- Source in `tools/asm/nitro_clock.asm` (nasm), binary beside it.

Frame cap: `nitpatch.dll` float at file `0x1A54`. 30 FPS = `89 88 08 3D`, 40 = `CD CC CC 3C`,
60 = `89 88 88 3C`. Note the Detours hook on `0x4a2d40` covers its first 7 bytes only, so the
patched call at `0x4a2d47` is left alone.

### First 60 FPS play test (2026-12-30)

James on CLOCK + 60 FPS cap: "a revelation", very smooth, plays fine. Measured over the run: 60.0 FPS
held, dt a steady 16.6 ms (stock at 20 FPS: 47 / 62 ms alternating), game time 1.00 s per second,
cloud drift -0.0200 per second, the same as stock at 20 FPS.

Per-frame leftovers he spotted at 60, and what they were:

| Symptom | Cause | Fix |
|---|---|---|
| Camera pans too fast on held keys | `0x441110`: a held key builds a velocity scaled by dt, then the axis moves by that velocity once per frame (`0x441225`, `0x44129a`). Also hits keyboard steering, throttle, zoom. | `keyramp` at `0x4c0518` scales the step by dt / 0.05 (CLOCK2) |
| Death camera spins about 3x too fast | Tracking camera `0x434cd0` (twin `0x435330`) turns by `track_yaw_delta` / `track_pitch_delta` degrees per frame; death sets yaw delta 8 at `0x4460e0` | `trackscale` at `0x4c0534` on the four `fmul [0x4c2098]` (CLOCK3) |
| Flamethrower shows no flame at all | Shots come on the weapon's reload timer (`0x4b2000`, time-based) and each shot adds one flame segment (`0x42b260`, max 19). The per-frame tick `0x42b460` removes two segments on any frame without a shot. At 20 FPS a shot lands every frame; at 60 every third, so the flame never forms. | `flamegate` at `0x4c054c`: retract only after 0.075 s without a shot, then once per 0.05 s (CLOCK4) |
| Mortar "blew up on the ground right behind me" (rear mount) | unknown; not yet compared against 20 FPS | open |
| Mission title card before the intro is shorter | not the mission scripts: `startTimer` / `timeGreater` use mission time `[0x5b22dc]`, and scripted camera moves (`0x4a09f0`, `0x4a0d70`) use frame time | not found yet |
| Shading on the car's sides changes in steps while turning | unknown: few shade levels, or lighting recomputed on a timer | not looked at yet |

Still to try at 60: mortars and cluster bombs, flamethrower, jumps, AI driving, wheel wobble.

CLOCK3 play test: camera keys, death camera and steering confirmed fixed by James; big jumps fine.

Known leftover in the flamethrower: damage per frame is `ftol(damage * difficulty * dt)` with a minimum
of 1 (`0x42b9c4`), so a weak flamer can do up to 3x damage per second at 60 FPS. The same ray function
(`0x4205e0`) also sets where the flame is cut short, so it has to run every frame; the fix is to pass the
right amount, not to skip it. Not done yet.

Status: CLOCK4 sent to the PC, not play-tested yet.

## CLOCK5: mortar arc and the computer driver (2026-12-30)

CLOCK4 play test: flamethrower works at 60 (19 segments, same as 20 FPS). The flame bend James half remembered is not real: he compared and it looks the same at both rates.

**Mortar shell = ordnance type 22, update 0x4a4a60.** Measured on the PC at 20 and 60 FPS: speed (about 88/s), life and the local vertical velocity (drops 37.9/s) are all dt-correct, yet flight was 0.30-0.35 s / range 29-34 at 20 and 0.25 s / range 22 at 60. Cause: the shell keeps its velocity in its own frame (data+0x14..0x1c), gravity is added in world space, the result is turned back into the shell frame with the old matrix, and then the matrix is re-aimed along the frame's line of travel (0x4a4ffb, look-along builder 0x49bb90). So the built-up downward speed stays in the shell frame and tips the nose by atan(vy/vz) again every frame. The pitch rate goes with frames, not seconds: the nose-over is 3x faster at 60. A simulation of that model gives 0.35 s / 30 at 20 FPS and 0.23 s / 20 at 60, matching the measurement.

Fix (cave `mortaim` 0x4c0598, called from 0x4a4ffb): aim along `move * k + forward * |move| * (1 - k)` with k = dt / 0.05, so the nose turns the same angle per second as it did at 20 FPS. In the simulation 30, 60 and 144 FPS land within a few percent of the 20 FPS arc. Other ordnance types with gravity use the same re-aim pattern (callers of 0x49bb90 in 0x4a4000-0x4ab200) and are not patched yet.

**Computer driver.** James: in the mission intro, when the car drives itself, it accelerates too hard at 60. The AI speed controller 0x4057c0 computes wanted acceleration = (target speed - speed) * FPS (FPS accessor 0x4a2bd0 at 0x40588d; the type 9 branch at 0x405815 does the same), then turns that into throttle. Three times the gain at 60. Both calls now go to cave `fps20` 0x4c0590, which returns 20.0. The other users of the FPS accessor (0x4010d8, 0x4032c5, 0x4049ff, 0x404a1b, 0x4078a0, 0x4078bc, 0x420642, 0x420966, 0x420df6) multiply a per-frame length by FPS to hand a speed to code that multiplies by dt again, so they are correct as they are and must not be pinned.

The scripted driving queue (script actions around 0x410c60-0x411060, car control fields at car data +0xe0 steer, +0xe4 throttle/brake, +0xe8 direction, +0xf0 handbrake) was looked at and is not the cause.

Still open: explosion animation speed at 60, flamer damage rate, flame texture animation, homing missile steering, title card timer, car body shading steps.
