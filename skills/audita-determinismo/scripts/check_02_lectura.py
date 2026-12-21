#!/usr/bin/env python3
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from checks_common import Usage, items, main, read


def check(argv):
    if len(argv) != 1:
        raise Usage('one file: the observations of step 2')
    lines = items(read(argv[0]))
    findings = [] if len(lines) == 4 else [f'{len(lines)} observations: write one line for each of the four questions']
    return findings + [f'observation not marked as a reading: {line}' for line in lines
                       if not line.lower().startswith(('lectura:', 'reading:', 'sin observación', 'no observation'))]


if __name__ == '__main__':
    raise SystemExit(main('02-lectura', check, 'check_02_lectura.py <observaciones.md>'))
