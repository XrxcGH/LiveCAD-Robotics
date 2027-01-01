"""Size, motor, and servo checks of a season. Every rule number and limit is in a file in rules/.

A check is an aid: the official manual and the inspector decide.
"""
import contextlib
import json
import warnings
from datetime import date
from pathlib import Path

from . import need, whole
from .motors import MOTORS

FOLDER = Path(__file__).with_name("rules")
IN = 25.4
STALE = 7  # days after which the numbers may be behind the manual's updates


def load(program, season):
    """The rules in rules/<program>-<first year>.json. season: such as "2026-2027" or 2026."""
    files, there = {path.stem: path for path in sorted(FOLDER.glob("*.json"))}, []
    name = f"{program}-{str(season)[:4]}"
    if name in files:
        rules = json.loads(files[name].read_text(encoding="utf-8"))
        if str(season) in (rules["season"], rules["season"][:4]):
            return rules
    for path in files.values():
        with contextlib.suppress(OSError, ValueError, LookupError, TypeError):  # such as the ._ files of macOS
            rules = json.loads(path.read_text(encoding="utf-8"))
            there.append(f'load("{rules["program"]}", "{rules["season"]}")')
    raise ValueError(f"There is no rule file for {program} {season}. What there is: {', '.join(there)}.")


def check(robot, rules, motors=None, servos=None, expanded=False, today=None):
    """(rule number, ok, one sentence) for size, motors, and counts. ok is True, False, or None for not checked.

    Size is the bounding box of `robot` along X, Y, and Z as it stands, Z up: square it to the axes. Model it in the
    position to check, and pass expanded=True for the expanded one. motors: a kit name or part number for each motor,
    servos: how many, both with those of every mechanism that the team swaps in. What is left out is not checked; for
    none, give [] and 0. Weight, battery, and everything else in the manual are not checked. That the two horizontal
    sides may swap is the kit's reading: the manual fixes only which side is the height.
    """
    need(hasattr(robot, "bounding_box"), "Pass the whole robot as one shape, such as Compound([...]) of its parts.")
    need(motors is None or isinstance(motors, (list, tuple)) and all(isinstance(motor, str) for motor in motors),
         'Give motors as a list, one name or part number for each motor, such as ["REV-41-1291"].')
    if servos is not None:
        whole(0, servos=servos)
    found = rules["rules"]
    age = ((today or date.today()) - date.fromisoformat(rules["checked"])).days
    if age >= STALE:
        warnings.warn(f"These rule numbers were checked on {rules['checked']}, {age} days ago: read the latest "
                      f"updates of the manual at {rules['source']} before you rely on them.")

    box = robot.bounding_box()
    need(min(box.size.X, box.size.Y, box.size.Z) > 0, "The robot has no size: pass the model of the whole robot.")
    limit = found["expanded" if expanded else "start"]
    across, along, tall = limit["box_in"]
    # the two horizontal sides may swap, the height may not
    fits = box.size.Z <= tall * IN + 0.01 and all(
        have <= most * IN + 0.01 for have, most in zip(sorted((box.size.X, box.size.Y)), sorted((across, along))))
    text = (f"The robot is {box.size.X:.1f} x {box.size.Y:.1f} x {box.size.Z:.1f} mm (X, Y, Z), "
            f"{'within' if fits else 'over'} the {across} x {along} in by {tall} in tall box")
    if expanded:
        text += ", and a physical stop, not software, must hold it inside"
    text += "."
    if not fits:
        text += " If the model is not square to X and Y, turn it square and check again."
    if expanded:
        text += " This is one pose: check every worst pose."
    results = [(limit["rule"], fits, text)]

    if found["weight"]["max_lb"] is not None:
        results.append((found["weight"]["rule"], None,
                        f"The kit does not weigh robots: check that it is at most {found['weight']['max_lb']} lb."))

    allowed, table = found["motors"]["allowed"], found["motors"]["table"]
    if motors is None:
        results.append((found["motors"]["rule"], None, f"The motors were not given: check each one in {table}."))
    for given in dict.fromkeys(motors or ()):
        number = MOTORS[given]["number"] if given in MOTORS else given
        listed = number in allowed
        results.append((found["motors"]["rule"], True if listed else None,
                        f"{given} is in the kit's list of allowed motors." if listed else
                        f"{given} is not in the kit's list, check {table}."))

    most = found["count"]
    counts = {"motors": motors if motors is None else len(motors), "servos": servos}
    known = [count <= most[kind] for kind, count in counts.items() if count is not None]
    ok = False if False in known else True if len(known) == 2 else None
    results.append((most["rule"], ok, " ".join(
        f"{kind.capitalize()}: {'not given' if count is None else count} of at most {most[kind]}."
        for kind, count in counts.items())))
    return results
