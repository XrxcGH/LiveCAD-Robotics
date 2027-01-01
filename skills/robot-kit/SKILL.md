---
name: robot-kit
description: Motors (Kraken X60, NEO, goBILDA, HD Hex), arm, wheel, chain, and belt math, and season size checks for student competition robots. Use with the live-cad skill for such a robot, its parts, or its motors, and for nothing else.
---

# Live CAD robotics kit

## Copy it in

Copy `${CLAUDE_SKILL_DIR}/kit/robotkit` into the model's folder (quote paths). A `robotkit` there without `VERSION` in `__init__.py` is the person's own: stop and ask. Same or newer `VERSION`: keep it. Older: ask, delete it, copy. Never edit the copy.

## Call it

mm, kg, N m, rpm, A, degrees. Motors: `kraken-x60`, `neo`, `gobilda-312`, `hd-hex`. ratio is the reduction after the motor's output shaft: `gobilda-312` includes its 19.2:1 gearbox, so direct drive is `ratio=1, efficiency=1`.

```python
from robotkit import motors, drive, shapes, rules
motors.motor(name) -> Part          # face on Z=0, body to -Z; mass, process, order
motors.data(name) -> dict           # numbers, holes, thread and depth, links, date
motors.drive(name, amps=None) -> dict  # {"torque": at amps, "speed": free}, for the simulation's motor()
motors.face_cutter(name, thickness, center, fit="Close") -> Compound  # downward from Z=0
# plate on Z 0..T, motor at Pos(x, y, 0): plate -= Pos(x, y, T) * motors.face_cutter("neo", T, 20)
drive.surface_speed(name, ratio, diameter) -> m/s, no load
drive.torque_at(name, ratio, amps, efficiency, count=1) -> N m   # ask for amps and efficiency
drive.arm_torque(arm_kg, length, load_kg, tail=0, angle=0) -> N m  # angle from level; tail: behind the pivot
# arm: rpm = motors.drive(name)["speed"] / ratio; tip speed = drive.surface_speed(name, ratio, 2 * length)
drive.chain_links(pitch, teeth1, teeth2, center) -> int          # even
drive.chain_center(pitch, teeth1, teeth2, links) -> mm
drive.belt_length(pitch, teeth1, teeth2, center) -> mm
drive.belt_center(pitch, teeth1, teeth2, belt_teeth) -> mm
shapes.rounded_hex(across_flats, diameter, length, play=0) -> Part   # play per side, for a bore
rules.load("ftc", "2026-2027") -> dict
rules.check(robot, loaded, motors=None, servos=None, expanded=False) -> [(rule, ok, sentence)]  # ok None: not checked
# motors: one name or part number for each; motors and servos with those of every mechanism that is swapped in
```

In a simulation: `from robotkit import motors`, then `motor("Shoulder", **motors.drive("neo", amps=40), ratio=48, efficiency=0.85)`. Ask for the limit on the motor's own current (on a Kraken the stator limit), not the supply limit or the breaker. Without `amps` the motor draws up to its stall current. With it, whether it moves and holds comes out right, but under load it is too slow, several times near the limit. Give the run more seconds before you say that it does not reach its goal, and expect more speed at a stop. The torque that the simulation reports is the peak while it gets going, and "% of stall" is the share of the torque at the limit. For holding, compare `drive.arm_torque` with `drive.torque_at` at the same ratio, count, and efficiency. Breakers and heat are not in either: say so with the result.

This is the only season file. Ask which program and season the robot is for; for another, read its manual.

Square the model to X and Y, with Z up. Expanded size: in `run`, for each worst pose, `pose({...})` at the mechanical stops, then `rules.check(Compound(list(parts.values())), loaded, ["gobilda-312", "gobilda-312"], 0, expanded=True)` with the robot's own motors and servo count. An open STEP file has no project folder to import the kit from: make a small script that loads it first.

Rounded hex, across flats and diameter: 12.7 and 13.75 (1/2 in, REV-21-1135), 7 and 8 (goBILDA shaft).

Inch holes, since `tapped` is metric only: `ClearanceHole(SocketHeadCapScrew("#10-32", length, "asme_b18.3"), fit="Close", depth=T, counter_sunk=False)`, placed at the top face; `TapHole` likewise, without `fit`. Keep screws within `thread_mm` of the motor's face.

## Vendor parts

- The kit's motors are plain envelopes. For a vendor's model, ask first, then take one file from the maker's official link into `vendor/` in the project, put `vendor/` in `.gitignore`, and note URL, date, and hash in `requirements.md`. No crawling. If a site refuses or forbids automated access, the person downloads it.
- After an import, report how its holes differ from `motors.data(name)["holes"]`, and set its `part.order`.

## What the kit does not know

- Never say that a robot is legal: a check is an aid, and the official manual and the inspector decide. Give failed and unchecked items and the age of the rule numbers. None for a motor: look it up in the manual's table.
- Only size, motors, and motor and servo counts are checked.
- Not drawn: gearbox faces, the HD Hex boss, pinion, and connector, and the Kraken's two screw heads. Also not drawn, and wider than the body: the Kraken's bump (reaches 33.4 mm from the axis at +X, where the twelfth hole is missing; width not given) and the NEO's wire exit (about 46 mm from the axis, just behind the face, measured on its drawing).
- `neo` is REV-21-1650, discontinued. Say so before anyone designs around it: its successor does not fit these numbers.
- Newer facts on the maker's page win over the kit. Say so if you find one.
