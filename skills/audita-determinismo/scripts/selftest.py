import contextlib
import io
import json
import os
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from audit_skill import READING, audit, audit_step, digest, frontmatter, main as cli, person_line, spans  # noqa: E402

SKILL = HERE.parent
FIXTURES = SKILL / 'fixtures'
CASES = json.loads((SKILL / 'evals' / 'casos.json').read_text(encoding='utf-8'))
MUTANTS = json.loads((SKILL / 'evals' / 'mutants.json').read_text(encoding='utf-8'))
EXIT = {'FAIL': 1, 'NOT_RUN': 2}
SELFTEST = ("import subprocess, sys\n"
            "subprocess.run([sys.executable, 'scripts/cifras.py', 'evals/casos.json'])\n"
            "print('selftest: PASS')\n")
DEEP = '[' * 100000 + ']' * 100000
DONE_3 = ('- Terminado: sale con 0. Con 1, vuelve al paso 2 con el error exacto. '
          'Después de tres intentos, o si el mismo error sale dos veces seguidas, para: lo resuelve una persona.\n')
GOOD = (FIXTURES / 'informe-semanal' / 'SKILL.md').read_text(encoding='utf-8')
HEADER = GOOD[:GOOD.index('\n---\n') + 5]
MUTATIONS = {
    'when as «usa esta skill cuando»': ('Se usa cuando', 'Usa esta skill cuando', set()),
    'name not in kebab-case': ('name: informe-semanal', 'name: Informe_Semanal', {'N1'}),
    'name of 65 characters': ('name: informe-semanal', 'name: ' + 'a' * 65, {'N1'}),
    'name different from the folder': ('name: informe-semanal', 'name: informe-mensual', {'N2'}),
    'long description': ('Se usa cuando piden', 'Reúne datos. ' * 80 + 'Se usa cuando piden', {'D2'}),
    'angle bracket in the description': ('Se usa cuando piden', 'Hace <b. Se usa cuando piden', {'D2'}),
    'closing angle bracket in the description': ('Se usa cuando piden', 'Hace b>. Se usa cuando piden', {'D2'}),
    'heading of a lower level inside a step': (DONE_3, '### Detalle\n\n' + DONE_3, set()),
    'colon inside a folded value': ('name: informe-semanal', 'name: informe-semanal\nnota: >-\n  uno: dos: tres', set()),
    'when_to_use without a use phrase': ('name: informe-semanal', 'name: informe-semanal\nwhen_to_use: riesgos', set()),
    'no when': ('Se usa cuando piden', 'Sirve si piden', {'D3'}),
    '«cuando» without a usage trigger': ('Se usa cuando piden', 'Hace cosas cuando piden', {'D3'}),
    'colon in an unquoted header': ('name: informe-semanal', 'name: informe-semanal\nversion: 1: beta', {'D5'}),
    'when in English': ('Se usa cuando piden', 'Use it when people ask for', set()),
    'missing script inside a code fence': ('Caso ficticio, con datos de práctica.',
                                           'Caso ficticio.\n\n```bash\npython3 scripts/no-existe.py\n```', {'F1'}),
    'no boundary': ('No sirve para resumir un solo documento.', '', {'D4'}),
    'ritual after an unclosed parenthesis': ('Caso ficticio, con datos de práctica.',
                                             'Caso ficticio (con datos de práctica.\n\nIMPORTANTE: lee todo.', {'B2'}),
    'quoted ritual': ('Caso ficticio, con datos de práctica.', 'La palabra «IMPORTANTE» no es una regla.', set()),
    'path with ./': ('Sus casos están en evals/casos.json.', 'Sus casos están en ./references/no-existe.md.', {'F1'}),
    'path with ../': ('Sus casos están en evals/casos.json.', 'Sus casos están en ../references/no-existe.md.', {'F1'}),
    'step without SPEC': (DONE_3, '', {'P2'}),
    'input that says nothing': ('sale de la persona; por defecto: alto y medio.', 'lo que haga falta.', {'P3'}),
    'code step with a missing script': ('`python3 scripts/cifras.py riesgos.json fuentes.json`',
                                        '`python3 scripts/no-existe.py`', {'F1', 'P3'}),
    'long body': ('Caso ficticio, con datos de práctica.', 'Línea.\n' * 520, {'B1'}),
}


