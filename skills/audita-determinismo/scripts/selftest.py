import contextlib
import io
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from audit_skill import audit, frontmatter, main as cli  # noqa: E402

SKILL = HERE.parent
FIXTURES = SKILL / 'fixtures'
CASES = json.loads((SKILL / 'evals' / 'casos.json').read_text(encoding='utf-8'))
EXIT = {'PASS': 0, 'FAIL': 1, 'NOT_RUN': 2}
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
    'input from memory': ('sale de la persona; por defecto: alto y medio.', 'sale del conocimiento general; por defecto: alto.', {'P3'}),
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
    for name, content in (extra or {}).items():
        target = folder / name
        if content is None:
            target.unlink()
        else:
            target.write_bytes(content if isinstance(content, bytes) else content.encode('utf-8'))
    return d, folder


def codes(text, extra=None, run=False):
    d, folder = with_skill(text, extra)
    with d:
        return {c for c, _, _ in audit(folder, run)}


def exit_code(text, extra=None):
    d, folder = with_skill(text, extra)
    with d:
        return cli(['audit_skill.py', str(folder)])


def run_case(case):
    folder = SKILL / case['carpeta']
    got = {c for c, _, _ in audit(folder, run=case['espera'] == 'PASS')} if folder.is_dir() else {'S0'}
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = cli(['audit_skill.py', str(folder)])
    lines = out.getvalue().splitlines()
    return got, (code, lines[0], {line.split()[1] for line in lines[1:]})


