#!/usr/bin/env python3
import sys
import unittest
from pathlib import Path

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    tests = unittest.defaultTestLoader.discover(str(Path(__file__).resolve().parents[1] / "tests"))
    passed = tests.countTestCases() > 0 and unittest.TextTestRunner(stream=sys.stdout, verbosity=0).run(tests).wasSuccessful()
    print("selftest: PASS" if passed else "selftest: FAIL", flush=True)
    raise SystemExit(0 if passed else 1)
