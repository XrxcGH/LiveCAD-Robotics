"""The kit on known answers, and one model through Live CAD. Run: python -B tests/test_kit.py

The last test needs LIVECAD, the folder of a Live CAD checkout.
"""
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import warnings
from datetime import date
from pathlib import Path
from unittest import mock

import build123d as b

KIT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "skills", "robot-kit", "kit")
sys.path.insert(0, KIT)

import robotkit  # noqa: E402
from robotkit import drive, motors, rules, shapes  # noqa: E402

LOW = (b.Align.CENTER, b.Align.CENTER, b.Align.MIN)
# screw holes, their diameter, and a center hole that fits
HOLES = {"kraken-x60": (11, 5.207, 19.3), "neo": (4, 5.207, 19.3), "gobilda-312": (4, 4.3, 12), "hd-hex": (2, 3.2, 14)}
# written out from the makers' drawings, not taken from the kit's table
AT = {"gobilda-312": [(-8, -8), (-8, 8), (8, -8), (8, 8)], "hd-hex": [(0, -12.5), (0, 12.5)]}


def cylinders(shape):
    """(x, y, radius) of each round face; the middle of its box is on the axis."""
    return [(f.bounding_box().center().X, f.bounding_box().center().Y, f.radius)
            for f in shape.faces().filter_by(b.GeomType.CYLINDER)]


