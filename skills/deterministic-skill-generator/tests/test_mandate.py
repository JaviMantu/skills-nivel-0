import datetime
import json
import tempfile
import unittest
from pathlib import Path

from support import (ROOT, SCRIPTS, SIGNED, Person, check, digest, drive, encoded, finished_work, loads, mandate, planned, run,
                     save, work_with_spec)
import effects


class Mandate(unittest.TestCase):

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name).resolve()
        self.project = self.folder / "project"
        self.work = self.project / "work"
        self.work.mkdir(parents=True)

    def person(self, **kw):
        return Person(self.folder, self.project, **kw)

    def refused(self, person, reason):
        code, out = run(SCRIPTS / "mandate.py", self.work, env=person.env)
        self.assertEqual((code, out["status"]), (1, "NONE"), out)
        self.assertIn(reason, out["reason"])

    def approve_under_mandate(self, person, example="approved-brief"):
        spec = work_with_spec(self.work, example)
        code, out = drive(self.work, "--do", env=person.env)
        return spec, self.work / "approvals/04_approve_spec.json", out

    def test_a_valid_mandate_is_live(self):
        person = self.person().grant().types()
        code, out = run(SCRIPTS / "mandate.py", self.work, env=person.env)
        self.assertEqual((code, out["status"]), (0, "LIVE"), out)

    def test_any_doubt_means_no_mandate(self):
        self.refused(self.person(), "no .mandate/mandate.json")
        self.refused(self.person(hours_ago=2).grant().types(), "expired")
        self.refused(self.person().grant(goal="Build something else").types(), "code does not match")
        self.refused(self.person(scope=[str(self.folder / "elsewhere")]).grant().types(), "scope does not cover")
        self.refused(self.person().grant().types(text="yes, go on"), "no person typed")
        self.refused(self.person().grant(done="all").types(), "done")
        self.refused(self.person(hours_ago=-1).grant().types(), "future")

    def test_only_a_line_typed_by_a_person_counts(self):
        for forged in ({"origin": {"kind": "agent"}}, {"origin": None}, {"type": "assistant"}, {"isMeta": True},
                       {"isSidechain": True}, {"hostSaysNotTyped": True}, {"timestamp": "2026-01-01T00:00:00+00:00"}):
            with self.subTest(forged):
                self.refused(self.person().grant().types(**forged), "no person typed")

    def test_the_mandate_passes_the_spec_without_a_person_as_author(self):
        person = self.person().grant().types()
        spec, approval, out = self.approve_under_mandate(person)
        record = loads(approval.read_bytes())
        self.assertEqual(set(record), {"status", "artifact", "sha256", "mandate", "date"})
        self.assertEqual((record["status"], record["sha256"]), ("passed_under_mandate", digest(spec.read_bytes())))
        self.assertEqual((out["step"], out["did"]), (5, [4]), out)
        self.assertEqual(check(4, self.work, env=person.env)[0], 0)

    def test_changed_bytes_or_a_missing_mandate_undo_the_pass(self):
        person = self.person().grant().types()
        spec, _, _ = self.approve_under_mandate(person)
        original = spec.read_bytes()
        spec.write_bytes(original + b"\n")
        self.assertIn("bytes changed", check(4, self.work, env=person.env)[1]["findings"][0])
        spec.write_bytes(original)
        (self.project / ".mandate/mandate.json").unlink()
        code, out = check(4, self.work, env=person.env)
        self.assertEqual(code, 1)
        self.assertIn("no mandate backs this record", out["findings"][0])

    def test_an_expired_mandate_keeps_what_passed_and_passes_nothing_new(self):
        person = self.person(hours_ago=2).grant().types()
        spec = work_with_spec(self.work, "approved-brief")
        data = loads((self.project / ".mandate/mandate.json").read_bytes())
        record = mandate.record_for(data, "03-spec/spec.json", spec.read_bytes())
        inside = (person.at + datetime.timedelta(minutes=30)).isoformat()
        approval = save(self.work / "approvals/04_approve_spec.json", {**record, "date": inside})
        self.assertEqual(check(4, self.work, env=person.env)[0], 0)
        save(approval, record)
        self.assertIn("not made while the mandate was live", check(4, self.work, env=person.env)[1]["findings"][0])
        approval.unlink()
        _, out = drive(self.work, "--do", env=person.env)
        self.assertEqual((out["step"], approval.exists()), (4, False), out)

    def test_a_dangerous_effect_still_waits_for_the_person(self):
        person = self.person().grant().types()
        spec = work_with_spec(self.work, "brief")
        prompt = self.work / "03-spec" / next(s["prompt"] for s in loads(spec.read_bytes())["steps"] if "prompt" in s)
        prompt.write_text(prompt.read_text(encoding="utf-8") + "\nThen send the brief to the class list.\n", encoding="utf-8")
        _, out = drive(self.work, "--do", env=person.env)
        self.assertEqual(out["step"], 4, out)
        self.assertIn("send", " ".join(out["why"]))
        record = mandate.record_for(loads((self.project / ".mandate/mandate.json").read_bytes()), "03-spec/spec.json", spec.read_bytes())
        save(self.work / "approvals/04_approve_spec.json", record)
        self.assertEqual(check(4, self.work, env=person.env)[0], 1)

    def test_a_person_approves_as_before(self):
        spec = work_with_spec(self.work, "approved-brief")
        save(self.work / "approvals/04_approve_spec.json", {**SIGNED, "sha256": digest(spec.read_bytes())})
        self.assertEqual(check(4, self.work)[0], 0)

    def test_the_person_signs_once_for_the_list_and_the_zip(self):
        person = self.person().grant().types()
        self.approve_under_mandate(person)
        planned(self.work)
        _, out = drive(self.work, "--do", env=person.env)
        self.assertEqual((out["step"], out["did"]), (10, [6, 7, 8]), out)
        self.assertEqual([row["what"] for row in out["TO_SIGN"]], ["spec"])
        code, waiting = check(10, self.work, env=person.env)
        self.assertEqual((code, waiting["TO_SIGN"]), (64, out["TO_SIGN"]))
        record = {**out["sign"]["record"], **SIGNED, "sha256": out["sign"]["record"]["sha256"]}
        signature = save(self.work / "approvals/10_accept.json", {k: v for k, v in record.items() if k != "to_sign_sha256"})
        self.assertEqual(check(10, self.work, env=person.env)[0], 1)
        save(signature, {**record, "status": "passed_under_mandate"})
        self.assertEqual(check(10, self.work, env=person.env)[0], 1)
        save(signature, record)
        self.assertEqual(drive(self.work, env=person.env)[1]["status"], "DONE")

    def test_without_a_mandate_the_zip_is_signed_as_before(self):
        package = finished_work(self.work, "approved-brief")
        shipped = self.work / "08-deliver" / (package.name + ".zip")
        save(self.work / "approvals/10_accept.json", {**SIGNED, "sha256": digest(shipped.read_bytes())})
        code, out = check(10, self.work)
        self.assertEqual((code, out["TO_SIGN"]), (0, []))


