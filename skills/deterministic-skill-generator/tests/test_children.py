import re
import tempfile
import unittest
from pathlib import Path

from support import AUDITOR, EXAMPLES, build_example, defects, digest, encoded, run, save, verify
from child_steps import described


@unittest.skipUnless(AUDITOR.is_file(), "NOT_RUN: audita-determinismo is not installed next to this skill")
class Children(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory()
        cls.children = {n: build_example(n, Path(cls.temporary.name).resolve()) for n in EXAMPLES}

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def test_the_auditor_finds_nothing_to_fix_in_any_generated_example(self):
        self.assertEqual({n: defects(p) for n, p in self.children.items()}, {n: [] for n in EXAMPLES})

    def test_a_step_with_an_empty_input_or_an_empty_end_turns_the_auditor_red(self):
        folder = Path(self.temporary.name).resolve() / "mutants/demo-approved-brief"
        build_example("approved-brief", folder.parent)
        skill = folder / "SKILL.md"
        text = skill.read_text(encoding="utf-8")
        steps = re.findall(r"(?ms)^## \d+ .*?(?=^## )", text)
        self.assertEqual(len(steps), 8)
        for step in steps:
            mutants = [re.sub(r"(?m)^E: .*$", "E: it is good.", step)]
            if "Expected inputs: none" not in step:
                mutants.append(re.sub(r"Expected inputs: .*", "Expected inputs: " + ", ".join(
                    dict.fromkeys(re.findall(r"\{\{\w+\}\}", step))) + ".", step))
            for mutant in mutants:
                skill.write_text(text.replace(step, mutant), encoding="utf-8")
                self.assertTrue([said for said in defects(folder) if said.startswith("P3")], mutant)

    def test_without_its_failing_cases_the_auditor_is_red(self):
        folder = build_example("approved-brief", Path(self.temporary.name).resolve() / "weak")
        save(folder / "evals/cases.json", [])
        self.assertTrue([said for said in defects(folder) if said.startswith("E1")])


class Shipped(unittest.TestCase):

    def test_the_selftest_of_a_child_runs_its_evals_with_the_consent_for_its_code(self):
        with tempfile.TemporaryDirectory() as temporary:
            child = build_example("receipt", Path(temporary).resolve())
            package = digest(encoded(verify(child)))
            self.assertEqual(run(child / "scripts/selftest.py")[0], 1)
            code, out = run(child / "scripts/selftest.py", "--allow-code", package)
            self.assertEqual((code, out["status"]), (0, "PASS"), out)
            save(child / "evals/cases.json", [])
            self.assertEqual(run(child / "scripts/selftest.py", "--allow-code", package)[0], 1)

    def test_a_description_gets_the_when_and_the_boundary_it_lacks(self):
        activation = {"should_trigger": ["Saca los acuerdos"], "should_not_trigger": ["Resume la reunión completa", "Agenda otra"]}
        for text, expected in (
                ("Ordena los acuerdos de un acta.", "Ordena los acuerdos de un acta. Se usa cuando piden «Saca los acuerdos». No sirve para «Agenda otra»."),
                ("Sorts the notes. Use when asked. Not for chats.", "Sorts the notes. Use when asked. Not for chats.")):
            self.assertEqual(described({"description": text, "activation": activation}), expected)
        self.assertIn("No sirve para", described({"description": "Ordena los acuerdos de la lista. " * 6, "activation": activation}))


if __name__ == "__main__":
    unittest.main()
