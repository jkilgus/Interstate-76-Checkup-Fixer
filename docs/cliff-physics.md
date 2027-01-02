# Cars grabbed, flipped or sucked up at near-vertical road cuts (open)

Findings so far, no fix yet.

- Player car `[0x54c7e8]` (only without computer drivers): matrix +0x18, position +0x40 (doubles),
  car data `[car+0x70]`. In the car data: speed +0xac, velocity +0xbc, spin +0xc8, steer +0xe0,
  throttle +0xe4, flags +0x458 (2 skid, 4 airborne, 0x10 body contact handled last step, 0x200 just
  landed, 0x2000 slide, 0x8020 destroyed), ground normal +0x464, clearance +0x474, last ground +0x478.
- Physics step `0x424da0` in 0.05 s slices, corner collision `0x41ecb0`, wheels and drive `0x4263a0`,
  fit to ground `0x429770`, destroy `0x464450`.
- There are two modes. On the ground, the full speed is re-aimed along whatever plane the wheels are
  on, with no slope limit. The car becomes airborne when clearance is over 0.5.
- **Sucked up the wall:** landing sets the height to the ground height however deep the car is inside
  the hill. Seen once: throttle held at 70 degrees to a wall, 12 units/s, brief airborne moment, then
  height 61.55 to 69.99 in one step.
- **Missed contacts:** while flag 0x10 is still set, a new body contact gets no response. It clears
  only in a step with no contact (`0x425fc6`).
- Not tested yet: the edge grab and the flip-and-explode.

`tools/cliffrig`: `suite.sh tag` runs eight wall pushes, `launch.py` one launch, `scan.py` finds walls.

Ideas to try: limit how far a landing may lift the car in one step, and treat ground steeper than
about 60 degrees as a wall in ground mode.
