#!/usr/bin/env python3
import sys
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from runtime import cli
if __name__ == "__main__":
    sys.argv[1:1] = ["check-step", "@@STEP@@"]
    raise SystemExit(cli())
