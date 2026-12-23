"""Check the English reference against the shipped implementation."""
import ast
from pathlib import Path
import re
import unittest
from unittest.mock import patch

from airkeys import Spelling
from dualkeys import BY_ROW
from interface import translator
from qwerty import EXTRA, SHIFTED

ROOT = Path(__file__).resolve().parent
CONTROLS = (ROOT / "docs/CONTROLS.md").read_text("utf8")
MODES = (ROOT / "docs/MODES.md").read_text("utf8")
tr = translator("en")


class ReferenceTests(unittest.TestCase):
    def test_display_rows(self):
        actual = CONTROLS.split("<!-- layout -->")[1].split("```text\n")[1].split("\n```")[0]
        expected = [[tr(cell[0]) for cell in row] for row in BY_ROW]
        self.assertEqual([line.split() for line in actual.splitlines()], expected)

    def test_layers(self):
        for name, mapping in (("Shift", SHIFTED), ("Fn", EXTRA)):
            for field, values in (("input", mapping), ("output", mapping.values())):
                line = next(s for s in CONTROLS.splitlines() if s.startswith(name+" "+field))
                self.assertEqual(line.split()[2:], list(map(tr, values)))

    def test_cli(self):
        tree = ast.parse((ROOT / "main.py").read_text("utf-8-sig"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "add_argument":
                self.assertIn(node.args[0].value, MODES)
        for cmd in ROOT.glob("*.cmd"):
            self.assertIn(cmd.name, MODES)

    def test_links(self):
        for f in [ROOT / "README.md", *(ROOT / "docs").glob("*.md")]:
            for link in re.findall(r'\]\(([^)]+)\)', f.read_text("utf8")):
                if not link.startswith("https://"):
                    target = (f.parent / link.split("#")[0]).resolve()
                    self.assertTrue(target.is_relative_to(ROOT) and target.is_file(), link)

    def test_starter_vocabulary(self):
        with patch.object(Path, "exists", return_value=False):
            self.assertIn("hello", Spelling("en").predictor.complete("hell"))
            self.assertEqual(Spelling("az").suggest("kitba"), "kitab")
