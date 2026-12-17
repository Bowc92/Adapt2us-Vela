from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from vela.core import Missions
from vela.report import report


class AssetTests(unittest.TestCase):
    def setUp(self):
        root = TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.path = Path(root.name) / "demo.db"
        self.ops = Missions(self.path)
        for pair in [("a", "m"), ("b", "m"), ("a", "other")]:
            self.ops.create(*pair, "Workshop")
        self.ctx = "a", "m"
        self.ops.add_asset(*self.ctx, "kit", "Toolbox", condition="good")

    def test_isolation(self):
        for ctx in [("a", "other"), ("b", "m")]:
            with self.assertRaises(ValueError):
                self.ops.add_asset(*ctx, "part", "Box", parent="kit")
            with self.assertRaises(ValueError):
                self.ops.estimate(*ctx, "kit", 42, "Source")
            self.assertEqual(self.ops.inventory(*ctx)["assets"], [])
        with self.assertRaises(ValueError):
            self.ops.inventory("unknown", "m")
        self.ops.add_asset("b", "m", "kit", "Other")
        self.assertNotIn("Other", report(self.ops.inventory(*self.ctx)))

    def test_estimate_changes_and_breakdown(self):
        ops, ctx = self.ops, self.ctx
        ops.estimate(*ctx, "kit", 50000, "Whole kit")
        self.assertEqual(ops.inventory(*ctx)["known_cents"], 50000)
        ops.add_asset(*ctx, "bin", "Container", parent="kit")
        ops.add_asset(*ctx, "tray", "Tray", parent="bin")
        ops.add_asset(*ctx, "handle", "Handle", parent="kit")
        ops.estimate(*ctx, "tray", 2150, "Previous")
        ops.estimate(*ctx, "tray", 2200, "Updated")
        self.assertEqual(ops.inventory(*ctx)["missing"], 1)
        ops.estimate(*ctx, "handle", 0, "Salvage")
        saved = Missions(self.path).inventory(*ctx)
        self.assertEqual((saved["missing"], saved["known_cents"]), (0, 2200))
        self.assertEqual([a["depth"] for a in saved["assets"]], [0, 1, 2, 1])
        self.assertEqual(len(saved["assets"][2]["estimates"]), 2)
        self.assertEqual(ops.list("a")[0][3], "planned")

    def test_input_checks(self):
        for price in (-1, True, 1.25, 10**18):
            with self.assertRaises(ValueError):
                self.ops.estimate(*self.ctx, "kit", price, "Source")
        with self.assertRaises(ValueError):
            self.ops.estimate(*self.ctx, "kit", 3, " ")
        with self.assertRaises(ValueError):
            self.ops.add_asset(*self.ctx, "a", "A", parent="a")
        with self.assertRaises(sqlite3.IntegrityError):
            self.ops.add_asset(*self.ctx, "kit", "Duplicate")
        with self.assertRaises(ValueError):
            self.ops.add_asset(*self.ctx, "bad", "Item", condition="invalid")

    def test_report_escapes_untrusted_text(self):
        self.ops.estimate(*self.ctx, "kit", 101, "<script>example</script>")
        html = report(self.ops.inventory(*self.ctx))
        self.assertNotIn("<script>", html)
        self.assertIn("&lt;script&gt;", html)
        self.assertIn("$1.01", html)

    def test_existing_mission_data_survives(self):
        path = self.path.with_name("legacy.db")
        with sqlite3.connect(path) as db:
            db.execute("CREATE TABLE missions(workspace,id,goal,parent,status,PRIMARY KEY(workspace,id))")
            db.execute("INSERT INTO missions VALUES('w','m','Goal',NULL,'reviewed')")
        db.close()
        other = Missions(path)
        self.assertEqual(other.list("w"), [("m", "Goal", None, "reviewed")])
        other.add_asset("w", "m", "new", "Asset")
        self.assertEqual(other.inventory("w", "m")["missing"], 1)
