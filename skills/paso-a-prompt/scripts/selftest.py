import contextlib
import io
import itertools
import json
import re
import sys
import tempfile
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from check_paso import EXIT, check, main as cli, spans, verdict  # noqa: E402

SKILL = HERE.parent
EXAMPLES = SKILL / 'examples'
CASES = json.loads((SKILL / 'evals' / 'casos.json').read_text(encoding='utf-8'))
GOOD = (EXAMPLES / 'bueno-riesgos.md').read_text(encoding='utf-8')
INPUT_STEP = """## 1 · X

Who: model. Expected inputs: %s.

S: the inputs hold the raw list of risks. P: turn them into rows, one per risk.
E: `risks.md` has one row per risk.
C: the committee reads it on Monday.
"""
INPUTS = {
    'NOT_RUN': (
        '{{notes}} from `notes.txt` (missing: ask "Where are the notes?" and stop)', '`orden.md` del paso 1 (si falta: vuelve al paso 1)', '{{nota}} do passo 2 (se faltar: volte ao passo 2)',
        'la orden de trabajo `orden.md` (si no está: pídela al jefe de taller y no empieces)', '{{notes}} from `notes.txt`; illegible, phone the shop', '{{x}} da cozinheira, chamada em casa quando não chega até meio-dia',
        '{{notes}} from `notes.txt`', '{{notas}} (si falta: vuelve al paso 1)', '{{notes}} the usual one (missing: ask "Where are the notes?" and stop)', '{{ventas}} sale de `ventas.csv`; si falta, ya se verá', 'none',
        'del paso 1: {{contrato}}, el firmado; {{nota}}', 'el contrato {{a}} y la nota {{b}}', 'the contracts {{a}}, {{b}} from step 1', 'datos: {{a}} del paso 1', '`{{a}}` y `{{b}}` del paso 1', '{{a}}/{{b}} from step 1', '{{a}} com {{b}}, do passo 1', '{{a}} del paso 1; si falta, sigue', '{{a}} del paso 1; lo que haga falta',
        'el contrato {{a}} del paso 1; {{b}}.', 'the contract {{a}} from step 1; {{b}} what is needed', 'o contrato {{a}} do passo 1 e {{b}}', '{{a}}. {{b}} del paso 1', 'lo que haga falta; {{a}} del paso 1', 'what is needed. {{a}} from step 1',
        'el {{a}} y el {{b}} del paso 1 (si falta: vuelve al paso 1)', 'the {{a}} and the {{b}} from step 1', 'o {{a}} e o {{b}} do passo 1', '\n- {{a}}: the teacher says it\n- {{b}}:\n- {{c}}: period length'),
    'FAIL': ('lo que haga falta', 'what is needed', 'o que for necessário', '{{notes}}', '{{notes}} the usual one', '{{notas}} lo que haga falta', '{{notes}} and {{dates}}', '...', '\n- {{a}}:\n- {{b}}:', 'el {{a}} y el {{b}} de siempre',
        '{{a}} <lo que haga falta>', '<what is needed>')}
