#!/usr/bin/env python3
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import re

from checks_common import Usage, main, read

CODE = re.compile(r'^[A-Z]\d+\b')


def check(argv):
    if len(argv) != 2:
        raise Usage('<respuesta.md> <audit output>')
    answer, audit = read(argv[0]), read(argv[1])
    codes = sorted({m.group(0) for line in audit.splitlines() for m in [CODE.match(line.strip().removeprefix('- '))] if m})
    rows = [line for line in answer.splitlines() if line.startswith('|')]
    missing = [f'finding {code} has no row in the table' for code in codes if not any(f'| {code} ' in row for row in rows)]
    cells = [row.strip('|').split('|')[0].strip() for row in rows]
    extra = [f'row {cell} is not a code the script gave: an observation goes outside the table' for cell in cells if CODE.match(cell) and cell not in codes]
    return missing + extra


if __name__ == '__main__':
    raise SystemExit(main('03-entrega', check, 'check_03_entrega.py <respuesta.md> <audit output>'))
