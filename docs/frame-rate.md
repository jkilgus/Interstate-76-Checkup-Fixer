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