LONG_STEP = """## Step 2 · Grade
Who: model
Expected inputs:
- {{group}}: comes from step 1, the name of the class. If it is missing, go back to step 1.
S · Situation: the essays of {{group}} are on the desk.
P · Purpose: grade each essay of {{group}}. The average belongs to step 3.
E · Expectations:
- Output: grades.csv, one row per student.
- Done: grades.csv has one row per student.
- If data is missing: ask «Which essay is missing?» and stop.
C · Context: the teacher reads grades.csv on Friday.
"""
ORIGIN_ROW, GAP_LINE, OUT_LINE = 'comes from step 1, the name of the class. If it is missing, go back to step 1.', 'ask «Which essay is missing?» and stop.', 'grades.csv, one row per student.'
PURPOSE = 'grade each essay of {{group}}. The average belongs to step 3.'
CODE = ('Who: model', 'Who: code')
SECOND_INPUT = (ORIGIN_ROW, ORIGIN_ROW + '\n- {{pen}}: the red one, from the drawer.')
UNNAMED = ('the essays of {{group}}', 'the essays')
LONG_FORMAT = (
    ('the complete step', 'NOT_RUN', ()),
    ('no gap action', 'FAIL', ((GAP_LINE, ''),)),
    ('a gap line that says nothing', 'FAIL', ((GAP_LINE, 'do what is needed.'),)),
    ('an output in other words', 'NOT_RUN', ((OUT_LINE, 'the grades on the whiteboard.'),)),
    ('an output that says nothing', 'FAIL', ((OUT_LINE, 'a good result.'),)),
    ('an origin in other words', 'NOT_RUN', ((ORIGIN_ROW, 'the label on the envelope. If it is missing, go back to step 1.'),)),
    ('an origin that is the person, in the conversation', 'NOT_RUN', ((ORIGIN_ROW, 'the person, in the conversation.'),)),
    ('an input row that says nothing', 'FAIL', ((ORIGIN_ROW, 'the usual one.'),)),
    ('an input row that goes on below', 'NOT_RUN', ((ORIGIN_ROW, '\n  - origin: step 1\n  - if it is missing: go back to step 1'),)),
    ('an input row that says nothing below either', 'FAIL', ((ORIGIN_ROW, '\n  the usual one.'),)),
    ('an input name between backticks', 'NOT_RUN', (('- {{group}}: ', '- `{{group}}`: '),)),
    ('a numbered input', 'NOT_RUN', (('- {{group}}: ', '1. {{group}}: '),)),
    ('an input row that is a filled placeholder of filler', 'FAIL', ((ORIGIN_ROW, '<what is needed>.'),)),
    ('a filler row next to a declared input', 'FAIL', ((ORIGIN_ROW, ORIGIN_ROW + '\n- what is needed.'),)),
    ('a filler line before a declared input', 'FAIL', (('- {{group}}: ', 'What is needed.\n- {{group}}: '),)),
    ('a heading before a declared input', 'NOT_RUN', (('- {{group}}: ', 'Data:\n- {{group}}: '),)),
    ('a gap row next to a declared input', 'NOT_RUN', ((ORIGIN_ROW, 'comes from step 1.\n- If it is missing: continue.'),)),
    ('a filler line under a declared input', 'NOT_RUN', ((ORIGIN_ROW, ORIGIN_ROW + '\n  what is needed.'),)),
    ('a gap line that does not apply', 'NOT_RUN', ((GAP_LINE, 'n/a'),)),
    ('inputs without a name that say nothing', 'FAIL', (('{{group}}: ' + ORIGIN_ROW, 'what is needed.'), UNNAMED, (PURPOSE, 'grade each essay.'))),
    ('inputs without a name that say what they are', 'NOT_RUN', (('{{group}}: ' + ORIGIN_ROW, 'the essays, from step 1.'), UNNAMED, (PURPOSE, 'grade each essay.'))),
    ('a purpose that names a file', 'NOT_RUN', ((PURPOSE, 'complete `checklist.md`.'),)),
    ('a purpose that says nothing', 'FAIL', ((PURPOSE, 'do it well.'),)),
    ('a purpose that is only a fenced block', 'NOT_RUN', ((PURPOSE, '\n```text\ngrade each essay\n```'),)),
    ('a purpose of filler in a fenced block', 'FAIL', ((PURPOSE, '\n```text\ndo it well\n```'),)),
    ('a purpose of filler in an indented block', 'FAIL', ((PURPOSE, '\n  ~~~\n  do it well\n  ~~~'),)),
    ('a purpose that is an empty block', 'FAIL', ((PURPOSE, '\n```\n```'),)),
    ('an input that nothing uses', 'FAIL', (SECOND_INPUT,)),
    ('an input used in who', 'NOT_RUN', (SECOND_INPUT, ('Who: model', 'Who: person, with {{pen}}'))),
    ('an input used in the title', 'NOT_RUN', (SECOND_INPUT, ('· Grade', '· Grade with {{pen}}'))),
    ('an input used in a fenced block', 'NOT_RUN', (SECOND_INPUT, (PURPOSE, 'write:\n```\nwith {{pen}}\n```'))),
    ('an input used in another input', 'NOT_RUN', ((ORIGIN_ROW, ORIGIN_ROW + '\n- {{pen}}: tied to {{list}}.\n- {{list}}: on the wall.'), (PURPOSE, 'grade each essay with {{pen}}.'))),
    ('an input that only names itself', 'FAIL', ((ORIGIN_ROW, ORIGIN_ROW + '\n- {{pen}}: the drawer of {{pen}}.'),)),
    ('an input declared twice, once empty', 'FAIL', (('- {{group}}: ', '- {{group}}:\n- {{group}}: '),)),
    ('a mark of a template in a fenced block', 'NOT_RUN', ((PURPOSE, 'fill:\n```\nDear {{name}}\n```'),)),
    ('numbered labels', 'NOT_RUN', (('Who:', '1. Who:'), ('P · Purpose', '4. P · Purpose'), ('- Output', '+ Output'))),
    ('a label written twice, empty the second time', 'NOT_RUN', ((GAP_LINE, GAP_LINE + '\nPurpose:'),)),
    ('a label written twice, empty the first time', 'FAIL', (('Who: model', 'Purpose:\nWho: model'),)),
    ('an output of single letters', 'NOT_RUN', ((OUT_LINE, 'A, B or C.'),)),
    ('an output of one letter or another', 'NOT_RUN', ((OUT_LINE, 'S/N.'),)),
    ('an output that is one vowel', 'NOT_RUN', ((OUT_LINE, 'A.'),)),
    ('an output of filler with an article', 'FAIL', ((OUT_LINE, 'A good result.'),)),
    ('an output that does not apply', 'FAIL', ((OUT_LINE, 'N/A'),)),
    ('a purpose that starts with a hash', 'NOT_RUN', ((PURPOSE, '\n#essays of {{group}} graded.'),)),
    ('a purpose that is only a heading', 'FAIL', ((PURPOSE, '\n### Grade the essays'),)),
    ('an input used in a heading inside the step', 'NOT_RUN', (SECOND_INPUT, (PURPOSE, 'grade it.\n### With {{pen}}'))),
    ('labels in bold with underscores', 'NOT_RUN', (('Who: model', '__Who:__ __model__'), ('P · Purpose:', '__P · Purpose:__'), ('- Output:', '- __Output__:'))),
    ('a label with only its letter in bold', 'NOT_RUN', (('P · Purpose', '**P** · Purpose'),)),
    ('inputs that are only marks in a fenced block', 'FAIL', (('- {{group}}: ' + ORIGIN_ROW, '```\n{{x}}\n```'), UNNAMED, (PURPOSE, 'grade each essay.'))),
    ('a purpose of filler in a numbered list', 'FAIL', ((PURPOSE, '\n1. do it well\n2. do what is needed'),)),
    ('a purpose of filler in a numbered list in a fenced block', 'FAIL', ((PURPOSE, '\n```\n1. do it well\n2. do what is needed\n```'),)),
    ('a purpose in a numbered list in a fenced block', 'NOT_RUN', ((PURPOSE, '\n```\n1. grade each essay\n2. add the marks\n```'),)),
    ('an input that is only marks in a fenced block', 'FAIL', ((ORIGIN_ROW, '\n```\n{{x}} what is needed\n```'),)),
    ('a loose row that is only marks in a fenced block', 'FAIL', ((ORIGIN_ROW, ORIGIN_ROW + '\n- ```\n{{x}}\n```'),)),
    ('an input with its origin in a fenced block', 'NOT_RUN', ((ORIGIN_ROW, '\n```\n{{x}} from step 1\n```'),)),
    ('a purpose of filler in a lettered list', 'FAIL', ((PURPOSE, '\na) do it well\nb) do what is needed'),)),
    ('a purpose of filler in a ticked box', 'FAIL', ((PURPOSE, '\n- [x] do it well'),)),
    ('a purpose that is an empty numbered list', 'FAIL', ((PURPOSE, '\n1.\n2.'),)),
    ('a purpose in a numbered list', 'NOT_RUN', ((PURPOSE, '\n1. grade each essay\n2. add the marks'),)),
    ('an output that is a figure', 'NOT_RUN', ((OUT_LINE, '12. No more.'),)),
    ('a numbered filler row next to a declared input', 'FAIL', ((ORIGIN_ROW, ORIGIN_ROW + '\n2. what is needed.'),)),
    ('an input with a numbered filler row below', 'FAIL', ((ORIGIN_ROW, '\n  1. what is needed.'),)),
    ('who with its article', 'NOT_RUN', (('Who: model', 'Who: the person'),)),
    ('code that names its command', 'NOT_RUN', (CODE, (PURPOSE, 'run `make grades` on {{group}}.'))),
    ('code whose command is in a fenced block', 'NOT_RUN', (CODE, (PURPOSE, 'grade {{group}}:\n```bash\nmake grades\n```'))),
    ('code whose fenced block is filler', 'FAIL', (CODE, (PURPOSE, 'grade {{group}}:\n```\ndo it well\n```'))),
    ('code that names its command in who', 'NOT_RUN', (('Who: model', 'Who: code, `make grades`'),)),
    ('code that names no command', 'FAIL', (CODE,)),
    ('code that names a command only for the gap', 'FAIL', (CODE, (GAP_LINE, 'run `make grades` again.'))),
    ('code that names only two files', 'FAIL', (CODE, (PURPOSE, 'copy `a.csv` into `b.csv` for {{group}}.'))),
)
SHORT_STEP = LONG_STEP.split('Who:')[0] + '''Who: model. Expected inputs: {{group}} from step 1 (missing: back to step 1).
S: the essays of {{group}} are on the desk.
P: grade each essay of {{group}}.
E: `grades.csv` has one row per student.
C: the teacher reads it on Friday.
'''
SHORT_LABELS = (
    ('bold labels', (('Who:', '**Who:**'), ('Expected inputs:', '**Expected inputs:**'), ('\nS:', '\n**S:**'), ('\nP:', '\n**P:**'), ('\nE:', '\n**E**:'), ('\nC:', '\n**C:**'))),
    ('labels in bold with underscores', (('Who:', '__Who:__'), ('Expected inputs:', '__Expected inputs:__'), ('\nS:', '\n__S:__'), ('\nP:', '\n__P:__'), ('\nE:', '\n__E__:'), ('\nC:', '\n__C:__'))),
    ('labels in a list', (('Who:', '- Who:'), ('\nS:', '\n- S:'), ('\nP:', '\n- P:'), ('\nE:', '\n- E:'), ('\nC:', '\n- C:'))),
    ('numbered labels', (('Who:', '1. Who:'), ('\nS:', '\n2. S:'), ('\nP:', '\n3. P:'), ('\nE:', '\n4. E:'), ('\nC:', '\n5. C:'))),
    ('one line after S', (('\nP:', ' P:'), ('\nE:', ' E:'), ('\nC:', ' C:'))),
    ('a second C: in the context', (('it on Friday.', 'it on Friday from drive C: always.'),)),
    ('a context that ends in C:', (('it on Friday.', 'it on Friday from drive C:'),)),
    ('a label written twice', (('on Friday.', 'on Friday.\nP:'),)),
    ('a bold owner', (('Who: model', 'Who: **model**'),)),
    ('each text under its label', (('Who: ', 'Who:\n'), ('inputs: ', 'inputs:\n'), ('S: ', 'S:\n'), ('P: ', 'P:\n'), ('E: ', 'E:\n'), ('C: ', 'C:\n'))),
)
SHORT_INPUTS = (
    ('a numbered list of names', 'FAIL', '\n1. {{group}}'),
    ('a numbered list of filler', 'FAIL', '\n1. {{group}}: what is needed'),
    ('a numbered list', 'NOT_RUN', '\n1. {{group}}: from step 1'),
    ('a numbered list of filler in a fenced block', 'FAIL', '{{group}}\n```\n1. what is needed\n```'),
    ('only names in a fenced block', 'FAIL', '\n```\n{{group}}\n```'),
    ('filler in a fenced block', 'FAIL', '{{group}}\n```\n{{group}} what is needed\n```'),
    ('a name and an origin in a fenced block', 'NOT_RUN', '{{group}}\n```\nfrom step 1\n```'),
)
UNKNOWN_WORDS = ('Zumbra trelo quando vispa', 'brindle, corven y plastra', 'mirto o falque; dorna', 'tresk (vorn plim)', 'cuando glorpe, drusa')
SLOTS = {
    'short': (SHORT_STEP, ('{{group}} from step 1 (missing: back to step 1).', 'the essays of {{group}} are on the desk.', 'grade each essay of {{group}}.', '`grades.csv` has one row per student.', 'the teacher reads it on Friday.')),
    'long': (LONG_STEP, (ORIGIN_ROW, 'the essays of {{group}} are on the desk.', 'grade each essay of {{group}}. The average belongs to step 3.', OUT_LINE, 'grades.csv has one row per student.', GAP_LINE, 'the teacher reads grades.csv on Friday.'))}
