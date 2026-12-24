import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_paso import BLANK, COMPACT, FENCE, QUOTED, RITUALS, check as check_step, input_names, mask, parts_of, read, spans  # noqa: E402

MAX_NAME = 64
MAX_DESCRIPTION = 1024
MAX_BODY_LINES = 500
WHEN = re.compile(r'\b(se usa cuando|úsala cuando|úsalo cuando|usa esta skill cuando|use when|use it when|used when|'
                  r'use this skill when|use quando|use-a quando|usa-se quando|usada quando|use esta skill quando|'
                  r'utilise-la quand|utilisez-la quand|utilisée quand|à utiliser quand|à utiliser lorsque|'
                  r'utilisez cette skill quand|usar cuando|usarl[ao] cuando|úsese cuando|usa esto cuando|utilizar cuando|utilízal[ao] cuando|cuándo usar(?:la|lo)?|'
                  r'use this when|to be used when|when to use|invoke (?:it |this )?when|usar quando|utilizar quando|utilize quando|quando usar)\b', re.I)
BOUNDARY = re.compile(r'\b(no sirve|no usar|no la uses|no lo uses|no es para|not for|do not use|don\'t use|não serve|'
                      r'pas pour)\b', re.I)
PATH = re.compile(r'(?<![\w:/.])((?:\.\.?/)*(?:scripts|references|examples|evals|assets|fixtures)/[\w./-]*\w)(?![\w*])')
FAILING = {'FAIL', 'NOT_RUN'}
UNREADABLE = {'S0', 'S3'}
CHILD_ENV = ('PATH', 'HOME', 'LANG', 'LC_ALL', 'TMPDIR', 'SYSTEMROOT', 'PYTHONDONTWRITEBYTECODE')
MAX_DEPTH = 64
READING = 'evals/pasos-leidos.json'
LEAVES = re.compile(r'\b(send|sends|sending|publish|publishes|publishing|pay|pays|paying|delete|deletes|deleting|deploy|deploys|deploying|erase|erases|refund|refunds|'
                    r'(?:env[ií][aeo][sn]?|enviar\w*|enviár?|publ[ií]c(?:a|á|ar|as|an|o)|publ[ií]que\w*|(?:a?p[aá]g|b[oó]rr|elim[ií]n)(?:a|á|ar|ár|as|an|o)|a?p[aá]gue|b[oó]rre|elim[ií]ne|despli[eé]g\w+|despleg[aá]r?|exclu[ií]r?|implant[aáe]r?)'
                    r'(?:(?:[mts]e|nos)?l[oae]s?|[mts]e|nos)?)\b', re.I)
NOT_DONE = re.compile(r"\b(?:no|not|never|nunca|ni|nor|não|nem|without|sin|sem|don't)\s+(?:\w+\s+){0,2}$", re.I)
SPOKEN = re.compile(r'«[^»\n]*»|[\w./-]+\.\w+')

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
        p = subprocess.run([sys.executable, str(script.resolve())], cwd=folder.resolve(), capture_output=True, text=True, timeout=120,
                           env={k: os.environ[k] for k in CHILD_ENV if k in os.environ})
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
    if not WHEN.search(f"{description} {fields.get('when_to_use', '')}"):
        findings.append(('D3', 'description does not say when to use the skill', 'add «Se usa cuando …» with the words people say'))
    if not BOUNDARY.search(description):
        findings.append(('D4', 'description does not say when not to use it', 'add «No sirve para … (usa <otra skill>)»'))
    return findings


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
    steps = spans(body)
    if not steps:
        findings.append(('P1', 'no numbered steps', 'write each step as ## 1 · <nombre>, with Entradas esperadas and SPEC'))
    for name in sorted({n.strip() for n in BLANK.findall(mask(body)[:steps[0][1]] if steps else prose)}):
        findings.append(('H1', f'input {{{{{name}}}}} is used outside a step, where nothing declares it',
                         'move it into the step that needs it and declare it in Entradas esperadas'))
    wrong = [f for n, start, end in steps for f in audit_step(n, body[start:end], folder)]
    texts = [body[start:end] for _, start, end in steps]
    if steps and not wrong:
        findings.append(reading(folder, texts))
    return [(*f, None) for f in findings] + wrong


def digest(steps):
    return hashlib.sha256('\n'.join(' '.join(step.split()) for step in steps).encode('utf-8')).hexdigest()[:16]


def reading(folder, steps):
    name = reader(folder, steps)
    if name:
        return 'P4', f'no defect found in the steps ({len(steps)}); their reading is signed «{name}», and no script proves who signed', f'a person confirms with «{name}» that they read them'
    row = json.dumps({'pasos': digest(steps), 'quien': '<name>'}, ensure_ascii=False)
    return 'P4', f'no person has signed a reading of the steps as they are now ({len(steps)})', f'a person reads them and, if they hold, saves {row} in {READING}'


def reader(folder, steps):
    try:
        row = json.loads(read(folder / READING)[0] or '')
        name = ' '.join(row['quien'].split())
        return name if row['pasos'] == digest(steps) and re.search(r'\w', name) and not name.startswith('<') else None
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
        return None


def audit_step(number, step, folder):
    problems = check_step(step, folder)
    missing = [p[len('missing part: '):] for p in problems if p.startswith('missing part: ')]
    findings = [('P2', f'step {number} misses {", ".join(missing)}', 'rewrite the step with paso-a-prompt', number)] if missing else []
    return findings + [('P3', f'step {number}: {p}', 'rewrite the step with paso-a-prompt', number)
                       for p in problems if not p.startswith('missing part: ')]


