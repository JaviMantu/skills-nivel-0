#!/usr/bin/env python3
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import re

from checks_common import Usage, main, read

CODE = re.compile(r'^[A-Z]\d+\b')
OF_STEP = re.compile(r'^- (P\d) step (\d+)\b', re.M)
LEAVING = re.compile(r'\bstep (\d+) \(')
READING = re.compile(r'^\|\s*\**(?:reading|lectura|leitura)\b', re.I)


def names_step(row, number):
    return bool(re.search(rf'\|\s*{number}\s*\||\b(?:steps?|pasos?|passos?)\s+(?:\d+(?:\s*,\s*|\s+(?:and|y|e)\s+))*{number}\b', row, re.I))


def step_problems(rows, audit):
    person = next((line for line in audit.splitlines() if line.startswith('person: ')), '')
    lost = [f'finding {code} of step {n} has no row that names the step' for code, n in sorted(set(OF_STEP.findall(audit)))
            if not any(f'| {code} ' in row and names_step(row, n) for row in rows)]
    return lost + [f'step {n} sends, publishes, pays or deletes and has no Reading row that names it' for n in LEAVING.findall(person)
                   if not any(READING.match(row) and names_step(row, n) for row in rows)]


def check(argv):
    if len(argv) != 2:
        raise Usage('<respuesta.md> <audit output>')
    answer, audit = read(argv[0]), read(argv[1])
    codes = sorted({m.group(0) for line in audit.splitlines() if line.startswith('- ') for m in [CODE.match(line[2:])] if m})
    rows = [line for line in answer.splitlines() if line.startswith('|')]
    missing = [f'finding {code} has no row in the table' for code in codes if not any(f'| {code} ' in row for row in rows)]
    cells = [row.strip('|').split('|')[0].strip() for row in rows]
    extra = [f'row {cell} is not a code the script gave: mark an observation as Reading' for cell in cells if CODE.match(cell) and cell not in codes]
    return missing + step_problems(rows, audit) + extra


if __name__ == '__main__':
    raise SystemExit(main('03-entrega', check, 'check_03_entrega.py <respuesta.md> <audit output>'))
