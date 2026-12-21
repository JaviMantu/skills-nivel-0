import json
import sys
from pathlib import Path

EXIT = {'PASS': 0, 'FAIL': 1, 'NOT_RUN': 2, 'USAGE': 64}


class NotRun(Exception):
    pass


class Usage(Exception):
    pass


def read(path):
    p = Path(path)
    if not p.is_file():
        raise NotRun(f'not found: {p}')
    try:
        return p.read_text(encoding='utf-8-sig')
    except UnicodeDecodeError:
        raise NotRun(f'not UTF-8: {p}')


def items(text):
    return [line[2:].strip() for line in text.splitlines() if line.startswith('- ') and line[2:].strip()]


def main(step, check, usage, argv=None):
    argv = sys.argv[1:] if argv is None else argv
    try:
        findings = check(argv)
        out = {'step': step, 'status': 'FAIL' if findings else 'PASS', 'findings': findings}
    except Usage as exc:
        out = {'step': step, 'status': 'USAGE', 'usage': f'{usage}', 'error': str(exc)}
    except NotRun as exc:
        out = {'step': step, 'status': 'NOT_RUN', 'reason': str(exc)}
    print(json.dumps(out, ensure_ascii=False))
    return EXIT[out['status']]
