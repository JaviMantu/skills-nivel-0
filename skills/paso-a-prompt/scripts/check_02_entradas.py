#!/usr/bin/env python3
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_paso import TO_READ, check as check_step
from checks_common import NotRun, Usage, items, main, read

FRAME = 'Quién: modelo\nEntradas esperadas:\n{lines}\nS · Situación: {uses}\n'


def check(argv):
    if len(argv) != 1:
        raise Usage('one file: the expected-input lines of step 2')
    lines = [f'- {line}' for line in items(read(argv[0]))]
    if not lines:
        return ['no expected inputs: one line per input, with its origin and what to do if it is missing']
    uses = ' '.join(line.split(':', 1)[0][2:] for line in lines)
    findings = check_step(FRAME.format(lines='\n'.join(lines), uses=uses))
    findings = [f for f in findings if f.startswith('input')]
    if not findings:
        raise NotRun(TO_READ)
    return findings


if __name__ == '__main__':
    raise SystemExit(main('02-entradas', check, 'check_02_entradas.py <entradas.md>'))
