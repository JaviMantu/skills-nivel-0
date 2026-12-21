#!/usr/bin/env python3
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_paso import check as check_step
from checks_common import Usage, main, read


def check(argv):
    if len(argv) != 1:
        raise Usage('one file: paso.md from step 3')
    return [f for f in check_step(read(argv[0])) if f.startswith(('missing part', 'input declared but never used'))]


if __name__ == '__main__':
    raise SystemExit(main('03-spec', check, 'check_03_spec.py <paso.md>'))