def main():
    results = []
    for case in CASES:
        got, said = run_case(case)
        expected = set(case['codigos'])
        results.append((f"eval {case['caso']}", got == expected and said == (EXIT[case['espera']], f"verdict: {case['espera']}", expected), got, expected))
    for name, (old, new, expected) in MUTATIONS.items():
        assert old in GOOD, name
        got = codes(GOOD.replace(old, new, 1))
        results.append((f'mutation {name}', got == expected, got, expected))
    cases = [
        ('no SKILL.md', codes(GOOD, {'SKILL.md': None}), {'S1'}),
        ('no description', codes('---\nname: informe-semanal\n---\n' + GOOD[len(HEADER):]), {'D1'}),
        ('no numbered steps', codes(HEADER + 'Lee los informes y resume los riesgos.\n'), {'P1'}),
        ('BOM before the frontmatter', codes(b'\xef\xbb\xbf' + GOOD.encode('utf-8')), set()),
        ('CRLF', codes(GOOD.replace('\n', '\r\n')), set()),
        ('not UTF-8', codes(GOOD.encode('latin-1')), {'S3'}),
        ('empty evals and empty selftest', codes(GOOD, {'evals/casos.json': None, 'scripts/selftest.py': ''}), {'E1', 'F1'}),
        ('evals without a failing case', codes(GOOD, {'evals/casos.json': '[{"espera": "PASS"}]', 'scripts/selftest.py': ''}), {'E1'}),
        ('last step ends at the next section', codes(GOOD.replace(DONE_3, '') + '\n## Notas\n\n- Terminado: sale con 0 y deja 3 archivos.\n'),
         {'P2'}),
        ('evals that only pass and a selftest that only prints',
         codes(GOOD, {'evals/casos.json': '[{"espera": "PASS", "nota": "la cifra no falla"}]', 'scripts/selftest.py': 'print(1)\n'}),
         {'E1'}),
        ('selftest that reads evals/ with no failing case', codes(GOOD, {'evals/casos.json': '[{"espera": "PASS"}]'}), {'E1'}),
        ('failing eval and no selftest', codes(GOOD, {'scripts/selftest.py': None}), {'E1'}),
        ('selftest that only prints «evals»', codes(GOOD, {'scripts/selftest.py': 'print("evals")\n'}), {'E1'}),
        ('selftest that runs the script and never names evals/', codes(GOOD, {'scripts/selftest.py': 'import cifras\n'}), {'E1'}),
        ('selftest that only names the script file', codes(GOOD, {'scripts/selftest.py': 'print("evals cifras.py")\n'}), {'E1'}),
        ('selftest that runs something else', codes(GOOD, {'scripts/selftest.py': 'import subprocess\nprint("evals")\n'}), {'E1'}),
        ('selftest that is not UTF-8', codes(GOOD, {'scripts/selftest.py': b'\xff\xfe'}), {'E1'}),
        ('evals that are not UTF-8', codes(GOOD, {'evals/casos.json': b'\xff\xfe'}), {'E1'}),
        ('gate script that is not UTF-8', codes(GOOD, {'scripts/selftest.py': None, 'scripts/check.sh': b'\xff\xfe'}), {'E1'}),
        ('evals with a loose text among the cases', codes(GOOD, {'evals/casos.json': '["nota", {"espera": "FAIL"}]'}), set()),
        ('--run without a selftest', codes(GOOD, {'scripts/selftest.py': None}, run=True), {'E1'}),
        ('selftest that only names the script', codes(GOOD, {'scripts/selftest.py': 'print("evals cifras")\n'}), {'E1'}),
        ('selftest that imports the script on evals/', codes(GOOD, {'scripts/selftest.py': "import cifras\nprint(open('evals/casos.json').read())\n"}),
         set()),
        ('compact SPEC step (Who, Expected inputs, S, P, E, C)', codes(GOOD + '\n## 9 · Compacto\n\nWho: model. Expected inputs: {{tema}} from the person (missing: ask «¿Qué tema?» and stop).\n'
                 'S: the person has a topic. P: write the outline. E: `outline.md`; `check_09.py` exits 0. C: one page.\n'), set()),
        ('compact step with an undeclared input', codes(GOOD + ('\n## 9 · Compacto\n\nWho: model. Expected inputs: {{tema}} from the person (missing: ask «¿Qué tema?» and stop).\n'
                 'S: the person has a topic. P: write the outline. E: `outline.md`; `check_09.py` exits 0. C: one page.\n').replace('one page.', 'one page about {{otro}}.')), {'P3'}),
        ('compact step without E', codes(GOOD + ('\n## 9 · Compacto\n\nWho: model. Expected inputs: {{tema}} from the person (missing: ask «¿Qué tema?» and stop).\n'
                 'S: the person has a topic. P: write the outline. E: `outline.md`; `check_09.py` exits 0. C: one page.\n').replace(' E: `outline.md`; `check_09.py` exits 0.', '')), {'P2'}),
        ('gate script that runs the engine selftest on known-bad specs',
         codes(GOOD, {'scripts/selftest.py': None, 'evals/casos.json': '[]', 'scripts/check.sh': 'python3 "$HERE/cifras.py" selftest\n',
                      'tests/negative.json': '[{"error_contains": "bad"}]'}), set()),
        ('gate script that never runs a selftest',
         codes(GOOD, {'scripts/selftest.py': None, 'evals/casos.json': '[]', 'scripts/check.sh': 'echo ok\n',
                      'tests/negative.json': '[{"error_contains": "bad"}]'}), {'E1'}),
        ('«espera» with a trailing space', codes(GOOD, {'evals/casos.json': '[{"espera": "FAIL "}]'}), set()),
        ('selftest that fails with --run', codes(GOOD, {'scripts/selftest.py': SELFTEST.replace("print('selftest: PASS')", 'raise SystemExit(1)')}, run=True), {'E2'}),
    ]
    results.extend((name, got == exp, got, exp) for name, got, exp in cases)
    folded = frontmatter('---\nname: x\ndescription: >-\n  Una línea\n  y otra.\n---\nCuerpo')[0]['description']
    results.append(('folded description is joined', folded == 'Una línea y otra.', folded, 'Una línea y otra.'))
    header = frontmatter('---\n  suelto\nname: x\nclave rara: y\nmetadata:\n  name: otro\nfin\n---\nCuerpo')[0]
    results.append(('only top-level keys are fields', header == {'name': 'x', 'metadata': 'name: otro'}, header, None))
    for skill in (HERE.parent, HERE.parent.parent / 'paso-a-prompt'):
        if (skill / 'SKILL.md').is_file():
            got = {c for c, _, _ in audit(skill)}
            results.append((f'audits {skill.name}', not got, got, set()))
    results.append(('not UTF-8 exits 2', exit_code(GOOD.encode('latin-1')) == 2, None, None))
    deep = codes(GOOD, {'evals/casos.json': DEEP})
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
            ('step 1 reads --run', check_01_corre.check([str(FIXTURES / 'informe-semanal'), '--run']), False),
            ('step 2 passes four marked readings', check_02_lectura.check([saved('o.md', '- Lectura: a\n- Lectura: b\n- sin observación\n- Lectura: d\n')]), False),
            ('step 2 reads only the filled list lines', check_02_lectura.check([saved('o2.md', 'Lectura\n- \n' + '- Lectura: a\n' * 4)]), False),
            ('step 2 fails three readings', check_02_lectura.check([saved('o3.md', '- Lectura: a\n- Lectura: b\n- Lectura: c\n')]), True),
            ('step 2 fails an unmarked reading', check_02_lectura.check([saved('o4.md', '- a\n- Lectura: b\n- Lectura: c\n- Lectura: d\n')]), True),
            ('step 3 passes one row per code', check_03_entrega.check([saved('r.md', 'N9 va fuera de la tabla.\n| Código | Arreglo |\n|---|---|\n| N1 | rename |\n| D3 | add it |\n'), audit_out]), False),
            ('step 3 fails a missing code', check_03_entrega.check([saved('r1.md', '| N1 | rename |\n'), audit_out]), True),
            ('step 3 fails a code the script did not give', check_03_entrega.check([saved('r2.md', '| Código | Arreglo |\n|---|---|\n| N1 | rename |\n| D3 | add it |\n| N2 | revisar a mano |\n'), audit_out]), True),
        ]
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
    ok = True
    for name, good, got, expected in results:
        ok &= good
        print(f"{'ok  ' if good else 'FAIL'} {name}{'' if good else f': {sorted(got or [])} expected {sorted(expected or [])}'}")
    print('selftest:', 'PASS' if ok else 'FAIL')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