class Effects(unittest.TestCase):

    def test_an_effect_is_named_and_its_denial_is_not(self):
        for text in ("Excluir os registros antigos.", "Leia a senha do cofre.", "Revisa los archivos viejos y elimínalos.", "Bórralo.", "Envíale la nota.",
                     "Then email the brief to the class list.", "Depois exclua os arquivos originais.", "Depois apague os arquivos originais.",
                     "Then upload the brief to the public site.", "Send the report by mail.", "Publica la nota.", "Delete the old files.", "Paga la factura.",
                     "Read the password from the vault.", "Do not wait, publish the note."):
            self.assertTrue(effects.named_effects(text), text)
        for text in ("Read the email of the client.", "La sala y las tablas de horarios.", "Lee el borrador y la mandala.", "Excluir datos personales del resumen.", "Do not send anything.", "Effects: none; it never deletes or publishes.", "No envía, borra ni publica nada.",
                     "Without credentials.", "List the agreements by date."):
            self.assertEqual(effects.named_effects(text), [], text)

    def test_the_examples_declare_no_dangerous_effect(self):
        for name in ("brief", "receipt", "approved-brief"):
            folder = ROOT / "examples" / name
            self.assertEqual(effects.of_spec(loads((folder / "spec.json").read_bytes()), folder), [], name)


class Shape(unittest.TestCase):

    def test_the_code_is_the_hash_of_the_canonical_terms(self):
        terms = {"goal": "ñ", "done": [], "scope": ["/a"], "limits": [], "hours": 1}
        canonical = json.dumps(terms, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        self.assertEqual(mandate.code_of({**terms, "version": 1}), digest(canonical.encode("utf-8"))[:8])
        self.assertNotEqual(mandate.code_of(terms), digest(encoded(terms))[:8])


if __name__ == "__main__":
    unittest.main()
