"""Motors, drive math, and season checks for student competition robots. Millimeters, kg, N m, rpm, A.

From https://github.com/XrxcGH/LiveCAD-Robotics, Apache-2.0.
"""
import math

VERSION = "0.1.0"


def need(ok, message):
    if not ok:
        raise ValueError(message)


def number(least=None, **values):
    """Refuse what is not a finite number above 0, or from `least` up when it is given."""
    for name, value in values.items():
        fine = isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
        need(fine and (value > 0 if least is None else value >= least),
             f"The {name.replace('_', ' ')} is {value!r}: give a number "
             + ("above 0." if least is None else f"from {least:g} up."))


def whole(least, **values):
    for name, value in values.items():
        need(isinstance(value, int) and not isinstance(value, bool) and value >= least,
             f"The {name.replace('_', ' ')} is {value!r}: give a whole number from {least} up.")