class Motors(unittest.TestCase):
    def test_holes_against_the_table(self):
        for name, (count, diameter, center) in HOLES.items():
            with self.subTest(name):
                found = cylinders(motors.face_cutter(name, 6, center))
                self.assertEqual(len(found), count + 1)
                screws = sorted((round(x, 3), round(y, 3)) for x, y, r in found if abs(2 * r - diameter) < 0.01)
                self.assertEqual(screws, sorted((round(x, 3), round(y, 3)) for x, y in motors.data(name)["holes"]))
                self.assertEqual(len(screws), count)
                if name in AT:
                    self.assertEqual(screws, AT[name])
                if name == "kraken-x60":  # the missing twelfth hole is at +X
                    self.assertNotIn((25.4, 0), screws)
                    self.assertIn((-25.4, 0), screws)

    def test_bolt_circles(self):
        for name, count in (("kraken-x60", 11), ("neo", 4)):
            on = [1 for x, y, _ in cylinders(motors.face_cutter(name, 6, 19.3)) if abs(math.hypot(x, y) - 25.4) < 0.001]
            self.assertEqual(len(on), count)

    def test_cutter_goes_down(self):
        box = motors.face_cutter("neo", 6, 20).bounding_box()
        self.assertAlmostEqual(box.min.Z, -6, 5)
        self.assertAlmostEqual(box.max.Z, 0, 5)

    def test_mass_face_and_order(self):
        for name in motors.MOTORS:
            with self.subTest(name):
                part, table = motors.motor(name), motors.data(name)
                mass = part.volume * part.material.material.density * 1e-9
                self.assertAlmostEqual(mass, table["mass_kg"], delta=table["mass_kg"] * 0.005)
                self.assertEqual(len(part.solids()), 1)
                self.assertAlmostEqual(part.bounding_box().min.Z, -table["body_l"], 4)
                self.assertEqual((part.process, part.order["number"]), ("bought", table["number"]))

    def test_numbers_of_the_makers(self):
        """Typed from the makers' sheets, not taken from the kit's table."""
        for name, want in {"kraken-x60": (6000, 7.09, 366, 2, 0.544), "neo": (5676, 2.6, 105, 1.8, 0.425),
                           "gobilda-312": (312, 2.383, 9.2, 0.25, 0.443), "hd-hex": (6000, 0.105, 8.5, 0.4, 0.234)}.items():
            found = motors.data(name)
            self.assertEqual(tuple(found[k] for k in ("free_rpm", "stall_nm", "stall_a", "free_a", "mass_kg")), want, name)

    def test_tapped_holes(self):
        for name, (count, drill) in {"kraken-x60": (11, 4.039), "neo": (4, 4.039), "gobilda-312": (4, 3.3), "hd-hex": (2, 2.5)}.items():
            part, table = motors.motor(name), motors.data(name)
            holes = [f for f in part.faces().filter_by(b.GeomType.CYLINDER) if abs(2 * f.radius - drill) < 0.01]
            self.assertEqual(len(holes), count, name)
            for hole in holes:
                box = hole.bounding_box()
                self.assertAlmostEqual(box.min.Z, -table["thread_mm"], 3)
                self.assertAlmostEqual(box.max.Z, 0, 3)

    def test_drive(self):
        found = motors.drive("gobilda-312")
        self.assertAlmostEqual(found["torque"], 2.383, delta=0.001)
        self.assertEqual(found["speed"], 312)
        limited = motors.drive("neo", amps=40)  # 2.6 * (40 - 1.8) / (105 - 1.8)
        self.assertAlmostEqual(limited["torque"], 0.9624, delta=0.0001)
        self.assertEqual(limited["speed"], motors.drive("neo")["speed"])
        self.assertEqual(motors.drive("neo", amps=500), motors.drive("neo"))
        with self.assertRaisesRegex(ValueError, "no torque"):
            motors.drive("neo", amps=1)

    def test_wrong_input(self):
        for call, words in ((lambda: motors.motor("neoo"), "use one of"),
                            (lambda: motors.face_cutter("neo", -6, 20), "above 0"),
                            (lambda: motors.face_cutter("neo", 6, 10), "larger"),
                            (lambda: motors.face_cutter("neo", 6, 60), "under"),
                            (lambda: motors.face_cutter("neo", 6, 20, "close"), "Close")):
            with self.assertRaisesRegex(ValueError, words):
                call()

    def test_drawn_sizes(self):
        box = motors.motor("kraken-x60").bounding_box()
        self.assertAlmostEqual(box.size.X, 60.12, 3)
        self.assertAlmostEqual(box.min.Z, -74.62, 3)
        self.assertAlmostEqual(box.max.Z, 4.76 + 32.61, 3)

    def test_numbers_without_the_cad_packages(self):  # as in a simulation
        code = ("import sys; sys.modules.update(dict.fromkeys(['build123d', 'bd_warehouse', 'bd_materials'])); "
                "sys.path.insert(0, sys.argv[1]); from robotkit import motors, drive, rules; "
                "print(motors.drive('neo')['speed'], drive.torque_at('neo', 1, 105, 1))")
        run = subprocess.run([sys.executable, "-B", "-c", code, KIT], capture_output=True, text=True)
        self.assertEqual(run.stdout.split(), ["5676", "2.6"], run.stderr)

    def test_one_version(self):
        with open(os.path.join(KIT, "..", "..", "..", ".claude-plugin", "plugin.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["version"], robotkit.VERSION)

    def test_the_copy_has_its_license(self):
        for name in ("LICENSE", "NOTICE"):
            with open(os.path.join(KIT, "robotkit", name), "rb") as copy, open(os.path.join(KIT, "..", "..", "..", name), "rb") as own:
                self.assertEqual(copy.read(), own.read())

    def test_data_is_a_copy(self):
        motors.data("neo")["holes"].clear()
        self.assertEqual(len(motors.data("neo")["holes"]), 4)


class Drive(unittest.TestCase):
    def test_values(self):
        for got, want in ((drive.surface_speed("gobilda-312", 1, 96), 1.568),
                          (drive.torque_at("neo", 100, 40, 0.85), 81.80),
                          (drive.arm_torque(2, 600, 2, tail=100), 16.67),
                          (drive.chain_center(6.35, 16, 48, 114), 258.32),
                          (drive.chain_center(6.35, 16, 80, 88), 106.72),
                          # 3 kg bar from 200 behind to 800 in front: (3 * 300 + 1.5 * 800) / 1000 * g * cos 30
                          (drive.arm_torque(3, 800, 1.5, tail=200, angle=30), 17.835),
                          # 2 kg bar from 700 behind to 600 in front: (2 * -50 + 2 * 600) / 1000 * g
                          (drive.arm_torque(2, 600, 2, tail=700), 10.787),
                          (drive.arm_torque(2, 200, 0, tail=600), -3.923),
                          (drive.torque_at("gobilda-312", 1, 0.25, 1), 0),
                          (drive.torque_at("gobilda-312", 1, 0.1, 1), 0),
                          (drive.belt_length(5, 24, 48, 150), 482.44),
                          (drive.belt_center(5, 24, 48, 100), 158.85)):
            self.assertAlmostEqual(got, want, delta=0.006)
        self.assertEqual(drive.chain_links(6.35, 16, 16, 254), 96)
        self.assertEqual(drive.chain_links(6.35, 16, 48, 254), 114)
        self.assertEqual(drive.chain_links(6.35, 16, 80, 107.5), 90)  # 88.2 links are needed
        self.assertAlmostEqual(drive.torque_at("neo", 1, 500, 1, count=2), 5.2)

    def test_wrong_input(self):
        for call in (lambda: drive.surface_speed("neo", -1, 96), lambda: drive.torque_at("neo", 10, 40, 85),
                     lambda: drive.torque_at("neo", 10, -40, 0.8), lambda: drive.arm_torque(2, 600, -2),
                     lambda: drive.chain_links(6.35, 16, 48, 20),
                     # tips of 16 teeth are 35.73 across: 35 mm clears the pitch circles of 32.34, not the teeth
                     lambda: drive.chain_links(6.35, 16, 16, 35), lambda: drive.chain_center(6.35, 16, 16, 27),
                     lambda: drive.chain_center(6.35, 16, 48, 20), lambda: drive.belt_length(5, 24, "48", 150),
                     lambda: drive.belt_center(5, 24, 48, 30)):
            with self.assertRaises(ValueError):
                call()
        with self.assertRaisesRegex(ValueError, r"give more than 35\.8 mm"):  # the teeth, not the pitch circles
            drive.chain_links(6.35, 16, 16, 20)
        drive.chain_links(6.35, 16, 16, 35.8)


class Shapes(unittest.TestCase):
    def test_rounded_hex(self):
        for flats, diameter, flat in ((12.7, 13.75, 5.27), (7, 8, 3.87)):
            part = shapes.rounded_hex(flats, diameter, 20)
            box = part.bounding_box()
            self.assertAlmostEqual(box.size.Y, flats, 4)
            self.assertAlmostEqual(box.min.Z, 0, 4)
            self.assertAlmostEqual(box.size.Z, 20, 4)
            straight = [e.length for e in part.faces().sort_by(b.Axis.Z)[0].edges() if e.geom_type == b.GeomType.LINE]
            self.assertEqual(len(straight), 6)
            for length in straight:
                self.assertAlmostEqual(length, flat, delta=0.006)

    def test_play_and_wrong_input(self):
        self.assertAlmostEqual(shapes.rounded_hex(7, 8, 5, play=0.1).bounding_box().size.Y, 7.2, 4)
        for args in ((7, 6, 5), (7, 9, 5), (7, 8, -5), (7, 8, 5, -0.1)):
            with self.assertRaises(ValueError):
                shapes.rounded_hex(*args)


class Rules(unittest.TestCase):
    def setUp(self):
        self.rules = rules.load("ftc", "2026-2027")
        self.day = date.fromisoformat(self.rules["checked"])

    def check(self, robot, **more):
        return {rule: ok for rule, ok, _ in rules.check(robot, self.rules, today=self.day, **more)}

    def test_start(self):
        self.assertTrue(self.check(b.Box(457.2, 457.2, 457.2))["R102"])
        self.assertIs(self.check(b.Box(458, 458, 458))["R102"], False)

    def test_away_from_the_origin_and_turned(self):
        cube = b.Box(457.2, 457.2, 457.2)
        self.assertTrue(self.check(b.Pos(3000, -2000, 500) * cube)["R102"])
        self.assertTrue(self.check(b.Rot(0, 0, 90) * cube)["R102"])
        self.assertIs(self.check(b.Rot(0, 0, 45) * cube)["R102"], False)
        robot = b.Compound(label="robot", children=[b.Pos(0, 0, 100) * b.Box(100, 100, 100)])
        self.assertTrue(self.check(b.Pos(900, 0, 0) * robot)["R102"])

    def test_expanded(self):
        self.assertTrue(self.check(b.Box(457, 609, 736), expanded=True)["R105"])
        self.assertTrue(self.check(b.Box(609, 457, 736), expanded=True)["R105"])
        self.assertIs(self.check(b.Box(457, 736, 609), expanded=True)["R105"], False)
        said = rules.check(b.Box(1, 1, 1), self.rules, expanded=True, today=self.day)[0][2]
        self.assertIn("physical stop", said)
        self.assertIn("every worst pose", said)
        self.assertNotIn("square", said)
        self.assertIn("square to X and Y", rules.check(b.Box(900, 900, 9), self.rules, today=self.day)[0][2])

    def test_motors(self):
        cube = b.Box(100, 100, 100)
        self.assertIs(self.check(cube, motors=["hd-hex"] * 9)["R503"], False)
        self.assertTrue(self.check(cube, motors=["hd-hex"] * 8, servos=8)["R503"])
        self.assertIs(self.check(cube, servos=9)["R503"], False)
        self.assertIs(self.check(cube, motors=[], servos=0)["R503"], True)
        for more in ({}, {"servos": 8}, {"motors": ["hd-hex"]}):  # what nobody gave is not checked
            self.assertIsNone(self.check(cube, **more)["R503"])
        self.assertIsNone(self.check(cube)["R501"])
        self.assertEqual(rules.check(cube, self.rules, servos=2, today=self.day)[-1][2], "Motors: not given of at most 8. Servos: 2 of at most 8.")
        self.assertTrue(self.check(cube, motors=["gobilda-312", "REV-41-1291"])["R501"])
        said = rules.check(cube, self.rules, motors=["neo"], today=self.day)[1]
        self.assertEqual(said[:2], ("R501", None))
        self.assertIn("not in the kit's list, check Table 12-1", said[2])

    def test_weight_is_not_checked(self):
        self.rules["rules"]["weight"]["max_lb"] = 42
        self.assertIsNone(self.check(b.Box(1, 1, 1))["R104"])

    def test_wrong_input(self):
        for program, season in (("frc", "2027"), ("ftc", "2027"), ("ftc", "2026-2028"), ("ftc", "2026-27"), ("../ftc", 2026)):
            with self.assertRaisesRegex(ValueError, r'load\("ftc", "2026-2027"\)'):
                rules.load(program, season)
        with self.assertRaisesRegex(ValueError, "one shape"):
            rules.check([b.Box(1, 1, 1)], self.rules, today=self.day)
        for more in ({"motors": "neo"}, {"motors": {"neo": 9}}, {"motors": [("neo", 9)]}, {"motors": {"neo"}}, {"servos": -1}):
            with self.assertRaises(ValueError):
                self.check(b.Box(1, 1, 1), **more)

    def test_a_file_that_cannot_be_read_stops_no_other_season(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(rules, "FOLDER", Path(folder)):
            shutil.copy(os.path.join(KIT, "robotkit", "rules", "ftc-2026.json"), folder)
            for name, content in {"._ftc-2026": b"\x00\x05\x16\x07\xff", "half": b'{"season": ', "list": b"[]", "other": b"{}"}.items():
                Path(folder, f"{name}.json").write_bytes(content)
            self.assertEqual(rules.load("ftc", 2026), self.rules)
            with self.assertRaisesRegex(ValueError, r'What there is: load\("ftc", "2026-2027"\)\.$'):
                rules.load("ftc", 2025)

    def test_old_numbers_warn(self):
        cube = b.Box(1, 1, 1)
        with self.assertWarnsRegex(UserWarning, "7 days ago"):
            rules.check(cube, self.rules, today=date.fromordinal(self.day.toordinal() + 7))
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            rules.check(cube, self.rules, today=date.fromordinal(self.day.toordinal() + 6))


MODEL = """import bd_materials
from bd_warehouse.fastener import SocketHeadCapScrew
from build123d import *
from robotkit import motors

plate = Box(80, 80, 6, align=(Align.CENTER, Align.CENTER, Align.MIN))
plate -= Pos(0, 0, 6) * motors.face_cutter("neo", 6, 20)
plate.label, plate.material, plate.process = "plate", bd_materials.resolve("alu_g6061_t6"), "waterjet"
screws = [Pos(x, y, 6) * SocketHeadCapScrew("#10-32", 9.525, "asme_b18.3") for x, y in motors.data("neo")["holes"]]
for screw in screws:
    screw.label, screw.process = "screw", "bought"
result = Compound(label="bench", children=[Pos(0, 0, 0) * motors.motor("neo"), plate, *screws])
"""


class LiveCAD(unittest.TestCase):
    @unittest.skipUnless(os.environ.get("LIVECAD"), "set LIVECAD to the folder of a Live CAD checkout to run this")
    def test_mass_and_order(self):
        sys.path.append(os.path.join(os.environ["LIVECAD"], "server"))
        import cad_check
        import cad_orders
        import worker
        worker.send = lambda message: None  # its progress lines
        with tempfile.TemporaryDirectory() as folder:
            project, data, out = (os.path.join(folder, n) for n in ("project", "data", os.path.join("data", "b1")))
            for made in (project, os.path.join(data, "mesh"), out):
                os.makedirs(made)
            shutil.copytree(os.path.join(KIT, "robotkit"), os.path.join(project, "robotkit"),
                            ignore=shutil.ignore_patterns("__pycache__"))
            with open(os.path.join(project, "model.py"), "w", encoding="utf-8") as f:
                f.write(MODEL)
            # the copy beside the model must be the one that is imported, as in a new worker
            mine = {n: sys.modules.pop(n) for n in list(sys.modules) if n.split(".")[0] == "robotkit"}
            sys.path.remove(KIT)
            clean, here = worker.Clean(), os.getcwd()
            try:
                reply = worker.build({"path": os.path.join(project, "model.py"), "out": out, "data": data,
                                      "log": os.path.join(out, "log.txt"), "materials": False, "id": 1})
            finally:
                clean.restore()
                os.chdir(here)
                sys.path.insert(0, KIT)
                sys.modules.update(mine)
            self.assertNotIn("error", reply, reply.get("error"))
            self.assertIn("motors.py", [os.path.basename(p) for p in reply["deps"]])
            with open(os.path.join(out, "model.json"), encoding="utf-8") as f:
                parts = json.load(f)["parts"]
            motor = next(p for p in parts if p["label"].startswith("NEO"))
            grams = worker.HEADERS[motor["mesh"]]["volume"] * motor["density"] / 1000
            self.assertAlmostEqual(grams, 425, delta=425 * 0.005)
            self.assertEqual(motor["process"], "bought")
            vendor = next(v for v in cad_orders.listed(parts)["vendors"] if v["vendor"] == "REV Robotics")
            self.assertEqual([(line["number"], line["needed"]) for line in vendor["lines"]], [("REV-21-1650", 1)])
            # a screw in a tapped hole is no collision
            found = cad_check.check({"data": data, "build": 1, "seconds": 100, "limits": {}})
            self.assertEqual((found["left"], found["overlaps"], found["loose"]), (0, [], []))


if __name__ == "__main__":
    unittest.main()
