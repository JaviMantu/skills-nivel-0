import tempfile
import unittest
from pathlib import Path

from support import check, digest, encoded, finished_work, loads, save


def reseal(package):
    manifest = loads((package / "manifest.json").read_bytes())
    manifest["files"] = {n: digest((package / n).read_bytes()) for n in manifest["files"]}
    save(package / "manifest.json", manifest)
    return digest(encoded(manifest))


class Work(unittest.TestCase):

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name).resolve()
        self.work = self.folder / "work"

    def test_a_relative_work_folder_gives_the_same_verdict(self):
        finished_work(self.work, "approved-brief")
        said = {n: check(n, "work", cwd=self.folder) for n in (3, 4, 5, 6, 7, 8)}
        self.assertEqual({n: out["status"] for n, (_, out) in said.items()}, dict.fromkeys(said, "PASS"), said)

    def test_reviewed_code_runs_in_ci_with_the_consent_of_its_build(self):
        finished_work(self.work, "receipt")
        code, out = check(7, self.work)
        self.assertEqual((code, out["status"]), (0, "PASS"), out)

    def test_code_edited_after_its_build_has_no_consent(self):
        package = finished_work(self.work, "receipt")
        program = package / "extensions/source-proof.py"
        program.write_bytes(program.read_bytes() + b"open('ran', 'w')\n")
        report = self.work / "07-ci/test-report.json"
        save(report, {**loads(report.read_bytes()), "package_sha256": reseal(package)})
        code, out = check(7, self.work)
        self.assertEqual((code, out["status"]), (1, "FAIL"), out)
        self.assertIn("reviewed", " ".join(out["findings"]))


if __name__ == "__main__":
    unittest.main()