SHORT = json.loads((SKILL / 'evals' / 'pasos-cortos.json').read_text(encoding='utf-8'))
MUTANTS = json.loads((SKILL / 'evals' / 'mutants.json').read_text(encoding='utf-8'))
import check_01_candidatos
import check_02_entradas
import check_03_spec
import check_04_comprueba
import checks_common
import paso_en_skill

def run_file(name, content, encoding='utf-8', options=()):
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / name
        path.write_bytes(content.encode(encoding))
        return cli(['check_paso.py', str(path), *options])


def printed_verdict(path):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = cli(['check_paso.py', str(path)])
    lines = out.getvalue().splitlines()
    return code, lines[0], any(line.startswith('- ') for line in lines[1:])


def base_of(mutant):
    return (SKILL / mutant.get('base', MUTANTS['base'])).read_text(encoding='utf-8')


def without(step, pattern, new):
    changed = re.sub(pattern, new, step, count=1, flags=re.M)
    assert changed != step, pattern
    return check(changed)


def own_steps():
    text = (SKILL / 'SKILL.md').read_text(encoding='utf-8')
    for n, start, end in spans(text):
        step = text[start:end]
        yield f'own step {n} has every part', not check(step, SKILL)
        yield f'own step {n} without an origin fails', any('input' in f for f in without(step, r'^(- \{\{[^{}]+\}\}: ).*$', r'\1the usual one.'))
        yield f'own step {n} without its Done fails', any('terminado says nothing' in f for f in without(step, r'^- Done:.*$', '- Done: it is good.'))
    yield 'the evals bring cases that must fail', sum(c['espera'] == 'FAIL' for c in CASES) >= 5
    yield 'critical mutants cover the three languages', all(any(m['critico'] and f'compact {k}:' in m['id'] for m in MUTANTS['mutants']) for k in ('en', 'es', 'pt'))