import check_01_corre
import check_02_lectura
import check_03_entrega
import checks_common

def with_skill(text, extra=None):
    d = tempfile.TemporaryDirectory()
    folder = Path(d.name) / 'informe-semanal'
    (folder / 'scripts').mkdir(parents=True)
    for script in ('reunir.py', 'cifras.py'):
        (folder / 'scripts' / script).write_text('', encoding='utf-8')
    (folder / 'scripts' / 'selftest.py').write_text(SELFTEST, encoding='utf-8')
    (folder / 'evals').mkdir()
    (folder / 'tests').mkdir()
    (folder / 'evals' / 'casos.json').write_text('[{"espera": "FAIL"}]', encoding='utf-8')
    (folder / 'SKILL.md').write_bytes(text if isinstance(text, bytes) else text.encode('utf-8'))
    (folder / READING).write_text(signed(text if isinstance(text, str) else text.decode('utf-8-sig', 'replace')), encoding='utf-8')
    for name, content in (extra or {}).items():
        target = folder / name
        if content is None:
            target.unlink()
        else:
            target.write_bytes(content if isinstance(content, bytes) else content.encode('utf-8'))
    return d, folder


def signed(text, name='Test person'):
    body = frontmatter(text.replace('\r\n', '\n'))[1]
    return json.dumps({'pasos': digest([body[start:end] for _, start, end in spans(body)]), 'quien': name})


def codes(text, extra=None, run=False):
    d, folder = with_skill(text, extra)
    with d:
        return {f[0] for f in audit(folder, run)}


def defects(text, extra=None, run=False):
    return codes(text, extra, run) - {'P4'}


def exit_code(text, extra=None):
    d, folder = with_skill(text, extra)
    with d:
        return cli(['audit_skill.py', str(folder)])


def run_case(case):
    folder = SKILL / case['carpeta']
    got = {f[0] for f in audit(folder, run=case['codigos'] == ['P4'])} if folder.is_dir() else {'S0'}
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = cli(['audit_skill.py', str(folder)])
    lines = out.getvalue().splitlines()
    labels = [line.split(':')[0] for line in lines[1:] if not line.startswith(('- ', '  '))]
    assert labels == ['form', 'executed', 'person'], labels
    return got, (code, lines[0], {line.split()[1] for line in lines[1:] if line.startswith('- ')})


def printed(folder, *options):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        cli(['audit_skill.py', str(folder), *options])
    return out.getvalue()


def mutant_cases():
    for lang, step in MUTANTS['steps'].items():
        yield f'compact step in {lang} passes', defects(GOOD + '\n' + step), set()
    for m in MUTANTS['mutants']:
        step = MUTANTS['steps'][m['idioma']]
        assert m['old'] in step, m['id']
        yield f"mutant {m['id']}", defects(GOOD + '\n' + step.replace(m['old'], m['new'], 1)), {m['code']}


def own_mutants(skill):
    text = (skill / 'SKILL.md').read_text(encoding='utf-8')
    for n, start, end in spans(text):
        for kind, pattern, new in (('input', r'^(- \{\{[^{}]+\}\}: ).*$', r'\1the usual one.'), ('Done', r'^- Done:.*$', '- Done: it is good.')):
            mutant = re.sub(pattern, new, text[start:end], count=1, flags=re.M)
            assert mutant != text[start:end], (skill.name, n, kind)
            yield f'{skill.name} step {n} without its {kind}', {f[0] for f in audit_step(n, mutant, skill)} & {'P3'}, {'P3'}


