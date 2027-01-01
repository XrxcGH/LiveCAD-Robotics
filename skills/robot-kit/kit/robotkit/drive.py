"""Drive math from standard formulas. Lengths in mm, masses in kg, torque in N m, angles in degrees.

ratio is motor turns per output turn: 12 for a 12:1 reduction. It is the gearing after the motor's output shaft:
the gobilda-312 numbers already include its 19.2:1 gearbox, so direct drive is 1.
"""
import math

from . import need, number, whole
from .motors import record

G = 9.80665  # m/s2


def surface_speed(name, ratio, diameter):
    """Speed in m/s of the surface of a wheel or roller without load."""
    number(ratio=ratio, diameter=diameter)
    return record(name)["free_rpm"] / ratio * math.pi * diameter / 60000


def torque_at(name, ratio, amps, efficiency, count=1):
    """Torque in N m at the output when each motor draws `amps`, its free current included: the motor's own current, not
    the current from the battery. You choose amps and efficiency.
    """
    number(ratio=ratio, amps=amps, efficiency=efficiency)
    need(efficiency <= 1, f"The efficiency is {efficiency:g}: give at most 1, such as 0.8.")
    whole(1, count=count)
    m = record(name)
    share = (amps - m["free_a"]) / (m["stall_a"] - m["free_a"])  # the free current makes no torque
    return count * max(0, min(1, share)) * m["stall_nm"] * ratio * efficiency


def arm_torque(arm_kg, length, load_kg, tail=0, angle=0):
    """Torque in N m to hold an arm at `angle` from level.

    length is pivot to load, tail the part of the arm behind the pivot. The arm is taken as a uniform bar of mass
    arm_kg from the tail to the load: length + tail long, with its center (length - tail) / 2 from the pivot. Below 0
    the arm turns the other way: the tail is the heavier side, or the arm is past vertical.
    """
    number(length=length)
    number(0, arm_mass=arm_kg, load_mass=load_kg, tail=tail)
    number(-360, angle=angle)
    return (arm_kg * (length - tail) / 2 + load_kg * length) / 1000 * G * math.cos(math.radians(angle))


def radii(pitch, teeth1, teeth2, center=None):
    """Pitch radii p N / (2 pi) of a chain or belt pair, after checking that they do not run into each other."""
    number(pitch=pitch)
    whole(3, teeth1=teeth1, teeth2=teeth2)
    r1, r2 = (pitch * teeth / (2 * math.pi) for teeth in (teeth1, teeth2))
    if center is not None:
        number(center=center)
        need(center > r1 + r2, f"The center distance {center:g} mm puts the wheels into each other: "
                               f"give more than {r1 + r2:.1f}.")
    return r1, r2


def clear(pitch, teeth1, teeth2, center, advice):
    """Refuse two sprockets whose teeth meet: a roller chain sprocket is p (0.6 + cot(180 / N)) across its tips."""
    number(center=center)
    tips = sum(pitch * (0.6 + 1 / math.tan(math.pi / teeth)) / 2 for teeth in (teeth1, teeth2))
    need(center > tips, f"At {center:.1f} mm the teeth of the sprockets run into each other: {advice} "
                         f"{math.ceil(tips * 10) / 10:.1f} mm.")


def chain_links(pitch, teeth1, teeth2, center):
    """Links of a chain for this center distance, rounded up to an even number."""
    radii(pitch, teeth1, teeth2)
    clear(pitch, teeth1, teeth2, center, "give more than")
    links = math.ceil(belt_length(pitch, teeth1, teeth2, center) / pitch - 1e-6)  # a chain wraps as a belt does
    return links + links % 2


def chain_center(pitch, teeth1, teeth2, links):
    """Center distance in mm at which a chain of `links` links is tight."""
    small, large = sorted(radii(pitch, teeth1, teeth2))
    whole(1, links=links)
    center = center_for(small, large, pitch * links)
    need(center, f"A chain of {links} links is too short for these sprockets: use more links.")
    clear(pitch, teeth1, teeth2, center, "use more links, for more than")
    return center


def belt(small, large, center):
    a = math.acos((large - small) / center)
    return 2 * center * math.sin(a) + 2 * small * a + 2 * large * (math.pi - a)


def center_for(small, large, length):
    """The center distance at which a belt of this length is tight, or None when it is too short."""
    low, high = small + large, length / 2
    if not (high > low and belt(small, large, low) < length):
        return None
    for _ in range(60):  # halving: far finer than any belt is made
        middle = (low + high) / 2
        low, high = (middle, high) if belt(small, large, middle) < length else (low, middle)
    return low


def belt_length(pitch, teeth1, teeth2, center):
    """Length in mm of the belt around two pulleys at this center distance."""
    small, large = sorted(radii(pitch, teeth1, teeth2, center))
    return belt(small, large, center)


def belt_center(pitch, teeth1, teeth2, belt_teeth):
    """Center distance in mm for a belt of `belt_teeth` teeth."""
    small, large = sorted(radii(pitch, teeth1, teeth2))
    whole(1, belt_teeth=belt_teeth)
    center = center_for(small, large, pitch * belt_teeth)
    need(center, f"A belt of {belt_teeth} teeth is too short for these pulleys: use a longer one.")
    return center
