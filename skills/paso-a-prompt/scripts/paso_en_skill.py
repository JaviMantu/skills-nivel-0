#!/usr/bin/env python3
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_paso import TO_READ, check, spans  # noqa: E402

USAGE = ('usage: paso_en_skill.py take <SKILL.md> <n> [--out <paso.md>]   prints or writes step n with its heading\n'
         '       paso_en_skill.py put <SKILL.md> <n> <paso.md>            replaces only step n, unless a part is missing or empty\n'
         'exits 0 done, 1 the step fails and nothing is written, 2 file or step missing, 64 usage')


class NotRun(Exception):
    pass


def load(path):
    try:
        return path.read_bytes().decode('utf-8')
    except UnicodeDecodeError:
        raise NotRun(f'not UTF-8: {path}')
    except OSError as error:
        raise NotRun(f'cannot read {path}: {error.strerror}')


def bounds(text, number, path):
    found = [(start, end) for n, start, end in spans(text) if n == number]
    if len(found) != 1:
        raise NotRun(f'{path} has {len(found)} steps with number {number}, not 1')
    start, end = found[0]
    return start, start + len(text[start:end].rstrip())


def take(path, number, out):
    text = load(path)
    start, end = bounds(text, number, path)
    step = text[start:end] + '\n'
    if out is None:
        sys.stdout.write(step)
    else:
        save(out, step)
        print(f'step {number} written to {out}')
    return 0


def save(path, text):
    try:
        path.write_bytes(text.encode('utf-8'))
    except OSError as error:
        raise NotRun(f'cannot write {path}: {error.strerror}')


def replaced(text, number, path, step):
    start, end = bounds(text, number, path)
    step = step.lstrip('\ufeff').strip().replace('\r\n', '\n')
    if '\r\n' in text:
        step = step.replace('\n', '\r\n')
    whole = text[:start] + step + text[end:]
    before = [n for n, _, _ in spans(text)]
    after = spans(whole)
    same = [n for n, _, _ in after] == before and whole[start:].startswith(step) and (number, start) in [(n, s) for n, s, _ in after]
    return step, whole if same and bounds(whole, number, path) == (start, start + len(step)) else None


def put(path, number, source):
    step, whole = replaced(load(path), number, path, load(source))
    findings = check(step, path.resolve().parent)
    if whole is None:
        findings.append(f'{source} must hold step {number} and only it, with its heading «## {number} · <name>»')
    if findings:
        print('\n'.join(['verdict: FAIL', *[f'- {f}' for f in findings]]))
        return 1
    save(path, whole)
    print(f'step {number} replaced in {path}, not approved: {TO_READ}')
    return 0


def main(argv):
    args = argv[1:]
    known = len(args) >= 3 and re.fullmatch(r'\d+', args[2])
    try:
        if known and args[0] == 'take' and (len(args) == 3 or (len(args) == 5 and args[3] == '--out' and Path(args[4]).resolve() != Path(args[1]).resolve())):
            return take(Path(args[1]), int(args[2]), Path(args[4]) if len(args) == 5 else None)
        if known and args[0] == 'put' and len(args) == 4:
            return put(Path(args[1]), int(args[2]), Path(args[3]))
    except NotRun as error:
        print(f'verdict: NOT_RUN\n- {error}')
        return 2
    print(USAGE)
    return 64


if __name__ == '__main__':
    sys.exit(main(sys.argv))
