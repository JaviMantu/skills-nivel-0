import shutil
import tempfile
import unittest
from pathlib import Path

from support import ROOT, SCRIPTS, SIGNED, Person, build_skill, check, digest, drive, loads, planned, run, save, work_with_spec

DEMO = ROOT / "tests/intake/demo"


class Next(unittest.TestCase):

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.unresolved = Path(temporary.name)
        self.folder = self.unresolved.resolve()
        self.work = self.folder / "work"
        self.ledger = self.work / "02-intent/ledger"

    def intake(self, command, *args):
        return run(SCRIPTS / "intake.py", command, "--ledger", self.ledger, *args)

    def said(self, **changed):
        led = loads((DEMO / "ledger/ledger.json").read_bytes())
        given = {}
        for qid, a in led["answers"].items():
            given[qid] = {"value": a["value"], "basis": a["basis"]} if a["state"] == "answered" else {"state": a["state"]}
            files = led["evidence"].get(qid)
            if files:
                given[qid]["evidence"] = str(Path("evidence") / Path(files[0]["file"]).name)
        shutil.copytree(DEMO / "ledger/evidence", self.folder / "evidence", dirs_exist_ok=True)
        return save(self.folder / "said.json", {**given, **changed})

    def test_what_the_person_already_said_needs_one_call_and_no_question(self):
        code, out = drive(self.work, "--do")
        self.assertEqual((code, out["step"], len(out["turn"]["asks"])), (1, 2, 3), out)
        self.assertTrue(out["turn"]["fill_first"])
        code, out = self.intake("answers", "--from", self.said())
        self.assertEqual((code, out["next"]["status"]), (0, "PLAYBACK"), out)
        out = drive(self.work)[1]
        self.assertIn("confirm --sha256 " + out["turn"]["playback_sha256"], out["next"])
        self.assertEqual(self.intake("confirm", "--sha256", out["turn"]["playback_sha256"])[0], 0)
        out = drive(self.work, "--do")[1]
        self.assertEqual((out["step"], "todo.json" in out["next"]), (3, True), out)

    def test_a_value_can_be_read_from_its_file(self):
        drive(self.work, "--do")
        save(self.folder / "real.json", {"title": "Weekly"})
        source = save(self.folder / "said.json", {"input_example": {"evidence": "real.json"}})
        self.intake("answers", "--from", source)
        self.intake("answers", "--from", source)
        led = loads((self.ledger / "ledger.json").read_bytes())
        self.assertEqual(led["answers"]["input_example"], {"state": "answered", "basis": "document", "value": {"title": "Weekly"}})
        self.assertEqual(len(led["evidence"]["input_example"]), 1)

    def test_one_bad_answer_records_none_and_names_every_problem(self):
        drive(self.work, "--do")
        before = (self.ledger / "ledger.json").read_bytes()
        code, out = self.intake("answers", "--from", self.said(skill_name={"value": "Not A Name"}, extra={"value": "x"}))
        self.assertEqual((code, before), (1, (self.ledger / "ledger.json").read_bytes()))
        self.assertIn("skill_name", out["error"])
        self.assertIn("extra: unknown question", out["error"])

    def test_a_live_mandate_goes_from_the_ledger_to_the_spec_and_lists_what_to_sign(self):
        person = Person(self.folder, self.folder).grant().types()
        drive(self.work, "--do", env=person.env)
        answered = loads((DEMO / "ledger/ledger.json").read_bytes())["answers"]
        guessed = {q: {"value": a["value"], "basis": "assumption"} for q, a in answered.items()
                   if a["state"] == "answered" and q not in ("input_example", "output_example")}
        source = self.said(**guessed)
        self.assertEqual(self.intake("answers", "--from", source)[1]["next"]["asks"][0]["gap"][:16], "Assumption ratio")
        out = drive(self.work, "--do", env=person.env)[1]
        self.assertEqual((out["step"], out["did"]), (3, [2]), out)
        code, seen = check(2, self.work, env=person.env)
        self.assertEqual((code, seen["passed_under_mandate"]), (0, person.typed[-8:]))
        self.intake("answers", "--from", save(self.folder / "more.json", {"purpose": {"value": "Another purpose, changed later"}}))
        self.assertEqual(check(2, self.work, env=person.env)[0], 1)

    def approved(self, example):
        spec = work_with_spec(self.work, example)
        save(self.work / "approvals/04_approve_spec.json", {**SIGNED, "sha256": digest(spec.read_bytes())})
        return planned(self.work)

    def test_it_says_the_open_step_and_does_nothing_unasked(self):
        self.approved("receipt")
        code, out = drive(self.work)
        self.assertEqual((code, out["step"], out["owner"], out["did"]), (1, 6, "code", []), out)
        self.assertFalse((self.work / "06-build").exists())

    def test_code_waits_for_its_review_and_then_reaches_the_zip(self):
        self.approved("receipt")
        out = drive(self.work, "--do")[1]
        self.assertEqual((out["step"], "--allow-code" in " ".join(out["why"])), (6, True), out)
        out = drive(self.work, "--do", "--allow-code")[1]
        self.assertEqual((out["step"], out["did"]), (10, [6, 7, 8]), out)
        self.assertEqual(drive(self.work, "--do", "--allow-code")[1]["did"], [])

    def test_a_planned_case_that_fails_or_cannot_run_does_not_pass_ci(self):
        plan = self.approved("approved-brief")
        whole = loads(plan.read_bytes())
        for case, result in (({"name": "invented-name"}, "NOT_EXECUTED"),
                             ({"name": "wrong", "input": {}, "expect_status": "ERROR", "error_contains": "no such words"}, "FAIL")):
            with self.subTest(result):
                save(plan, {**whole, "cases": whole["cases"] + [{"steps": [], **case}]})
                out = drive(self.work, "--do")[1]
                self.assertEqual((out["step"], out["check"]), (7, "FAIL"), out)
                report = loads((self.work / "07-ci/test-report.json").read_bytes())
                self.assertEqual((report["verdict"], report["cases"][-1]["result"]), (result, result), report["cases"][-1])
        self.assertEqual(len(list((self.work / "06-build/superseded").iterdir())), 1)

    def test_a_stale_signature_of_a_person_is_never_replaced(self):
        self.approved("approved-brief")
        person = Person(self.folder, self.folder).grant().types()
        spec = self.work / "03-spec/spec.json"
        spec.write_bytes(spec.read_bytes() + b"\n")
        signed = (self.work / "approvals/04_approve_spec.json").read_bytes()
        out = drive(self.work, "--do", env=person.env)[1]
        self.assertEqual((out["step"], (self.work / "approvals/04_approve_spec.json").read_bytes()), (4, signed), out)

    def test_a_link_at_the_root_of_the_disk_is_followed_and_any_other_is_refused(self):
        spec = ROOT / "examples/approved-brief/spec.json"
        build_skill(spec, self.unresolved / "out/demo-approved-brief")
        (self.folder / "link").symlink_to(self.folder / "out", target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "Symlink"):
            build_skill(spec, self.folder / "link/other/demo-approved-brief")


if __name__ == "__main__":
    unittest.main()
