#!/usr/bin/env python3
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_paso import TO_READ, check as check_step
from checks_common import NotRun, Usage, main, read


def check(argv):
    if len(argv) not in (1, 3) or (len(argv) == 3 and argv[1] != '--skill'):
        raise Usage('paso.md [--skill <folder>]')
    skill = Path(argv[2]) if len(argv) == 3 else None
    findings = check_step(read(argv[0]), skill)
    if not findings:
        raise NotRun(TO_READ)
    return findings


if __name__ == '__main__':
    raise SystemExit(main('04-comprueba', check, 'check_04_comprueba.py <paso.md> [--skill <folder>]'))
