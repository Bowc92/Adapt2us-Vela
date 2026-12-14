import unittest,tempfile
from pathlib import Path
from vela.core import Missions

class MissionTests(unittest.TestCase):
    def test_workspace_graph(self):
        with tempfile.TemporaryDirectory() as d:
            m=Missions(Path(d)/"m.db")
            m.create("a","root","Goal")
            m.create("a","child","Step","root")
            with self.assertRaises(ValueError): m.create("b","child","Step","root")
            self.assertEqual(len(m.list("a")),2)
            self.assertEqual(m.list("b"),[])
    def test_review_transition(self):
        with tempfile.TemporaryDirectory() as d:
            m=Missions(Path(d)/"m.db")
            m.create("a","x","Goal")
            self.assertFalse(m.review("b","x"))
            self.assertTrue(m.review("a","x"))
            self.assertFalse(m.review("a","x"))
