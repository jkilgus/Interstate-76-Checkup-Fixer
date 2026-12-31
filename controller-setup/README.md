# I76 Controller Setup

A small Windows app that sets up an Xbox 360 / Moga (or any) controller for
Interstate '76 Nitro by writing the game's `input.map` directly, so the
in-game Controls screen (which erases combos like triggers + stick) is never
needed.

Build: run `build.bat` (uses the C# compiler that comes with Windows, .NET
Framework 4.x). Output: `I76ControllerSetup.exe`.

## What it does

* Reads the controller the same way the game does (winmm `joyGetPosEx`), so the
  button you press here is exactly the button number the game sees. This is
  what makes the Moga and the 360 pad behave the same.
* Plain-English action names ("Handbrake", "Fire weapon 2", "Look left"),
  grouped. Click a cell, press the button. Esc cancels, Delete or right-click
  clears.
* Xbox button names (A, B, LB, D-pad Up...) when it sees an Xbox-style pad;
  button numbers otherwise (switchable).
* **Shift button** (for example LB): every action also has a "Shift + button"
  column. This uses a combo feature built into the game itself, so it works
  without this app running.
* **Camera views and keys** (F1 to F12 views, rear view, pause, screenshot,
  Esc): these live in `gamekey.map`, which only takes keyboard keys. Tick
  "Press camera-view keys while I play" and keep the app open; it presses the
  key for you. It only presses keys while a `nitro*` window is in front.
* **Look back while held**: hold a button for F3 (rear chase view), let go to
  return to the last camera view the app sent (F2 by default).
* A line under the live pad readout shows each key the app sends, or why it held
  one back (game not in front, or the game runs as administrator).
* Keeps every keyboard and mouse entry exactly as it was.
* Backups on every save: `input.map.before-controller-setup` (the file before
  this app ever touched it, kept forever) and `input.map.previous` (the file
  before the last save). "Restore a backup..." puts either back.
* If something else rewrites `input.map` (the game's Controls screen), the app
  notices next time it opens and offers to put the last save back.

## How input.map works (read out of nitro.exe)

* `name { ... }` is one entry. An action can have several entries; any one of
  them triggers it.
* Lines are `+ device key` (must be held) or `- device key` (must NOT be held).
  An entry fires when all of its lines are true. So

  ```
  hardpoint1_fire {
     + joystick1  Button5
     + joystick1  Button1
  }
  ```

  is LB + A. The app adds `- joystick1 Button5` to A's normal entry, so A's
  normal action doesn't fire while LB is held.
* Limits: 8 lines per entry, 100 button entries in the whole file. The app
  checks both before saving.
* Controller names: `Button1`..`Button32`, `HatUp/HatRight/HatDown/HatLeft`,
  axes `Left/Right` (X), `Down/Up` (Y), `Throttle` (Z), `Rudder` (R),
  `5thAxis` (U), `6thAxis` (V). For an axis, `-`/`+` picks the direction.
* `joystick1` is Windows controller #1 (winmm id 0), `joystick2` is #2. The game
  can't see a third controller. If the pad is #3 or later, set it as the
  "preferred device" in Windows game controllers (joy.cpl, Advanced).
* With an Xbox-style pad, winmm puts both triggers on one axis (Z), which is
  what gives variable gas and brake on "Gas / brake (analog)".
* The in-game Controls screen (nitshell.dll) only models one binding per action
  per device, rewrites the whole file, and appends `input.def`. That's why
  hand-made combos used to disappear.

## MOGA XP5-X Plus

Out of the box it runs in Android ("D-input") mode: 15 buttons, Z/R are the
right stick, and the triggers are HID gas/brake usages that winmm (and so the
game) never sees. Plug it in by USB with the switch on USB and hold Start +
Select for 3 seconds: it switches to X-input mode (PID 891D, 10 buttons, Z =
both triggers), the same as an Xbox 360 pad. The app spots Android mode and
says so.

## Tested so far

The owner played with an Xbox-mode MOGA on the test copy: binding, triggers for
gas/brake and the stick for steering work in game. Still to confirm in game:
shift-layer combos, camera-view keys and hold-to-look-back.

## Not tested yet

* Everything that needs a controller plugged in or the game running: the
  in-game result of combos, axis directions for the analog look actions, and
  key presses reaching the game. The file format and the save/load round trip
  are covered by `I76ControllerSetup.exe --selftest <input.map> <report.txt>`.
