import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_paso import BLANK, FENCE, QUOTED, RITUALS, check as check_step, read  # noqa: E402

MAX_NAME = 64
MAX_DESCRIPTION = 1024
MAX_BODY_LINES = 500
WHEN = re.compile(r'\b(se usa cuando|úsala cuando|úsalo cuando|usa esta skill cuando|use when|use it when|used when|'
                  r'use this skill when|use quando|use-a quando|usa-se quando|usada quando|use esta skill quando|'
                  r'utilise-la quand|utilisez-la quand|utilisée quand|à utiliser quand|à utiliser lorsque|'
                  r'utilisez cette skill quand)\b', re.I)
BOUNDARY = re.compile(r'\b(no sirve|no usar|no la uses|no lo uses|no es para|not for|do not use|don\'t use|não serve|'
                      r'pas pour)\b', re.I)
PATH = re.compile(r'(?<![\w:/.])((?:\.\.?/)*(?:scripts|references|examples|evals|assets|fixtures)/[\w./-]*\w)(?![\w*])')
STEP = re.compile(r'^(#{2,3})\s+(?:Paso\s+|Step\s+|Passo\s+|Etapa\s+)?(\d+)\b.*$', re.M)
HEADING = re.compile(r'^(#{1,6})\s', re.M)
FAILING = {'FAIL', 'NOT_RUN'}
UNREADABLE = {'S0', 'S3'}
MAX_DEPTH = 64
COMPACT = re.compile(r'^S: ', re.M)
COMPACT_PARTS = {'who': r'(?m)^Who:', 'expected inputs': r'Expected inputs:', 'situation (S)': r'(?<![\w`])S: ',
                 'purpose (P)': r'(?<![\w`])P: ', 'expectations (E)': r'(?<![\w`])E: ', 'context (C)': r'(?<![\w`])C: '}


def frontmatter(text):
    m = re.match(r'^---\n(.*?)\n---\n?(.*)$', text, re.S)
    if not m:
        return None, text
    fields, key = {}, None
    for line in m.group(1).splitlines():
        k, sep, v = line.partition(':')
        if sep and line[:1] not in (' ', '\t') and re.fullmatch(r'[\w-]+', k.strip()):
            key = k.strip()
            fields[key] = '' if v.strip() in ('>', '>-', '|', '|-') else v.strip().strip('"\'')
        elif key and line[:1] in (' ', '\t'):
            fields[key] = (fields[key] + ' ' + line.strip()).strip()
    return fields, m.group(2)


def depth(node):
    deepest, stack = 0, [(node, 1)]
    while stack:
        item, level = stack.pop()
        deepest = max(deepest, level)
        children = item.values() if isinstance(item, dict) else item if isinstance(item, list) else ()
        stack.extend((child, level + 1) for child in children)
    return deepest


def expected_verdicts(path):
    try:
        cases = json.loads(read(path)[0] or '')
    except ValueError:
        return set()
    if depth(cases) > MAX_DEPTH:
        raise RecursionError(path)
    cases = cases if isinstance(cases, list) else [cases]
    return {'FAIL' if 'error_contains' in c else str(c.get('espera', c.get('expect', ''))).strip().upper()
            for c in cases if isinstance(c, dict)}


def evals_ok(folder):
    return any(expected_verdicts(f) & FAILING for d in ('evals', 'tests') if (folder / d).is_dir() for f in (folder / d).rglob('*.json'))


def selftest_ok(folder):
    others = [re.escape(f.stem) for f in (folder / 'scripts').glob('*.py') if f.name != 'selftest.py']
    selftest = folder / 'scripts' / 'selftest.py'
    if selftest.is_file():
        code = read(selftest)[0] or ''
        runs = any(re.search(rf'\b(import|from)\s+{stem}\b', code) or ('subprocess' in code and re.search(rf'\b{stem}\.py\b', code))
                   for stem in others)
        return 'evals' in code and runs
    gate = folder / 'scripts' / 'check.sh'
    code = read(gate)[0] or '' if gate.is_file() else ''
    return any(re.search(rf'\b{stem}\.py"?\s+selftest\b', code) for stem in others)


