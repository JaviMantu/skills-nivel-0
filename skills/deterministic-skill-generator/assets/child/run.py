#!/usr/bin/env python3
import sys
sys.dont_write_bytecode = True
from pathlib import Path
# Works under `python3 -I`, which drops the script folder from sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from runtime import cli
if __name__ == "__main__":
    raise SystemExit(cli())