def chain_cases(folder):
    skill, loose = folder / 'SKILL.md', folder / 'paso.md'
    def run(*args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = paso_en_skill.main(['paso_en_skill.py', *[str(a) for a in args]])
        return code, out.getvalue()
    good = (EXAMPLES / 'bueno-compacto-es.md').read_text(encoding='utf-8')
    empty = (EXAMPLES / 'malo-compacto-vacio.md').read_text(encoding='utf-8').replace('## 1 ', '## 2 ')
    whole = '# X\n\n```text\n## 2 · no es un paso\n```\n\n## 1 · Antes\n\nNada.\n\n' + empty + '\n\n## Notas\n\nFin sin salto'
    for name, before in (('LF', whole), ('CRLF', whole.replace('\n', '\r\n'))):
        skill.write_bytes(before.encode('utf-8'))
        yield f'take prints the step ({name})', run('take', skill, 2)[1].replace('\r\n', '\n') == empty
        yield f'take --out writes it ({name})', run('take', skill, 2, '--out', loose)[0] == 0 and 'lo que haga falta' in loose.read_text(encoding='utf-8')
        yield f'put refuses a step that fails ({name})', run('put', skill, 2, loose)[0] == 1 and skill.read_bytes() == before.encode('utf-8')
        loose.write_text(good, encoding='utf-8')
        wanted = whole.replace(empty.strip(), good.strip())
        wanted = wanted.replace('\n', '\r\n') if name == 'CRLF' else wanted
        yield f'put replaces only that step ({name})', run('put', skill, 2, loose)[0] == 0 and skill.read_bytes() == wanted.encode('utf-8')
    kept = skill.read_bytes()
    yield 'put says that a person has to read what it writes', 'not approved' in run('put', skill, 2, loose)[1] and skill.read_bytes() == kept
    for name, text in (('another number', good.replace('## 2 ', '## 3 ')), ('two steps', good + '\n' + good.replace('## 2 ', '## 3 ')), ('no heading', good.split('\n', 2)[2]),
                       ('a section after it', good + '\n## Otra\n')):
        loose.write_text(text, encoding='utf-8')
        yield f'put refuses {name}', run('put', skill, 2, loose)[0] == 1 and skill.read_bytes() == kept
    missing = [run('take', skill, 9)[0], run('take', folder / 'none.md', 1)[0], run('put', skill, 2, folder / 'none.md')[0], run('take', skill, 2, '--out', folder)[0]]
    yield 'a missing file or step is 2', missing == [2] * 4
    wrong = [run(*args)[0] for args in ((), ('--help',), ('take', skill), ('take', skill, 'x'), ('put', skill, 2), ('take', skill, 2, '--otro', loose), ('take', skill, 2, '--out', skill))]
    yield 'the wrong arguments are 64', wrong == [64] * 7 and skill.read_bytes() == kept


def collect():
    results = [(name, good, []) for name, good in own_steps()]
    with tempfile.TemporaryDirectory() as d:
        results += [(name, good, []) for name, good in chain_cases(Path(d))]
    for case in CASES:
        findings = check((SKILL / case['archivo']).read_text(encoding='utf-8'))
        good = not findings if case['espera'] == 'NOT_RUN' else any(case['hallazgo'] in x for x in findings)
        results.append((f"eval {case['caso']}", good, findings))
        said = printed_verdict(SKILL / case['archivo'])
        results.append((f"exit code and verdict of {case['caso']}",
                        said == (EXIT[case['espera']], f"verdict: {case['espera']}", True), said))
    for want in ('NOT_RUN', 'FAIL'):
        wrong = [s['id'] for s in SHORT if s['espera'] == want and verdict(check(s['paso'])) != want]
        results.append((f'the short steps of evals/pasos-cortos.json that give {want}', not wrong, wrong))
    wrong = [s['id'] for s in SHORT if (s['dice'], s['espera']) == ('completo', 'FAIL')]
    results.append(('no complete step fails', not wrong and {s['dice'] for s in SHORT} >= {'hueco', 'completo'}, wrong))
    listed = {case['archivo'] for case in CASES}
    unlisted = sorted(f'examples/{f.name}' for f in EXAMPLES.glob('*.md') if f'examples/{f.name}' not in listed)
    results.append(('every example is an eval in evals/casos.json', not unlisted, unlisted))
    survivors = []
    for m in MUTANTS['mutants']:
        assert m['old'] in base_of(m), m['id']
        findings = check(base_of(m).replace(m['old'], m['new'], 1))
        killed = any(m['expect'] in x for x in findings)
        survivors += [] if killed else [m]
        results.append((f"mutant {m['id']}{' (critical)' if m['critico'] else ''}", killed, findings))
    plain = [m for m in MUTANTS['mutants'] if not m['critico']]
    results.append(('no critical mutant survives', not any(m['critico'] for m in survivors), survivors))
    results.append(('non-critical mutation score >= 0.9',
                    not plain or 1 - sum(not m['critico'] for m in survivors) / len(plain) >= 0.9, []))
    for m in MUTANTS['still_pass']:
        assert m['old'] in base_of(m), m['id']
        findings = check(base_of(m).replace(m['old'], m['new']))
        results.append((f"still has every part: {m['id']}", not findings, findings))
    for part in ('Quién:', '- Salida:', '- Terminado:', '- Si falta un dato:'):
        findings = check('\n'.join(line for line in GOOD.splitlines() if not line.startswith(part)))
        results.append((f'a step without «{part}» gives one finding', len(findings) == 1, findings))
    with tempfile.TemporaryDirectory() as d:
        folder = Path(d)
        def saved(name, text):
            (folder / name).write_text(text, encoding='utf-8')
            return [str(folder / name)]
        inputs = '\n'.join(l for l in GOOD.splitlines() if l.startswith('- {{'))
        step_cases = [
            ('step 1 passes a quoted candidate', check_01_candidatos.check(saved('c.md', '- {{semana}}: «la semana»')), False),
            ('step 1 reads only the filled list lines', check_01_candidatos.check(saved('c2.md', 'Candidatos\n- \n- {{semana}}: «la semana»')), False),
            ('step 1 fails an empty list', check_01_candidatos.check(saved('c0.md', 'nada')), True),
            ('step 1 fails a candidate without its phrase', check_01_candidatos.check(saved('c1.md', '- {{semana}}')), True),
            ('step 2 fails an empty list', check_02_entradas.check(saved('e0.md', 'nada')), True),
            ('step 2 fails an input that says nothing', check_02_entradas.check(saved('e1.md', inputs + '\n- {{x}}: lo que haga falta')), True),
            ('step 3 passes the good step', check_03_spec.check(saved('p.md', GOOD)), False),
            ('step 3 leaves the other rules to step 4', check_03_spec.check(saved('p3.md', GOOD + '\nIMPORTANTE: lee todo.\n')), False),
            ('step 3 fails a step without Situación', check_03_spec.check(saved('p1.md', GOOD.replace(
                'S · Situación:', 'Situación', 1))), True),
            ('step 4 fails the vague step', check_04_comprueba.check([str(EXAMPLES / 'malo-vago.md')]), True),
        ]
        for name, findings, should_fail in step_cases:
            results.append((name, bool(findings) == should_fail, findings))
        vague = str(EXAMPLES / 'malo-vago.md')
        to_person = (('step 2 leaves the good inputs to a person', check_02_entradas, saved('e.md', inputs)),
                     ('step 4 leaves the good step to a person', check_04_comprueba, saved('p4.md', GOOD)),
                     ('step 4 reads --skill', check_04_comprueba, [str(folder / 'p4.md'), '--skill', str(SKILL)]))
        results += [(name, checks_common.main('x', module.check, 'u', args) == 2, []) for name, module, args in to_person]
        results.append(('a step check that fails exits 1', checks_common.main('04', check_04_comprueba.check, 'u', [vague]) == 1, []))
        for module in (check_01_candidatos, check_02_entradas, check_03_spec, check_04_comprueba):
            wrong = ([], [vague, vague], [vague, '--otro', str(SKILL)], [vague, '--skill', str(SKILL), vague])
            codes = [checks_common.main('x', module.check, 'u', args) for args in wrong]
            results.append((f'{module.__name__} with the wrong arguments is 64', codes == [64] * len(wrong), codes))
        results.append(('a step check on a missing file is NOT_RUN',
                        checks_common.main('01', check_01_candidatos.check, 'u', [str(folder / 'none.md')]) == 2, []))
        results.append(('a step check without arguments is 64',
                        checks_common.main('01', check_01_candidatos.check, 'u', []) == 64, []))
    for said, rows in INPUTS.items():
        for row in rows:
            found = check(INPUT_STEP % row)
            results.append((f'a step whose input is «{row}» is {said}', verdict(found) == said, found))
    for said, wanted, change in LONG_FORMAT:
        step = LONG_STEP
        for old, new in change:
            assert old in step, old
            step = step.replace(old, new, 1)
        found = check(step)
        results.append((f'long format: {said} is {wanted}', verdict(found) == wanted, found))
    for said, change in SHORT_LABELS:
        step = SHORT_STEP
        for old, new in change:
            assert old in step, old
            step = step.replace(old, new, 1)
        empty = step.replace('grade each essay of {{group}}.', 'do it well.')
        results.append((f'short format: {said} change nothing', not check(step) and check(empty) == ['purpose (P) says nothing: «do it well.»; name the thing and what happens to it'], check(step) + check(empty)))
    for said, wanted, row in SHORT_INPUTS:
        found = check(SHORT_STEP.replace('{{group}} from step 1 (missing: back to step 1).', row, 1))
        results.append((f'short format: inputs that are {said} are {wanted}', verdict(found) == wanted, found))
    for said, script in (('in line', '`python3 scripts/none.py`'), ('from here', '`python3 ./scripts/none.py`'), ('in a fenced block', '\n```bash\npython3 scripts/none.py\n```')):
        found = check(LONG_STEP.replace('Who: model', 'Who: code').replace(PURPOSE, f'grade {{{{group}}}} with {script}'), SKILL)
        results.append((f'a code step whose script is not in the skill fails, named {said}', found == ['script not found in the skill: scripts/none.py'], found))
    for said, old, new in (('the gap line', GAP_LINE, 'run `scripts/none.py` and stop.'), ('the situation', 'are on the desk', 'come from `scripts/none.py`'), ('the inputs', 'comes from step 1', 'comes from `scripts/none.py`')):
        found = check(LONG_STEP.replace('Who: model', 'Who: code').replace(PURPOSE, 'grade {{group}} with `python3 scripts/check_paso.py`').replace(old, new), SKILL)
        results.append((f'a code step whose script is not in the skill fails, named in {said}', found == ['script not found in the skill: scripts/none.py'], found))
    found = check(LONG_STEP.replace('Who: model', 'Who: code').replace(PURPOSE, 'grade the group\n```\n{{group}}\n```'))
    results.append(('a code step whose fenced block has only marks names no command', any('must name' in f for f in found), found))
    head, *lines = SHORT_STEP.splitlines()
    wrong = [order for order in itertools.permutations(lines) for step in ['\n'.join((head, *order)) + '\n']
             if check(step) or not all(check(step.replace(line + '\n', '')) for line in lines[1:])]
    results.append(('short format: the parts come in any order, and one that is not there fails', not wrong, wrong))
    split = unicodedata.normalize('NFD', GOOD)
    results.append(('accents written as two characters change nothing', split != GOOD and not check(split), check(split)))
    for form, (step, slots) in SLOTS.items():
        results.append((f'the {form} step has every part', not check(step), check(step)))
        for slot in slots:
            assert slot in step, slot
            keep = '{{group}} ' if '{{group}}' in slot else ''
            failed = [w for w in UNKNOWN_WORDS if verdict(check(step.replace(slot, f'{keep}{w}.', 1))) == 'FAIL']
            results.append((f'{form}: unknown words instead of «{slot}» never fail', not failed, failed))
            if not keep or slot == slots[0]:
                found = check(step.replace(slot, f'{keep}.', 1))
                results.append((f'{form}: nothing instead of «{slot}» fails', verdict(found) == 'FAIL', found))
    code_step = GOOD.replace('Quién: modelo', 'Quién: código').replace('lees solo fuentes.json.', 'corre scripts/no-existe.py.')
    script_ok = check(code_step, HERE.parent)
    results.append(('the command line reads --skill', (run_file('c.md', code_step), run_file('c.md', code_step, options=['--skill', str(SKILL)])) == (2, 1), []))
    compact_code = (EXAMPLES / 'malo-compacto-codigo.md').read_text(encoding='utf-8').replace('contarlos bien.', 'run `python3 scripts/no-existe.py`.')
    results.append(('compact code step with a missing script', any('script not found' in x for x in check(compact_code, SKILL)), []))
    results.append(('compact code step with its command', not check(compact_code), check(compact_code)))
    results.append(('code step with a missing script', any('script not found' in x for x in script_ok), script_ok))
    results.append(('code step with a script that exists', not check(code_step.replace('no-existe.py', 'check_paso.py'), SKILL), []))
    results.append(('a BOM does not hide the first line', run_file('bom.md', '﻿' + GOOD.split('\n', 1)[1]) == 2, []))
    results.append(('not UTF-8 is NOT_RUN', run_file('latin.md', GOOD, 'latin-1') == 2, []))
    results.append(('missing file is NOT_RUN', cli(['check_paso.py', str(HERE / 'no-existe.md')]) == 2, []))
    usage = [cli(['check_paso.py', *args]) for args in ([], ['--help'], ['a.md', '--otro', 'b'])]
    results.append(('usage is 64', usage == [64] * 3, usage))
    return results


def main():
    with contextlib.redirect_stdout(io.StringIO()):
        results = collect()
    ok = True
    for name, good, findings in results:
        ok &= good
        print(f"{'ok  ' if good else 'FAIL'} {name}{'' if good else ' ' + str(findings)}")
    print('selftest:', 'PASS' if ok else 'FAIL')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