def output_cases():
    plain, ran = printed(FIXTURES / 'compacto-completo'), printed(FIXTURES / 'compacto-completo', '--run')
    yield 'form counts steps and inputs', 'form: SKILL.md read; steps: 4 (0 long, 4 compact); inputs: 6.' in plain
    yield 'form says who reads when_to_use', '\n  when_to_use: only Claude Code reads it' in plain
    yield 'without --run nothing ran', '\nexecuted: nothing; without --run' in plain
    yield 'with --run it says what ran', '\nexecuted: scripts/selftest.py, exit 0.' in ran
    yield 'person names the step that sends', '\nperson: step 4 (enviar): ' in plain
    for verb in ('borrarlos', 'bórralo', 'eliminarlos', 'publicarlo', 'publícala', 'pagarla', 'págalo', 'envíalo', 'enviárselo', 'desplegarlo', 'enviá-lo', 'apagá-los', 'excluí-la'):
        yield f'person names a step that says «{verb}»', person_line([(4, f'P: {verb} hoy.')]).startswith(f'person: step 4 ({verb.split("-")[0]}): ')
    yield 'person does not take a noun for a verb', person_line([(4, 'P: leer los pagos, la page y las publicaciones.')]).startswith('person: Whether')
    yield 'person skips a step that says it does not send', '\nperson: Whether each step' in printed(FIXTURES / 'informe-semanal')
    found = json.loads(printed(FIXTURES / 'mala', '--json'))
    yield '--json gives the step', [f['step'] for f in found if f['code'] == 'P2'] == [1, 2] and all(f['step'] is None for f in found if f['code'] != 'P2')
    yield 'a folder that does not exist read nothing', 'form: nothing read' in printed(FIXTURES / 'no-existe', '--run') and 'executed: nothing' in printed(FIXTURES / 'no-existe', '--run')
    yield 'the evals bring at least three empty steps that passed before', sum(c.get('antes') == 'PASS' and c['espera'] == 'FAIL' for c in CASES) >= 3
    yield 'critical mutants cover the three languages', {m['idioma'] for m in MUTANTS['mutants'] if m['critico']} == {'en', 'es', 'pt'}


def reading_cases():
    def noted(text):
        return {READING: text}
    def said(text, extra=None):
        d, folder = with_skill(text, extra)
        with d:
            code = cli(['audit_skill.py', str(folder)])
            return code, printed(folder)
    unread = 'P4 no person has signed a reading'
    for name in ('Test person', 'Claude', 'GPT-4', 'el modelo', '0'):
        code, out = said(GOOD, noted(signed(GOOD, name)))
        yield f'a reading signed «{name}» never approves, and the name shows', code == 2 and out.startswith('verdict: NOT_RUN\n') and f'signed «{name}», and no script proves who signed' in out, True
    for name in ('', ' ', '<name>', '—'):
        yield f'«{name}» is not a name', unread in said(GOOD, noted(signed(GOOD, name)))[1], True
    for text in ('{', '[]', '{}', '"x"', '{"pasos": 1, "quien": 2}'):
        yield f'a reading file with {text}', unread in said(GOOD, noted(text))[1], True
    yield 'steps that nobody read', unread in said(GOOD, {READING: None})[1], True
    yield 'the reading of steps that changed', unread in said(GOOD.replace('riesgos.json', 'riesgo.json'), noted(signed(GOOD)))[1], True
    yield 'the reading outlives a change outside the steps', unread in said(GOOD.replace('Caso ficticio', 'Caso inventado'), noted(signed(GOOD)))[1], False
    yield 'the finding gives the row to save', signed(GOOD, '<name>') in said(GOOD, {READING: None})[1], True
    empty = GOOD.replace('sale de la persona; por defecto: alto y medio.', 'lo que haga falta.', 1)
    yield 'a signed reading does not cover an empty input', codes(empty), {'P3'}
    yield 'an empty input comes before the reading', codes(empty, {READING: None}), {'P3'}


def secret_case():
    os.environ['FAKE_TOKEN'] = 'not-a-secret'
    leaky = 'import os\nNAMES = "subprocess scripts/cifras.py evals"\nraise SystemExit("FAKE_TOKEN" in os.environ)\n'
    try:
        return 'the audited selftest does not see the variables of the session', defects(GOOD, {'scripts/selftest.py': leaky}, run=True), set()
    finally:
        del os.environ['FAKE_TOKEN']


