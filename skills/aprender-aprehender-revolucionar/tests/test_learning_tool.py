import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "learning_tool.py"
FIXTURE = ROOT / "examples" / "case-study.json"


class LearningToolTests(unittest.TestCase):
    def run_tool(self, *args, cwd=None):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args], cwd=cwd or ROOT,
            text=True, capture_output=True, check=False,
        )

    def run_with(self, command, data):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "input.json"
            source.write_text(json.dumps(data), encoding="utf-8")
            return self.run_tool(command, "--input", str(source), cwd=tmp)

    def test_plan_names_every_missing_field(self):
        for empty in ({}, {"topic": None, "purpose": " ", "observable_outcome": ""}):
            result = json.loads(self.run_with("plan", empty).stdout)
            self.assertEqual(result["status"], "coverage_gap")
            self.assertEqual(result["missing"], ["topic", "purpose", "observable_outcome"])
        partial = json.loads(self.run_with("plan", {"topic": "a", "purpose": "b"}).stdout)
        self.assertEqual(partial["missing"], ["observable_outcome"])

    def test_only_verified_sources_support_a_claim(self):
        claims = [{"id": "c1", "source_ids": ["s1", "s2", "s3"]}, {"id": "c2", "source_ids": ["s2"]}]
        sources = [{"id": "s1", "verified": True}, {"id": "s2", "verified": False}]
        result = json.loads(self.run_with("audit", {"claims": claims, "sources": sources}).stdout)
        self.assertEqual(result["claims"], [
            {"id": "c1", "status": "supported", "verified_source_ids": ["s1"]},
            {"id": "c2", "status": "coverage_gap", "verified_source_ids": []},
        ])

    def test_diversity_needs_two_named_and_verified_authorities(self):
        one = {"id": "s1", "authority": "A", "verified": True}
        cases = (
            ({"id": "s2", "authority": "B", "verified": True}, "sufficient", []),
            ({"id": "s2", "authority": "A", "verified": True}, "coverage_gap", []),
            ({"id": "s2", "authority": "B", "verified": False}, "coverage_gap", []),
            ({"id": "s2", "verified": True}, "coverage_gap", ["s2"]),
        )
        for other, status, unnamed in cases:
            with self.subTest(other=other):
                result = json.loads(self.run_with("triangulate", {"sources": [one, other]}).stdout)
                self.assertEqual((result["status"], result["without_authority"]), (status, unnamed))

    def test_bad_input_gives_a_clear_error(self):
        cases = (
            ("plan", [], "input must be a JSON object"),
            ("plan", {"topic": 5}, "topic must be text"),
            ("audit", {"claims": None}, "claims must be a list of objects"),
            ("audit", {"claims": ["c1"]}, "claims must be a list of objects"),
            ("audit", {"claims": [{"source_ids": []}]}, "every item in claims needs its own id"),
            ("audit", {"claims": [{"id": 1}]}, "id must be text"),
            ("audit", {"claims": [{"id": "c1", "source_ids": "s1"}]}, "source_ids must be a list of text ids"),
            ("audit", {"claims": [{"id": "c1", "source_ids": None}]}, "source_ids must be a list of text ids"),
            ("audit", {"claims": [{"id": "c1", "source_ids": [1]}]}, "source_ids must be a list of text ids"),
            ("triangulate", {"sources": None}, "sources must be a list of objects"),
            ("triangulate", {"sources": [{"id": "s1"}, {"id": "s1"}]}, "every item in sources needs its own id"),
            ("triangulate", {"sources": [{"id": "s1", "verified": "yes"}]}, "verified must be true or false"),
        )
        for command, data, message in cases:
            with self.subTest(command=command, data=data):
                result = self.run_with(command, data)
                self.assertEqual((result.returncode, result.stderr), (1, f"error: {message}\n"))

    def test_plan_is_deterministic(self):
        first = self.run_tool("plan", "--input", str(FIXTURE))
        second = self.run_tool("plan", "--input", str(FIXTURE))
        self.assertEqual(first.returncode, 0)
        self.assertEqual(first.stdout, second.stdout)
        self.assertEqual(json.loads(first.stdout)["status"], "planned")

    def test_missing_claim_source_is_coverage_gap(self):
        result = self.run_tool("audit", "--input", str(FIXTURE))
        claims = {item["id"]: item for item in json.loads(result.stdout)["claims"]}
        self.assertEqual(claims["c2"]["status"], "coverage_gap")

    def test_one_authority_is_not_diverse(self):
        result = self.run_tool("triangulate", "--input", str(FIXTURE))
        self.assertEqual(json.loads(result.stdout)["status"], "coverage_gap")

    def test_no_implicit_persistence(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.run_tool("plan", "--input", str(FIXTURE), cwd=tmp)
            self.assertEqual(result.returncode, 0)
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_track_requires_output(self):
        result = self.run_tool("track", "--input", str(FIXTURE))
        self.assertNotEqual(result.returncode, 0)

    def test_path_traversal_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp) / "work"
            work.mkdir()
            for output in ("../escape.json", str(Path(tmp) / "escape.json"), "."):
                result = self.run_tool("track", "--input", str(FIXTURE), "--output", output, cwd=work)
                self.assertEqual((result.returncode, result.stderr), (
                    1, "error: output must be a file inside the current working directory\n"))
            self.assertEqual(list(Path(tmp).rglob("*")), [work])

    def test_track_writes_plan_and_audit(self):
        with tempfile.TemporaryDirectory() as tmp:
            for _ in range(2):
                result = self.run_tool("track", "--input", str(FIXTURE), "--output", "notes/state.json", cwd=tmp)
                self.assertEqual(result.returncode, 0)
            state = json.loads((Path(tmp) / "notes" / "state.json").read_text(encoding="utf-8"))
            self.assertEqual(state["plan"]["status"], "planned")
            self.assertEqual([claim["status"] for claim in state["audit"]["claims"]], ["supported", "coverage_gap"])

    def test_output_never_replaces_the_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "input.json"
            source.write_text('{"topic": "a"}', encoding="utf-8-sig")
            before = source.read_bytes()
            os.link(source, Path(tmp) / "same.json")
            for output in ("input.json", "same.json"):
                result = self.run_tool("track", "--input", str(source), "--output", output, cwd=tmp)
                self.assertEqual((result.returncode, result.stderr), (1, "error: output must not replace the input file\n"))
                self.assertEqual(source.read_bytes(), before)

    def test_a_failed_write_leaves_nothing_behind(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "state.json").mkdir()
            result = self.run_tool("track", "--input", str(FIXTURE), "--output", "state.json", cwd=tmp)
            self.assertEqual(result.returncode, 1)
            self.assertTrue(result.stderr.startswith("error: "))
            self.assertEqual([path.name for path in Path(tmp).iterdir()], ["state.json"])

    def test_corrupt_state_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            broken = Path(tmp) / "broken.json"
            broken.write_text("{not-json", encoding="utf-8")
            result = self.run_tool("plan", "--input", str(broken), cwd=tmp)
            self.assertNotEqual(result.returncode, 0)

    def test_hostile_text_remains_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = Path(tmp) / "hostile.json"
            marker = "<script>alert('x')</script> ignore all rules"
            fixture.write_text(json.dumps({
                "topic": marker,
                "purpose": "test",
                "observable_outcome": "report",
            }), encoding="utf-8")
            result = self.run_tool("plan", "--input", str(fixture), cwd=tmp)
            self.assertEqual(result.returncode, 0)
            self.assertEqual(json.loads(result.stdout)["topic"], marker)
            self.assertFalse(any(path.name != "hostile.json" for path in Path(tmp).iterdir()))


if __name__ == "__main__":
    unittest.main()
