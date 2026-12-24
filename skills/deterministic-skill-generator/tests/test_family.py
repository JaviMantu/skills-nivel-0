import tempfile
import unittest
from pathlib import Path

from support import SCRIPTS, loads, run, save

EMPTY = "# %s\n\n<!-- shared:%s 000000000000 -->\n<!-- /shared:%s -->\n\nOwn text.\n"


class Family(unittest.TestCase):

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve() / "family"
        self.source = save(self.root / "family.json", {"blocks": {"rule": ["First line", "second line"]},
                                                       "skills": {"one": ["rule"], "two": ["rule"]}})
        for name in ("one", "two"):
            (self.root / name).mkdir()
            (self.root / name / "SKILL.md").write_text(EMPTY % (name, "rule", "rule"), encoding="utf-8")

    def family(self, command, source=None):
        code, out = run(SCRIPTS / "family.py", command, source or self.source)
        return code, out["text"]

    def rewrite(self, name, old, new):
        path = self.root / name / "SKILL.md"
        path.write_text(path.read_text(encoding="utf-8").replace(old, new, 1), encoding="utf-8")
        return path.read_bytes()

    def change_source(self, lines):
        save(self.source, {**loads(self.source.read_bytes()), "blocks": {"rule": lines}})

    def test_write_fills_every_skill_and_check_agrees(self):
        self.assertEqual(self.family("check")[0], 1)
        self.assertEqual(self.family("write")[0], 0)
        self.assertEqual(self.family("check"), (0, "IN_SYNC one rule\nIN_SYNC two rule\n"))
        text = (self.root / "one/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("First line\nsecond line\n<!-- /shared:rule -->\n\nOwn text.", text)

    def test_a_hand_edit_is_named_and_never_overwritten(self):
        self.family("write")
        edited = self.rewrite("two", "second line", "second line, edited")
        self.change_source(["Another first line"])
        code, said = self.family("check")
        self.assertEqual(code, 1)
        self.assertIn("STALE one rule", said)
        self.assertIn("HAND_EDITED two rule", said)
        untouched = (self.root / "one/SKILL.md").read_bytes()
        code, said = self.family("write")
        self.assertEqual(code, 1)
        self.assertIn("blocks.rule", said)
        self.assertEqual((untouched, edited), tuple((self.root / n / "SKILL.md").read_bytes() for n in ("one", "two")))

    def test_an_edit_carried_to_the_source_goes_to_the_others(self):
        self.family("write")
        self.rewrite("two", "second line", "second line, edited")
        self.change_source(["First line", "second line, edited"])
        self.assertEqual(self.family("write")[0], 0)
        self.assertEqual(self.family("check")[0], 0)
        self.assertIn("second line, edited", (self.root / "one/SKILL.md").read_text(encoding="utf-8"))

    def test_a_changed_source_is_stale(self):
        self.family("write")
        self.change_source(["Only line"])
        code, said = self.family("check")
        self.assertEqual((code, said.count("STALE"), "HAND_EDITED" in said), (1, 2, False))

    def test_what_cannot_run_exits_2_and_usage_exits_64(self):
        good = loads(self.source.read_bytes())
        for skills in ({"../out": ["rule"]}, {"/abs": ["rule"]}, {"three": ["rule"]}, {"one": ["other"]}):
            with self.subTest(skills):
                save(self.source, {**good, "skills": skills})
                self.assertEqual(self.family("check")[0], 2)
        save(self.source, good)
        self.rewrite("one", "<!-- /shared:rule -->", "")
        self.assertEqual(self.family("check")[0], 2)
        self.assertEqual(self.family("check", self.root / "absent.json")[0], 2)
        self.assertEqual(self.family("repair")[0], 64)


if __name__ == "__main__":
    unittest.main()
