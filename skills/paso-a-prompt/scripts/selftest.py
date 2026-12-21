import contextlib
import io
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from check_paso import check, main as cli  # noqa: E402

SKILL = HERE.parent
EXAMPLES = SKILL / 'examples'
CASES = json.loads((SKILL / 'evals' / 'casos.json').read_text(encoding='utf-8'))
GOOD = (EXAMPLES / 'bueno-riesgos.md').read_text(encoding='utf-8')
MUTANTS = json.loads((SKILL / 'evals' / 'mutants.json').read_text(encoding='utf-8'))
import check_01_candidatos
import check_02_entradas
import check_03_spec
import check_04_comprueba
import checks_common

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


def main():
    results = []
    for case in CASES:
        findings = check((SKILL / case['archivo']).read_text(encoding='utf-8'))
        good = not findings if case['espera'] == 'PASS' else any(case['hallazgo'] in x for x in findings)
        results.append((f"eval {case['caso']}", good, findings))
        said = printed_verdict(SKILL / case['archivo'])
        results.append((f"exit code and verdict of {case['caso']}",
                        said == (0 if case['espera'] == 'PASS' else 1, f"verdict: {case['espera']}", case['espera'] != 'PASS'), said))
    listed = {case['archivo'] for case in CASES}
    unlisted = sorted(f'examples/{f.name}' for f in EXAMPLES.glob('*.md') if f'examples/{f.name}' not in listed)
    results.append(('every example is an eval in evals/casos.json', not unlisted, unlisted))
    survivors = []
    for m in MUTANTS['mutants']:
        assert m['old'] in GOOD, m['id']
        findings = check(GOOD.replace(m['old'], m['new'], 1))
        killed = any(m['expect'] in x for x in findings)
        survivors += [] if killed else [m]
        results.append((f"mutant {m['id']}{' (critical)' if m['critico'] else ''}", killed, findings))
    plain = [m for m in MUTANTS['mutants'] if not m['critico']]
    results.append(('no critical mutant survives', not any(m['critico'] for m in survivors), survivors))
    results.append(('non-critical mutation score >= 0.9',
                    not plain or 1 - sum(not m['critico'] for m in survivors) / len(plain) >= 0.9, []))
    for m in MUTANTS['still_pass']:
        findings = check(GOOD.replace(m['old'], m['new']))
        results.append((f"still passes: {m['id']}", not findings, findings))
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
            ('step 2 passes the good inputs', check_02_entradas.check(saved('e.md', inputs)), False),
            ('step 2 fails an empty list', check_02_entradas.check(saved('e0.md', 'nada')), True),
            ('step 2 fails memory as origin', check_02_entradas.check(saved('e1.md', inputs.replace(
                'sale de la persona; por defecto', 'sale del contexto general del modelo; por defecto', 1))), True),
            ('step 3 passes the good step', check_03_spec.check(saved('p.md', GOOD)), False),
            ('step 3 leaves the other rules to step 4', check_03_spec.check(saved('p3.md', GOOD + '\nIMPORTANTE: lee todo.\n')), False),
            ('step 3 fails a step without Situación', check_03_spec.check(saved('p1.md', GOOD.replace(
                'S · Situación:', 'Situación', 1))), True),
            ('step 4 passes the good step', check_04_comprueba.check(saved('p4.md', GOOD)), False),
            ('step 4 reads --skill', check_04_comprueba.check([str(folder / 'p4.md'), '--skill', str(SKILL)]), False),
            ('step 4 fails the vague step', check_04_comprueba.check([str(EXAMPLES / 'malo-vago.md')]), True),
        ]
        for name, findings, should_fail in step_cases:
            results.append((name, bool(findings) == should_fail, findings))
        vague = str(EXAMPLES / 'malo-vago.md')
        results.append(('a step check that fails exits 1', checks_common.main('04', check_04_comprueba.check, 'u', [vague]) == 1, []))
        for module in (check_01_candidatos, check_02_entradas, check_03_spec, check_04_comprueba):
            wrong = ([], [vague, vague], [vague, '--otro', str(SKILL)], [vague, '--skill', str(SKILL), vague])
            codes = [checks_common.main('x', module.check, 'u', args) for args in wrong]
            results.append((f'{module.__name__} with the wrong arguments is 64', codes == [64] * len(wrong), codes))
        results.append(('a step check on a missing file is NOT_RUN',
                        checks_common.main('01', check_01_candidatos.check, 'u', [str(folder / 'none.md')]) == 2, []))
        results.append(('a step check without arguments is 64',
                        checks_common.main('01', check_01_candidatos.check, 'u', []) == 64, []))
    code_step = GOOD.replace('Quién: modelo', 'Quién: código').replace('lees solo fuentes.json.', 'corre scripts/no-existe.py.')
    script_ok = check(code_step, HERE.parent)
    results.append(('the command line reads --skill', (run_file('c.md', code_step), run_file('c.md', code_step, options=['--skill', str(SKILL)])) == (0, 1), []))
    results.append(('code step with a missing script', any('script not found' in x for x in script_ok), script_ok))
    results.append(('code step with a script that exists', not check(code_step.replace('no-existe.py', 'check_paso.py'), SKILL), []))
    results.append(('BOM passes', run_file('bom.md', '﻿' + GOOD) == 0, []))
    results.append(('not UTF-8 is NOT_RUN', run_file('latin.md', GOOD, 'latin-1') == 2, []))
    results.append(('missing file is NOT_RUN', cli(['check_paso.py', str(HERE / 'no-existe.md')]) == 2, []))
    usage = [cli(['check_paso.py', *args]) for args in ([], ['--help'], ['a.md', '--otro', 'b'])]
    results.append(('usage is 64', usage == [64] * 3, usage))
    ok = True
    for name, good, findings in results:
        ok &= good
        print(f"{'ok  ' if good else 'FAIL'} {name}{'' if good else ' ' + str(findings)}")
    print('selftest:', 'PASS' if ok else 'FAIL')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
