"""Motors: single facts from their makers, simple envelopes, and cutters for the plate that holds one.

The shaft is along +Z, the mounting face is on Z = 0, and the body goes to -Z. The shapes are this kit's own
envelopes, not the makers' models. To correct a number, change it in MOTORS only.
"""
import copy
import math

# The CAD packages are imported where they are used: a simulation has only the numbers' needs.
from . import need, number


def ring(diameter, *degrees):
    """Hole centers (x, y) on a circle, angles from +X."""
    return [(round(diameter / 2 * math.cos(math.radians(a)), 6), round(diameter / 2 * math.sin(math.radians(a)), 6))
            for a in degrees]


# A value of None is one that the maker's pages read for this kit do not give.
MOTORS = {
    "kraken-x60": {
        # trapezoidal commutation; "foc" has the field-oriented control values
        "title": "Kraken X60", "vendor": "WCP", "number": "WCP-0940",
        "free_rpm": 6000, "stall_nm": 7.09, "stall_a": 366, "free_a": 2, "mass_kg": 0.544,
        "foc": {"free_rpm": 5800, "stall_nm": 9.37, "stall_a": 483},
        # a bump on the +X side reaches bump_r from the shaft axis; its width is not given
        "body_d": 60.12, "body_l": 74.62, "bump_r": 33.4, "boss_d": 19.05, "boss_h": 4.76,
        "shaft_d": 7.94, "shaft_l": 32.61, "shaft_flats": None,  # 15-tooth spline, drawn round; length past the boss
        "screw": "#10", "thread": "#10-32", "thread_mm": 6.35, "holes": ring(50.8, *range(30, 360, 30)),
        "link": "https://wcproducts.com/products/kraken",
        "sources": ["https://docs.wcproducts.com/welcome/electronics/kraken-x60/kraken-x60-motor/"
                    "overview-and-features/motor-performance",
                    "https://docs.wcproducts.com/welcome/electronics/kraken-x60/kraken-x60-motor/"
                    "overview-and-features/physical-specifications",
                    "https://ctre.download/wcp/drawings/Web-WCP-0940.pdf"],  # drawing dated 10/18/2024
    },
    "neo": {
        # discontinued by REV. Its successor REV-21-1653 has another body and face: these numbers are not for it.
        # The four holes here are on V1.0 and V1.1; V1.1 has three more.
        "title": "NEO", "vendor": "REV Robotics", "number": "REV-21-1650",
        "free_rpm": 5676, "stall_nm": 2.6, "stall_a": 105, "free_a": 1.8, "mass_kg": 0.425,
        "body_d": 60, "body_l": 58.3, "boss_d": 19.05, "boss_h": 3.5,
        "shaft_d": 8, "shaft_l": 31.5, "shaft_flats": None,  # length past the boss
        "screw": "#10", "thread": "#10-32", "thread_mm": 5.5, "holes": ring(50.8, 0, 90, 180, 270),
        "link": "https://www.revrobotics.com/rev-21-1650/",
        "sources": ["https://www.revrobotics.com/content/docs/REV-21-1650-DS.pdf",
                    "https://revrobotics.com/content/docs/REV-21-1650-DR.pdf",  # V1.0 drawing, 2020
                    "https://revrobotics.com/content/docs/REV-21-1650-V1.1-DR.pdf"],  # 2022
    },
    "gobilda-312": {
        "title": "goBILDA 5203 motor, 312 rpm", "vendor": "goBILDA", "number": "5203-2402-0019",
        # at the output shaft of the built-in gearbox. 24.3 kgf cm; the product page says 437 g, the sheet 443 g
        "free_rpm": 312, "stall_nm": 2.383, "stall_a": 9.2, "free_a": 0.25, "mass_kg": 0.443, "built_in_gear": 19.2,
        "body_d": 37.5, "body_l": 116.4, "boss_d": None, "boss_h": None,
        "shaft_d": 8, "shaft_l": 23.5, "shaft_flats": 7,
        # the sheet also draws holes at (0, 12) and (0, -12), with no thread or depth: left out
        "screw": "M4", "thread": "M4x0.7", "thread_mm": 10, "holes": [(8, 8), (-8, 8), (-8, -8), (8, -8)],
        "link": "https://www.gobilda.com/5203-series-yellow-jacket-planetary-gear-motor-19-2-1-ratio-24mm-length-"
                "8mm-rex-shaft-312-rpm-3-3-5v-encoder/",
        "sources": ["https://www.gobilda.com/content/spec_sheets/5203-2402-0019_spec_sheet.pdf"],
    },
    "hd-hex": {
        # the bare motor, without a gearbox
        "title": "HD Hex motor", "vendor": "REV Robotics", "number": "REV-41-1291",
        "free_rpm": 6000, "stall_nm": 0.105, "stall_a": 8.5, "free_a": 0.4, "mass_kg": 0.234,
        "body_d": 38.8, "body_l": 74, "boss_d": 13, "boss_h": None,
        "shaft_d": 3.2, "shaft_l": None, "shaft_flats": None,  # the pinion
        "screw": "M3", "thread": "M3x0.5", "thread_mm": 3.5, "holes": [(0, 12.5), (0, -12.5)],
        "link": "https://www.revrobotics.com/REV-41-1291",
        "sources": ["https://www.revrobotics.com/REV-41-1291",
                    "https://revrobotics.com/content/docs/REV-41-1291-DR.PDF"],  # drawing dated 2020
    },
}
CHECKED = "2026-12-31"  # the day the numbers above were read at their sources