def collect():
    results = []
    for case in CASES:
        got, said = run_case(case)
        expected = set(case['codigos'])
        results.append((f"eval {case['caso']}", got == expected and said == (EXIT[case['espera']], f"verdict: {case['espera']}", expected), got, expected))
    for name, (old, new, expected) in MUTATIONS.items():
        assert old in GOOD, name
        got = defects(GOOD.replace(old, new, 1))
        results.append((f'mutation {name}', got == expected, got, expected))
    cases = [
        ('no SKILL.md', defects(GOOD, {'SKILL.md': None}), {'S1'}),
        ('no description', defects('---\nname: informe-semanal\n---\n' + GOOD[len(HEADER):]), {'D1'}),
        ('no numbered steps', defects(HEADER + 'Lee los informes y resume los riesgos.\n'), {'P1'}),
        ('BOM before the frontmatter', defects(b'\xef\xbb\xbf' + GOOD.encode('utf-8')), set()),
        ('CRLF', defects(GOOD.replace('\n', '\r\n')), set()),
        ('not UTF-8', defects(GOOD.encode('latin-1')), {'S3'}),
        ('empty evals and empty selftest', defects(GOOD, {'evals/casos.json': None, 'scripts/selftest.py': ''}), {'E1', 'F1'}),
        ('evals without a failing case', defects(GOOD, {'evals/casos.json': '[{"espera": "PASS"}]', 'scripts/selftest.py': ''}), {'E1'}),
        ('last step ends at the next section', defects(GOOD.replace(DONE_3, '') + '\n## Notas\n\n- Terminado: sale con 0 y deja 3 archivos.\n'),
         {'P2'}),
        ('evals that only pass and a selftest that only prints',
         defects(GOOD, {'evals/casos.json': '[{"espera": "PASS", "nota": "la cifra no falla"}]', 'scripts/selftest.py': 'print(1)\n'}),
         {'E1'}),
        ('selftest that reads evals/ with no failing case', defects(GOOD, {'evals/casos.json': '[{"espera": "PASS"}]'}), {'E1'}),
        ('failing eval and no selftest', defects(GOOD, {'scripts/selftest.py': None}), {'E1'}),
        ('selftest that only prints «evals»', defects(GOOD, {'scripts/selftest.py': 'print("evals")\n'}), {'E1'}),
        ('selftest that runs the script and never names evals/', defects(GOOD, {'scripts/selftest.py': 'import cifras\n'}), {'E1'}),
        ('selftest that only names the script file', defects(GOOD, {'scripts/selftest.py': 'print("evals cifras.py")\n'}), {'E1'}),
        ('selftest that runs something else', defects(GOOD, {'scripts/selftest.py': 'import subprocess\nprint("evals")\n'}), {'E1'}),
        ('selftest that is not UTF-8', defects(GOOD, {'scripts/selftest.py': b'\xff\xfe'}), {'E1'}),
        ('evals that are not UTF-8', defects(GOOD, {'evals/casos.json': b'\xff\xfe'}), {'E1'}),
        ('gate script that is not UTF-8', defects(GOOD, {'scripts/selftest.py': None, 'scripts/check.sh': b'\xff\xfe'}), {'E1'}),
        ('evals with a loose text among the cases', defects(GOOD, {'evals/casos.json': '["nota", {"espera": "FAIL"}]'}), set()),
        ('--run without a selftest', defects(GOOD, {'scripts/selftest.py': None}, run=True), {'E1'}),
        ('selftest that only names the script', defects(GOOD, {'scripts/selftest.py': 'print("evals cifras")\n'}), {'E1'}),
        ('selftest that imports the script on evals/', defects(GOOD, {'scripts/selftest.py': "import cifras\nprint(open('evals/casos.json').read())\n"}),
         set()),
        ('compact SPEC step (Who, Expected inputs, S, P, E, C)', defects(GOOD + '\n## 9 · Compacto\n\nWho: model. Expected inputs: {{tema}} from the person (missing: ask «¿Qué tema?» and stop).\n'
                 'S: the person has a topic. P: write the outline. E: `outline.md`; `check_09.py` exits 0. C: one page.\n'), set()),
        ('compact step with an undeclared input', defects(GOOD + ('\n## 9 · Compacto\n\nWho: model. Expected inputs: {{tema}} from the person (missing: ask «¿Qué tema?» and stop).\n'
                 'S: the person has a topic. P: write the outline. E: `outline.md`; `check_09.py` exits 0. C: one page.\n').replace('one page.', 'one page about {{otro}}.')), {'P3'}),
        ('compact step without E', defects(GOOD + ('\n## 9 · Compacto\n\nWho: model. Expected inputs: {{tema}} from the person (missing: ask «¿Qué tema?» and stop).\n'
                 'S: the person has a topic. P: write the outline. E: `outline.md`; `check_09.py` exits 0. C: one page.\n').replace(' E: `outline.md`; `check_09.py` exits 0.', '')), {'P2'}),
        ('gate script that runs the engine selftest on known-bad specs',
         defects(GOOD, {'scripts/selftest.py': None, 'evals/casos.json': '[]', 'scripts/check.sh': 'python3 "$HERE/cifras.py" selftest\n',
                      'tests/negative.json': '[{"error_contains": "bad"}]'}), set()),
        ('gate script that never runs a selftest',
         defects(GOOD, {'scripts/selftest.py': None, 'evals/casos.json': '[]', 'scripts/check.sh': 'echo ok\n',
                      'tests/negative.json': '[{"error_contains": "bad"}]'}), {'E1'}),
        ('«espera» with a trailing space', defects(GOOD, {'evals/casos.json': '[{"espera": "FAIL "}]'}), set()),
        ('selftest that fails with --run', defects(GOOD, {'scripts/selftest.py': SELFTEST.replace("print('selftest: PASS')", 'raise SystemExit(1)')}, run=True), {'E2'}),
    ]
    cases += [('when_to_use says when', defects(GOOD.replace('Se usa cuando piden', 'Pedidos:', 1).replace('name: informe-semanal', 'name: informe-semanal\nwhen_to_use: "Usar cuando piden riesgos"', 1)), set()),
              *mutant_cases(), *own_mutants(SKILL), *reading_cases(), secret_case()]
    results.extend((name, got == exp, got, exp) for name, got, exp in cases)
    results.extend((name, good, None, None) for name, good in output_cases())
    folded = frontmatter('---\nname: x\ndescription: >-\n  Una línea\n  y otra.\n---\nCuerpo')[0]['description']
    results.append(('folded description is joined', folded == 'Una línea y otra.', folded, 'Una línea y otra.'))
    header = frontmatter('---\n  suelto\nname: x\nclave rara: y\nmetadata:\n  name: otro\nfin\n---\nCuerpo')[0]
    results.append(('only top-level keys are fields', header == {'name': 'x', 'metadata': 'name: otro'}, header, None))
    for skill in (HERE.parent, HERE.parent.parent / 'paso-a-prompt'):
        if (skill / 'SKILL.md').is_file():
            got = {f[0] for f in audit(skill)}
            results.append((f'audits {skill.name}', got <= {'P4'}, got, {'P4'}))
    results.append(('not UTF-8 exits 2', exit_code(GOOD.encode('latin-1')) == 2, None, None))
    deep = defects(GOOD, {'evals/casos.json': DEEP})
    results.append(('evals nested too deep is S3', deep == {'S3'}, deep, {'S3'}))
    results.append(('evals nested too deep exits 2', exit_code(GOOD, {'evals/casos.json': DEEP}) == 2, None, None))
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        cli(['audit_skill.py', str(FIXTURES / 'sin-frontmatter'), '--json'])
    results.append(('--json gives the findings', [f['code'] for f in json.loads(out.getvalue())] == ['S2'], None, None))
    usage = [cli(['audit_skill.py', *args]) for args in ([], ['--help'], ['a', 'b'])]
    results.append(('usage is 64', usage == [64] * 3, usage, None))
    results.append(('missing folder is NOT_RUN', cli(['audit_skill.py', str(FIXTURES / 'no-existe')]) == 2, None, None))
    with tempfile.TemporaryDirectory() as d:
        folder = Path(d)
        def saved(name, text):
            (folder / name).write_text(text, encoding='utf-8')
            return str(folder / name)
        audit_out = saved('audit.txt', 'verdict: FAIL\n- N1 name is not kebab-case. Fix: rename.\n- D3 no use clause. Fix: add it.\n')
        steps = [
            ('step 1 passes when the audit ran', check_01_corre.check([str(FIXTURES / 'informe-semanal')]), False),
            ('step 1 passes when only the reading is missing', check_01_corre.check([str(FIXTURES / 'terminado-deseo')]), False),
            ('step 1 reads --run', check_01_corre.check([str(FIXTURES / 'informe-semanal'), '--run']), False),
            ('step 2 passes four marked readings', check_02_lectura.check([saved('o.md', '- Lectura: a\n- Lectura: b\n- sin observación\n- Lectura: d\n')]), False),
            ('step 2 reads only the filled list lines', check_02_lectura.check([saved('o2.md', 'Lectura\n- \n' + '- Lectura: a\n' * 4)]), False),
            ('step 2 fails three readings', check_02_lectura.check([saved('o3.md', '- Lectura: a\n- Lectura: b\n- Lectura: c\n')]), True),
            ('step 2 fails an unmarked reading', check_02_lectura.check([saved('o4.md', '- a\n- Lectura: b\n- Lectura: c\n- Lectura: d\n')]), True),
            ('step 3 passes one row per code', check_03_entrega.check([saved('r.md', 'N9 va fuera de la tabla.\n| Código | Arreglo |\n|---|---|\n| N1 | rename |\n| D3 | add it |\n'), audit_out]), False),
            ('step 3 fails a missing code', check_03_entrega.check([saved('r1.md', '| N1 | rename |\n'), audit_out]), True),
            ('step 3 fails a code the script did not give', check_03_entrega.check([saved('r2.md', '| Código | Arreglo |\n|---|---|\n| N1 | rename |\n| D3 | add it |\n| N2 | revisar a mano |\n'), audit_out]), True),
        ]
        judged = saved('a2.txt', 'verdict: FAIL\n- P3 step 2: E is not checkable. Fix: x.\nform: x\nexecuted: nothing\nperson: step 4 (send): does a person say yes? Whether each step asks for the right thing.\n')
        rows = {'both': '| P3 | 2 | x | y |\n| Lectura | paso 4 | envía sin un sí | pedirlo |\n', 'one line for two steps': '| P3 | steps 1 and 2 | x | y |\n| Reading | 4 | x | y |\n',
                'no step number': '| P3 | x | y |\n| Reading | 4 | x | y |\n', 'loose prose': '| P3 | 2 | x | y |\nEl paso 4 envía sin un sí.\n',
                'a code instead of a reading': '| P3 | 2 | x | y |\n| P3 | 4 | x | y |\n'}
        steps += [(f'step 3 with {name}', check_03_entrega.check([saved(f'j{i}.md', row), judged]), i > 1) for i, (name, row) in enumerate(rows.items())]
        for name, findings, should_fail in steps:
            results.append((name, bool(findings) == should_fail, findings, None))
        results.append(('a step check that fails exits 1',
                        checks_common.main('02', check_02_lectura.check, 'u', [str(folder / 'o3.md')]) == 1, None, None))
        results.append(('a step check on a folder is NOT_RUN', checks_common.main('02', check_02_lectura.check, 'u', [d]) == 2, None, None))
        for module, wrong in ((check_01_corre, ([], [d, '--otro'], [d, '--run', d])), (check_02_lectura, ([], [d, d])), (check_03_entrega, ([], [d], [d, d, d]))):
            got = [checks_common.main('x', module.check, 'u', args) for args in wrong]
            results.append((f'{module.__name__} with the wrong arguments is 64', got == [64] * len(wrong), got, None))
        results.append(('step 1 on a missing folder is NOT_RUN',
                        checks_common.main('01', check_01_corre.check, 'u', [str(folder / 'none')]) == 2, None, None))
    return results


def main():
    with contextlib.redirect_stdout(io.StringIO()):
        results = collect()
    ok = True
    for name, good, got, expected in results:
        ok &= good
        print(f"{'ok  ' if good else 'FAIL'} {name}{'' if good else f': {sorted(got or [])} expected {sorted(expected or [])}'}")
    print('selftest:', 'PASS' if ok else 'FAIL')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
