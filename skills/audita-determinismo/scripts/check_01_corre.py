#!/usr/bin/env python3
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import subprocess

from checks_common import NotRun, Usage, main

HERE = Path(__file__).resolve().parent


def check(argv):
    if not argv or len(argv) > 2 or (len(argv) == 2 and argv[1] != '--run'):
        raise Usage('<skill folder> [--run]')
    run = subprocess.run([sys.executable, '-I', str(HERE / 'audit_skill.py'), *argv], capture_output=True, text=True)
    if run.returncode != 1 and '\n- P4 ' not in run.stdout:
        raise NotRun(f'audit_skill.py exited {run.returncode}: {run.stdout.strip()[-200:]}')
    return []


if __name__ == '__main__':
    raise SystemExit(main('01-corre', check, 'check_01_corre.py <skill folder> [--run]'))