def record(name):
    need(name in MOTORS, f"There is no motor {name!r}: use one of {', '.join(MOTORS)}.")
    return MOTORS[name]


def data(name):
    """All numbers of a motor and where they come from, as your own copy."""
    return copy.deepcopy(record(name)) | {"name": name, "checked": CHECKED}


def drive(name, amps=None):
    """Torque in N m at standstill and free speed in rpm, for the simulation's motor(). A built-in gearbox is in them.

    amps is the limit on the motor's own current (the stator limit), not on the current from the battery (the supply
    limit): the torque is then what the motor has at that current. Whether something moves and holds comes out right,
    but under load it is too slow, several times near the limit, as a real motor keeps this torque up to a higher speed.
    Without amps it is the stall torque. The simulation knows no limit, breaker, or heat of its own.
    """
    from .drive import torque_at  # drive.py imports this file
    found = record(name)
    torque = found["stall_nm"] if amps is None else torque_at(name, 1, amps, 1)
    need(torque, f"At {amps} A the {name} makes no torque: it draws {found['free_a']:g} A without a load.")
    return {"torque": torque, "speed": found["free_rpm"]}


def motor(name):
    """The envelope of a motor as one bought part, with its mass and where to order it.

    Its screw holes are as deep as the thread and as wide as the tap drill, so a screw in one is no collision. Boss and
    shaft are drawn only where both of their sizes are known, so the HD Hex has neither its boss nor its pinion. The Kraken's bump is not drawn: it reaches 33.40 mm from the axis at +X, where the twelfth hole is
    missing. The NEO (REV-21-1650) is discontinued.
    """
    m = record(name)
    from bd_materials.materials.metals import custom_metal
    from bd_warehouse.fastener import Screw
    from build123d import Align, Color, Compound, Cylinder, Part, Pos

    from .shapes import rounded_hex
    low = (Align.CENTER, Align.CENTER, Align.MIN)
    part = Pos(0, 0, -m["body_l"]) * Cylinder(m["body_d"] / 2, m["body_l"], align=low)
    boss = m["boss_h"] or 0
    if boss:
        part += Cylinder(m["boss_d"] / 2, boss, align=low)
    if m["shaft_flats"]:
        part += Pos(0, 0, boss) * rounded_hex(m["shaft_flats"], m["shaft_d"], m["shaft_l"])
    elif m["shaft_d"] and m["shaft_l"]:
        part += Pos(0, 0, boss) * Cylinder(m["shaft_d"] / 2, m["shaft_l"], align=low)
    drill = Screw.tap_hole_data[m["thread"].replace("x", "-")]["Soft"]
    part -= [Pos(x, y, -m["thread_mm"]) * Cylinder(drill / 2, m["thread_mm"], align=low) for x, y in m["holes"]]
    part = Part(Compound([part.solid()]).wrapped)
    part.label = f"{m['title']} (not the vendor model)"
    # a material of its own, so that volume x density is the maker's mass
    part.material = custom_metal(f"{name} as weighed", m["mass_kg"] / part.volume * 1e9)
    part.color = Color(0.16, 0.17, 0.18)
    part.process = "bought"
    part.order = {"vendor": m["vendor"], "number": m["number"], "link": m["link"], "name": m["title"]}
    return part


def face_cutter(name, thickness, center, fit="Close"):
    """Cutter for the plate on the motor's face: screw clearance holes and a center hole of diameter `center`.

    It starts at Z = 0 and goes down `thickness`: move it to the face of the plate away from the motor, then
    subtract it. fit: "Close", "Normal", or "Loose", from bd_warehouse's table.
    """
    m = record(name)
    number(thickness=thickness, center=center)
    from bd_warehouse.fastener import Screw
    from build123d import Compound, Plane, Solid

    sizes = Screw.clearance_hole_data[m["screw"]]
    need(fit in sizes, f"There is no fit {fit!r}: use one of {', '.join(sizes)}.")
    through = max(m["boss_d"] or 0, m["shaft_d"] or 0)
    need(center > through, f"The center hole of {center:g} mm does not clear the {through:g} mm boss or shaft: "
                           "make it larger.")
    most = 2 * min(math.hypot(*at) for at in m["holes"]) - sizes[fit]
    need(center < most, f"The center hole of {center:g} mm cuts into the screw holes: keep it under {most:.1f} mm.")
    holes = [(0, 0, center)] + [(x, y, sizes[fit]) for x, y in m["holes"]]
    return Compound([Solid.make_cylinder(d / 2, thickness, Plane((x, y, -thickness))) for x, y, d in holes])