def audit(folder, run=False):
    skill = folder / 'SKILL.md'
    if not skill.is_file():
        return [('S1', 'SKILL.md not found', 'create SKILL.md at the root of the skill folder', None)]
    text, error = read(skill)
    if error:
        return [('S3', error, 'save SKILL.md as UTF-8', None)]
    fields, body = frontmatter(text.replace('\r\n', '\n'))
    if fields is None:
        return [('S2', 'no frontmatter', 'start SKILL.md with --- name: … description: … ---', None)]
    try:
        has_evals = evals_ok(folder)
    except RecursionError:
        return [('S3', 'a JSON file in evals/ or tests/ is nested too deep to read', 'rewrite it as a flat list of cases', None)]
    findings = [(*f, None) for f in audit_front(folder, fields) + loose_colons(text.replace('\r\n', '\n'))] + audit_body(folder, body)
    if not (has_evals and selftest_ok(folder)):
        findings.append(('E1', 'evals/ or tests/ needs a case with «espera»: FAIL or NOT_RUN, and scripts/selftest.py must name evals and run a script of the skill, or scripts/check.sh must call its selftest',
                         'add evals/ with a good case and a case with «espera»: «FAIL», and a selftest that imports or runs the script on them', None))
    if run and (folder / 'scripts' / 'selftest.py').is_file():
        problem = run_selftest(folder)
        if problem:
            findings.append(('E2', f'scripts/selftest.py fails: {problem}', 'fix the skill or its selftest until it exits 0', None))
    return findings


def leaving_verbs(step):
    parts = parts_of(step)
    named = '\n'.join(parts.get(k, '') for k in ('proposito', 'expectativas', 'salida', 'terminado', 'falta'))
    text = SPOKEN.sub(' ', named if named.strip() else step)
    return sorted({m.group(1).lower() for m in LEAVES.finditer(text) if not NOT_DONE.search(text[:m.start()])})


def form_lines(folder, steps):
    text, error = read(folder / 'SKILL.md')
    fields, _ = frontmatter((text or '').replace('\r\n', '\n'))
    if error or fields is None:
        return ['form: nothing read, so no step was checked.']
    compact = sum(bool(COMPACT.search(mask(step))) for _, step in steps)
    inputs = sum(len(input_names(mask(step))) for _, step in steps)
    lines = [f'form: SKILL.md read; steps: {len(steps)} ({len(steps) - compact} long, {compact} compact); inputs: {inputs}. This says how they are written, not that they work.']
    if 'when_to_use' in fields:
        lines.append('  when_to_use: only Claude Code reads it; other hosts read the description.')
    return lines


def executed_line(folder, ran, findings):
    if not ran:
        return 'executed: nothing; without --run no code of the skill runs, so its behaviour is not proven.'
    if not (folder / 'scripts' / 'selftest.py').is_file() or any(f[0].startswith('S') for f in findings):
        return 'executed: nothing; there was no scripts/selftest.py to run, so its behaviour is not proven.'
    result = 'failed' if any(f[0] == 'E2' for f in findings) else 'exit 0'
    return f'executed: scripts/selftest.py, {result}. It proves only the cases it brings.'


def person_line(steps):
    leaving = [f'step {n} ({", ".join(verbs)})' for n, step in steps for verbs in [leaving_verbs(step)] if verbs]
    asked = f'{", ".join(leaving)}: does a person say yes before it leaves the machine or cannot be undone? ' if leaving else ''
    return f'person: {asked}Whether each step asks for the right thing, says where its inputs come from and has an end that can be seen false.'


def report(folder, findings, ran):
    text = read(folder / 'SKILL.md')[0] or ''
    body = frontmatter(text.replace('\r\n', '\n'))[1]
    steps = [(n, body[start:end]) for n, start, end in spans(body)]
    return [f'- {code} {problem}. Fix: {fix}.' for code, problem, fix, _ in findings] + [
        *form_lines(folder, steps), executed_line(folder, ran, findings), person_line(steps)]


def main(argv):
    args = [a for a in argv[1:] if a not in ('--run', '--json')]
    if len(args) != 1 or args[0] in ('-h', '--help'):
        print('usage: audit_skill.py <skill-folder> [--run] [--json]\n'
              '--run executes the skill\'s scripts/selftest.py: only for skills whose code you trust\n'
              'exits 1 FAIL, 2 NOT_RUN (folder missing, SKILL.md not UTF-8, a JSON in evals/ or tests/ nested too deep, or only P4: no defect found, and a person has the last word), 64 usage; it never approves a skill')
        return 64
    folder = Path(args[0])
    if folder.is_dir():
        findings = audit(folder, run='--run' in argv)
    else:
        findings = [('S0', f'folder not found: {folder}', 'pass the path of a skill folder', None)]
    codes = {f[0] for f in findings}
    not_run = bool(codes & UNREADABLE) or codes == {'P4'}
    if '--json' in argv:
        print(json.dumps([{'code': c, 'problem': p, 'fix': f, 'step': s} for c, p, f, s in findings], ensure_ascii=False))
    else:
        print('verdict:', 'NOT_RUN' if not_run else 'FAIL')
        print('\n'.join(report(folder, findings, '--run' in argv)))
    return 2 if not_run else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
