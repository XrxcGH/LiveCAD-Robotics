"""Shapes that robot parts share. Millimeters."""
import math

from build123d import Align, Circle, Part, RegularPolygon, extrude

from . import need, number


def rounded_hex(across_flats, diameter, length, play=0):
    """A hexagon cut by a circle, on +Z from Z = 0, with flats toward +Y and -Y.

    play is added on every side: give it for the cutter of a bore. No sourced fit value is known, so it is 0.
    1/2 in rounded hex is 12.7 and 13.75, REV drawing REV-21-1135, read 2026-12-31:
    https://www.revrobotics.com/content/docs/REV-21-1135-DR.pdf
    """
    number(across_flats=across_flats, diameter=diameter, length=length)
    number(0, play=play)
    corners = across_flats * 2 / math.sqrt(3)
    need(across_flats < diameter < corners,
         f"The diameter is {diameter:g}: give one between {across_flats:g} across the flats and {corners:.2f} "
         "across the corners.")
    flats, round_ = across_flats + 2 * play, diameter + 2 * play
    hexagon = RegularPolygon(flats / 2, 6, major_radius=False, align=(Align.CENTER, Align.CENTER))
    return Part(extrude(hexagon & Circle(round_ / 2), length, dir=(0, 0, 1)).wrapped)