def run_selftest(folder):
    script = folder / 'scripts' / 'selftest.py'
    try:
        p = subprocess.run([sys.executable, str(script.resolve())], cwd=folder.resolve(), capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        return 'timed out after 120 s'
    return None if p.returncode == 0 else f'exit {p.returncode}: {(p.stdout + p.stderr).strip().splitlines()[-1:]}'


def loose_colons(text):
    head = text.partition('\n---')[0].splitlines()[1:]
    return [('D5', f'header value of «{k}» has a colon and no quotes', 'put the value in double quotes')
            for k, sep, v in (line.partition(': ') for line in head if line[:1] not in (' ', '\t'))
            if v.strip()[:1] not in ('"', "'") and ': ' in v]


def audit_front(folder, fields):
    findings = []
    name, description = fields.get('name', ''), fields.get('description', '')
    if not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', name) or len(name) > MAX_NAME:
        findings.append(('N1', f'name «{name}» is not kebab-case up to {MAX_NAME} characters', 'use lowercase words joined by hyphens'))
    elif name != folder.resolve().name:
        findings.append(('N2', f'name «{name}» differs from folder «{folder.resolve().name}»', 'rename one so both match'))
    if not description:
        return findings + [('D1', 'empty description', 'say what it does, when to use it and when not')]
    if len(description) > MAX_DESCRIPTION or '<' in description or '>' in description:
        findings.append(('D2', f'description has {len(description)} characters or angle brackets', f'keep it under {MAX_DESCRIPTION} characters, no < >'))
    if not WHEN.search(description):
        findings.append(('D3', 'description does not say when to use the skill', 'add «Se usa cuando …» with the words people say'))
    if not BOUNDARY.search(description):
        findings.append(('D4', 'description does not say when not to use it', 'add «No sirve para … (usa <otra skill>)»'))
    return findings


def compact_problems(step):
    missing = [f'missing part: {k}' for k, p in COMPACT_PARTS.items() if not re.search(p, step)]
    line = re.search(r'Expected inputs:([^\n]*)', step)
    declared = {n.strip() for n in BLANK.findall(line.group(1))} if line else set()
    used = {n.strip() for n in BLANK.findall(step)}
    return missing + [f'input without declaration in expected inputs: {{{{{n}}}}}' for n in sorted(used - declared)]


def audit_body(folder, body):
    findings = []
    lines = body.count('\n') + 1
    if lines >= MAX_BODY_LINES:
        findings.append(('B1', f'body has {lines} lines', f'move detail to references/ and keep the body under {MAX_BODY_LINES} lines'))
    prose = FENCE.sub('', body)
    plain = '\n'.join(QUOTED.sub('', line) for line in prose.splitlines())
    for pattern in RITUALS:
        hit = re.search(pattern, plain)
        if hit:
            findings.append(('B2', f'ritual «{hit.group(0)}»', 'replace it with the rule and its reason'))
    for ref in sorted(set(PATH.findall(body))):
        if not (folder / ref).exists():
            findings.append(('F1', f'{ref} is cited but does not exist', 'create it or remove the reference'))
    steps = list(STEP.finditer(prose))
    if not steps:
        findings.append(('P1', 'no numbered steps', 'write each step as ## 1 · <nombre>, with Entradas esperadas and SPEC'))
    preamble = prose[:steps[0].start()] if steps else prose
    for name in sorted({n.strip() for n in BLANK.findall(preamble)}):
        findings.append(('H1', f'input {{{{{name}}}}} is used outside a step, where nothing declares it',
                         'move it into the step that needs it and declare it in Entradas esperadas'))
    for m in steps:
        end = next((h.start() for h in HEADING.finditer(prose, m.end()) if len(h.group(1)) <= len(m.group(1))), len(prose))
        step = prose[m.start():end]
        problems = compact_problems(step) if COMPACT.search(step) else check_step(step, folder)
        missing = [p[len('missing part: '):] for p in problems if p.startswith('missing part: ')]
        if missing:
            findings.append(('P2', f'step {m.group(2)} misses {", ".join(missing)}', 'rewrite the step with paso-a-prompt'))
        findings.extend(('P3', f'step {m.group(2)}: {p}', 'rewrite the step with paso-a-prompt')
                        for p in problems if not p.startswith('missing part: '))
    return findings


def audit(folder, run=False):
    skill = folder / 'SKILL.md'
    if not skill.is_file():
        return [('S1', 'SKILL.md not found', 'create SKILL.md at the root of the skill folder')]
    text, error = read(skill)
    if error:
        return [('S3', error, 'save SKILL.md as UTF-8')]
    fields, body = frontmatter(text.replace('\r\n', '\n'))
    if fields is None:
        return [('S2', 'no frontmatter', 'start SKILL.md with --- name: … description: … ---')]
    try:
        has_evals = evals_ok(folder)
    except RecursionError:
        return [('S3', 'a JSON file in evals/ is nested too deep to read', 'rewrite it as a flat list of cases')]
    findings = audit_front(folder, fields) + loose_colons(text.replace('\r\n', '\n')) + audit_body(folder, body)
    if not (has_evals and selftest_ok(folder)):
        findings.append(('E1', 'evals/ needs a case with «espera»: FAIL or NOT_RUN, and scripts/selftest.py must read evals/ and run a script of the skill',
                         'add evals/ with a good case and a case with «espera»: «FAIL», and a selftest that imports or runs the script on them'))
    if run and (folder / 'scripts' / 'selftest.py').is_file():
        problem = run_selftest(folder)
        if problem:
            findings.append(('E2', f'scripts/selftest.py fails: {problem}', 'fix the skill or its selftest until it exits 0'))
    return findings


def main(argv):
    args = [a for a in argv[1:] if a not in ('--run', '--json')]
    if len(args) != 1 or args[0] in ('-h', '--help'):
        print('usage: audit_skill.py <skill-folder> [--run] [--json]\n'
              '--run executes the skill\'s scripts/selftest.py: only for skills whose code you trust\n'
              'exits 0 PASS, 1 FAIL, 2 NOT_RUN (folder missing, SKILL.md not UTF-8 or evals/ unreadable), 64 usage')
        return 64
    folder = Path(args[0])
    if folder.is_dir():
        findings = audit(folder, run='--run' in argv)
    else:
        findings = [('S0', f'folder not found: {folder}', 'pass the path of a skill folder')]
    not_run = any(c in UNREADABLE for c, _, _ in findings)
    if '--json' in argv:
        print(json.dumps([{'code': c, 'problem': p, 'fix': f} for c, p, f in findings], ensure_ascii=False))
    else:
        print('verdict:', 'NOT_RUN' if not_run else 'FAIL' if findings else 'PASS')
        for code, problem, fix in findings:
            print(f'- {code} {problem}. Fix: {fix}.')
    return 2 if not_run else 1 if findings else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
