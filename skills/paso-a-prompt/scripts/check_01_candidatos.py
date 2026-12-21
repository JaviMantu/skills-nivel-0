#!/usr/bin/env python3
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from checks_common import Usage, items, main, read


def check(argv):
    if len(argv) != 1:
        raise Usage('one file: the candidate list of step 1')
    lines = items(read(argv[0]))
    if not lines:
        return ['no candidate inputs: write one line per word that asks for data without saying where']
    return [f'candidate without the phrase it comes from: {line}' for line in lines if '«' not in line]


if __name__ == '__main__':
    raise SystemExit(main('01-candidatos', check, 'check_01_candidatos.py <candidatos.md>'))
