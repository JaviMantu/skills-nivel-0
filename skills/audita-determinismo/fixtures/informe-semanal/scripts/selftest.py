import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CIFRAS = ROOT / 'scripts' / 'cifras.py'
REUNIR = ROOT / 'scripts' / 'reunir.py'
EXIT = {'PASS': 0, 'FAIL': 1, 'NOT_RUN': 2}
GOOD_RISK = {'id': 'r1', 'riesgo': 'Hay 40 casos', 'impacto': 'alto', 'cita': 'Hay 40 casos', 'fuente': 'equipo-a.md', 'pagina': 1}


def contract(datos, fuente, estado='ok'):
    return {'estado': estado, 'version': '1', 'datos': datos, 'faltantes': [], 'supuestos': [], 'fuente': fuente}


def sources(texto):
    return contract({'semana': '2026-W50', 'archivos': [{'nombre': 'equipo-a.md', 'texto': texto}]}, 'informes/')


def risks(*items):
    return contract(list(items), 'fuentes.json')


GOOD_RISKS = risks(GOOD_RISK)


def risk(riesgo, **changes):
    return risks(dict(GOOD_RISK, riesgo=riesgo, **changes))


def without(doc, key):
    return {k: v for k, v in doc.items() if k != key}


EDGES = [
    ('riesgos is a bare list, not a contract', [GOOD_RISK], sources('Hay 40 casos.'), 'NOT_RUN'),
    ('riesgos is a number', 5, sources('Hay 40 casos.'), 'NOT_RUN'),
    ('riesgos with datos that is not a list', contract({'r1': GOOD_RISK}, 'fuentes.json'), sources('Hay 40 casos.'), 'NOT_RUN'),
    ('riesgos with faltantes as text', dict(risk('Hay 40 casos'), faltantes='nada'), sources('Hay 40 casos.'), 'NOT_RUN'),
    ('riesgos with a text instead of a riesgo', risks('Hay 40 casos'), sources('Hay 40 casos.'), 'NOT_RUN'),
    ('riesgos with supuestos as text', dict(risk('Hay 40 casos'), supuestos='nada'), sources('Hay 40 casos.'), 'NOT_RUN'),
    ('second riesgo with pagina 0', risks(GOOD_RISK, dict(GOOD_RISK, pagina=0)), sources('Hay 40 casos.'), 'NOT_RUN'),
    ('pagina that is true', risk('Hay 40 casos', pagina=True), sources('Hay 40 casos.'), 'NOT_RUN'),
    ('fuentes with a list as datos', risk('Hay 40 casos'), contract([], 'informes/'), 'NOT_RUN'),
    ('figures before and after the cita', GOOD_RISKS, sources('Eran 12. Hay 40 casos. Faltan 7.'), 'PASS'),
    ('riesgos without version', without(risk('Hay 40 casos'), 'version'), sources('Hay 40 casos.'), 'NOT_RUN'),
    ('fuentes without faltantes', risk('Hay 40 casos'), without(sources('Hay 40 casos.'), 'faltantes'), 'NOT_RUN'),
    ('riesgos with empty datos', risks(), sources('Hay 40 casos.'), 'NOT_RUN'),
    ('riesgos with estado error', contract([GOOD_RISK], 'fuentes.json', 'error'), sources('Hay 40 casos.'), 'NOT_RUN'),
    ('fuentes with estado error', risk('Hay 40 casos'), dict(sources('Hay 40 casos.'), estado='error'), 'NOT_RUN'),
    ('estado that is neither ok nor error', contract([GOOD_RISK], 'fuentes.json', 'listo'), sources('Hay 40 casos.'), 'NOT_RUN'),
    ('riesgo without id', risks({k: v for k, v in GOOD_RISK.items() if k != 'id'}), sources('Hay 40 casos.'), 'NOT_RUN'),
    ('riesgo without pagina', risks(without(GOOD_RISK, 'pagina')), sources('Hay 40 casos.'), 'NOT_RUN'),
    ('fuentes without archivos', risk('Hay 40 casos'), contract({'semana': '2026-W50'}, 'informes/'), 'NOT_RUN'),
    ('archivo without texto', risk('Hay 40 casos'), contract({'archivos': [{'nombre': 'equipo-a.md'}]}, 'informes/'), 'NOT_RUN'),
    ('empty datos', risks(), sources('Hay 40 casos.'), 'NOT_RUN'),
    ('impacto outside alto, medio, bajo', risk('Hay 40 casos', impacto='crítico'), sources('Hay 40 casos.'), 'FAIL'),
    ('a cita that is not word for word', risk('Hay 40 casos', cita='Son 40 casos'), sources('Hay 40 casos.'), 'FAIL'),
    ('a cita that cuts a figure at its start', risk('Hay casos', cita='200.000 casos'), sources('Hay 1.200.000 casos.'), 'FAIL'),
    ('a cita that cuts a percentage', risk('Hay casos', cita='5 % de los casos'), sources('Falla el 15 % de los casos.'), 'FAIL'),
    ('a cita that drops the unit', risk('Hay casos', cita='Falla el 15'), sources('Falla el 15 % de los casos.'), 'FAIL'),
    ('a cita that drops the scale', risk('Hay casos', cita='Hay 1,2'), sources('Hay 1,2 millones de casos.'), 'FAIL'),
    ('a cita that cuts a figure found elsewhere', risk('Hay casos', cita='200 casos'), sources('Hay 1.200 casos y 200 más.'), 'FAIL'),
    ('a cita that drops the unit of a figure found elsewhere', risk('Hay casos', cita='Falla el 15'), sources('Falla el 15 % de los casos en 15 oficinas.'), 'FAIL'),
    ('a cita that drops the scale of a figure found elsewhere', risk('Hay casos', cita='Hay 1,2'), sources('Hay 1,2 millones; el índice es 1,2.'), 'FAIL'),
    ('a cita that cuts a shortened amount', risk('Hay costo', cita='Costo de 3'), sources('Costo de 3 M€.'), 'FAIL'),
    ('a cita that cuts a date', risk('Hay plazo', cita='Vence 15/12'), sources('Vence 15/12/2026.'), 'FAIL'),
    ('a cita that cuts a figure written with spaces', risk('Hay casos', cita='200 000 casos'), sources('Hay 1 200 000 casos.'), 'FAIL'),
    ('a whole cita next to another figure', risk('Hay casos', cita='en 15 oficinas'), sources('Falla el 15 % de los casos en 15 oficinas.'), 'PASS'),
    ('a cita that cuts a word', risk('Hay 40 casos', cita='Hay 40 cas'), sources('Hay 40 casos.'), 'FAIL'),
    ('an empty cita', risk('Hay 40 casos', cita=' '), sources('Hay 40 casos.'), 'NOT_RUN'),
    ('riesgo without its sentence', risks(without(GOOD_RISK, 'riesgo')), sources('Hay 40 casos.'), 'NOT_RUN'),
]
COMPARISONS = [
    ('15 % against 15 %', 'Falla el 15 % de casos', 'Falla el 15 % de casos.', 'PASS'),
    ('15 % against 15 of each 100', 'Falla el 15 % de casos', 'Falla 15 de cada 100 casos.', 'PASS'),
    ('15 % against 0,15', 'Falla el 15 % de casos', 'Falla una fracción de 0,15.', 'PASS'),
    ('30 % against 3 of each 10', 'Falla el 30 % de casos', 'Falla 3 de cada 10 casos.', 'PASS'),
    ('15 % is not a bare 15', 'Falla el 15 % de casos', 'Hay 15 proveedores y 3 reuniones.', 'FAIL'),
    ('a bare 15 is not 15 %', 'Hay 15 proveedores', 'Falla el 15 % de casos.', 'FAIL'),
    ('3 m is 3, not millions', 'Muro de 3 m', 'Muro de 3 metros.', 'PASS'),
    ('2 m is not 2 millones', 'Hay 2 m', 'Hay 2 millones.', 'FAIL'),
    ('1.5 millones is 1,5 millones', '1.5 millones de registros', '1,5 millones de registros.', 'PASS'),
    ('1,2 milhão is 1.200.000', '1,2 milhão de registros', 'Há 1.200.000 registros.', 'PASS'),
    ('1.2 million is 1,200,000', '1.2 million records; 0.15 fail', 'There are 1,200,000 records. 15% fail.', 'PASS'),
    ('1.2 million is not 1,300,000', '1.2 million records', 'There are 1,300,000 records.', 'FAIL'),
    ('2 mil millones is 2.000 millones', 'Hay 2 mil millones', 'Hay 2.000 millones.', 'PASS'),
    ('2 mil millones is not 2.000', 'Hay 2 mil millones de registros', 'Hay 2.000 registros.', 'FAIL'),
    ('2 billion is not 2', 'We lost 2 billion', 'We lost 2 clients.', 'FAIL'),
    ('3 is not 3 billion', 'A loss of 3', 'A loss of 3 billion.', 'FAIL'),
    ('2 bilhões is not 2', 'Perdemos 2 bilhões', 'Perdemos 2 clientes.', 'FAIL'),
    ('1.5 millones is not 1 millón', '1.5 millones de registros', 'Hay 1 millón de registros.', 'FAIL'),
    ('0.125 is not 125', 'Falla una fracción de 0.125', 'Hay 125 casos.', 'FAIL'),
    ('125 is not 0.125', 'Hay 125 casos', 'Falla una fracción de 0.125.', 'FAIL'),
    ('0.125 is 12.5 %', 'A share of 0.125 fails', '12.5% of cases fail.', 'PASS'),
    ('.125 is 0,125', 'A share of .125 fails', 'Falla una fracción de 0,125.', 'PASS'),
    ('1,200 is 1.200', 'There are 1,200 cases', 'Hay 1.200 casos.', 'PASS'),
    ('1,200 is not 1,2', 'There are 1,200 cases', 'El índice es 1,2.', 'FAIL'),
    ('15 is not 15,000', 'There are 15 cases', 'There are 15,000 cases.', 'FAIL'),
    ('1.234,5 is 1,234.5', 'Son 1.234,5 horas', 'It took 1,234.5 hours.', 'PASS'),
    ('1.234,5 is not 1.234,9', 'Son 1.234,5 horas', 'Son 1.234,9 horas.', 'FAIL'),
    ('a code out of ten is not a ratio', 'Q3 de cada 10', 'Q3 de cada 10.', 'PASS'),
    ('1 200 000 is 1.200.000', 'Hay 1 200 000 registros', 'Hay 1.200.000 registros.', 'PASS'),
    ('200 is not 1 200 000', 'Hay 200 registros', 'Hay 1 200 000 registros.', 'FAIL'),
    ('15 por ciento is 15 %', 'Falla el 15 por ciento', 'Falla el 15 %.', 'PASS'),
    ('15 percent is not 15', 'It fails 15 percent', 'There are 15 cases.', 'FAIL'),
    ('15 out of 100 is 15 %', '15 out of 100 cases fail', '15% of cases fail.', 'PASS'),
    ('15 em cada 100 is 15 %', 'Falham 15 em cada 100 casos', 'Falham 15 % dos casos.', 'PASS'),
    ('15 de cada 10.000 is 0,15 %', 'Falla el 0,15 %', 'Fallan 15 de cada 10.000 casos.', 'PASS'),
    ('3 de cada 0 is not a figure of its own', 'Fallan 3 de cada 0', 'Fallan 3 casos.', 'FAIL'),
    ('200 is not 200k', 'Hay 200 registros', 'Hay 200k registros.', 'FAIL'),
    ('a date matches itself', 'Vence el 20.12.2026', 'El plazo vence el 20.12.2026.', 'PASS'),
    ('a date is not another date', 'Vence el 20.12.2026', 'El plazo vence el 21.12.2026.', 'FAIL'),
    ('a date is not made of two others', 'A vence el 15/12/2026', 'A vence el 20/12/2026 y B el 15/11/2026.', 'FAIL'),
    ('a date with its day and month swapped', 'Vence el 11-12-2026', 'Vence el 12-11-2026.', 'FAIL'),
    ('a time is not made of two others', 'Empieza a las 12:30', 'Hay turnos a las 10:30 y 12:00.', 'FAIL'),
    ('USD1.200 is not USD3.400', 'Costo USD1.200', 'Costo USD3.400.', 'FAIL'),
    ('Q4 is not Q3', 'Cierra en Q4', 'Cierra en Q3.', 'FAIL'),
    ('3 is not 3 M€', 'Costo de 3 €', 'Costo de 3 M€.', 'FAIL'),
    ('3 M€ matches itself', 'Costo de 3 M€', 'Costo de 3 M€.', 'PASS'),
    ('3 out of 10 after another out of', 'It ran out of 3 out of 10', 'It ran out of 3 out of 10.', 'PASS'),
    ('a range is not its first end', 'Faltan 10 casos', 'Faltan 10-15 casos.', 'FAIL'),
    ('a range matches itself', 'Faltan 10-15 casos', 'Faltan 10-15 casos.', 'PASS'),
    ('$1.200 is $1,200', 'Costo $1.200', 'It cost $1,200.', 'PASS'),
]
EDGES += [(name, risk(riesgo, cita=texto), sources(texto), expected) for name, riesgo, texto, expected in COMPARISONS]
DEEP = '[' * 100000 + ']' * 100000


def says(p, verdict):
    listed = '\n- ' in p.stdout
    return p.stdout.startswith(f'verdict: {verdict}') and listed == (verdict != 'PASS') and p.returncode == EXIT[verdict] and 'Traceback' not in p.stderr


def run(riesgos, fuentes):
    return subprocess.run([sys.executable, str(CIFRAS), str(riesgos), str(fuentes)], capture_output=True, text=True)


def run_edge(riesgos, fuentes):
    with tempfile.TemporaryDirectory() as d:
        r, f = Path(d) / 'riesgos.json', Path(d) / 'fuentes.json'
        r.write_text(json.dumps(riesgos), encoding='utf-8')
        f.write_text(json.dumps(fuentes), encoding='utf-8')
        return run(r, f)


def run_broken(kind):
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / 'fuentes.json'
        f.write_text(json.dumps(sources('Hay 40 casos.')), encoding='utf-8')
        r = Path(d) / 'riesgos.json'
        if kind == 'folder':
            r.mkdir()
        elif kind == 'deep':
            r.write_text(DEEP, encoding='utf-8')
        else:
            r.write_text(json.dumps(risk('Hay 40 casos')), encoding='utf-8')
            r.chmod(0)
            if os.access(str(r), os.R_OK):
                return None
        return run(r, f)


OTHER_WEEK = {
    'report from another week': 'Informe de la semana 49.',
    'last week naming this one': 'Informe de la semana 49.\n\nEl plan para la semana 50 es cerrar dos.',
    'next week naming this one': 'Informe de la semana 51. En la semana 50 cerramos 3 riesgos.',
    'same week of another year': 'Informe de la semana 50 de 2025.',
    'two weeks': 'Semana 50 y 49',
    'a range of weeks': 'Week 50-51',
    'title without a week': 'Informe del equipo B.\n\nSemana 50.',
}


def run_reunir(kind):
    with tempfile.TemporaryDirectory() as d:
        folder, out = Path(d) / 'informes', Path(d) / 'fuentes.json'
        if kind != 'missing folder':
            folder.mkdir()
            for f in (ROOT / 'evals' / 'informes').glob('*.md'):
                (folder / f.name).write_bytes(f.read_bytes())
        if kind == 'unreadable report':
            (folder / 'equipo-b.md').write_bytes(b'\xff\xfe\x00')
        if kind in OTHER_WEEK:
            (folder / 'equipo-b.md').write_text(OTHER_WEEK[kind], encoding='utf-8')
        if kind == 'report in English':
            report = folder / 'equipo-b.md'
            report.write_text(report.read_text(encoding='utf-8').replace('Informe de la semana 50', 'Report for week 50'), encoding='utf-8')
        if kind == 'blank line before the title':
            (folder / 'equipo-b.md').write_text('\n' + (folder / 'equipo-b.md').read_text(encoding='utf-8'), encoding='utf-8')
        if kind == 'a file nobody asked for':
            (folder / 'equipo-z.md').write_text('Informe de la semana 50.', encoding='utf-8')
        semana = '50' if kind == 'bad week' else '2026-W50'
        equipos = {'missing report': 'equipo-a,equipo-b,equipo-c', 'no teams': ' , ', 'an empty team name': 'equipo-a, ,equipo-b'}.get(kind, 'equipo-a,equipo-b')
        p = subprocess.run([sys.executable, str(REUNIR), str(folder), semana, equipos, str(out)], capture_output=True, text=True)
        made = json.loads(out.read_text(encoding='utf-8')) if out.is_file() else None
        if p.returncode == 0:
            good = json.loads((ROOT / 'evals' / 'bueno' / 'fuentes.json').read_text(encoding='utf-8'))
            return p, made['estado'] == 'ok' and (kind in ('report in English', 'blank line before the title') or made['datos'] == good['datos'])
        return p, kind in ('missing folder', 'bad week', 'no teams') or (made['estado'] == 'error' and len(made['faltantes']) == 1)


GATHER = [('two reports', 0), ('a file nobody asked for', 0), ('missing report', 2), ('unreadable report', 2),
          ('report in English', 0), *((kind, 2) for kind in OTHER_WEEK), ('missing folder', 2), ('bad week', 64),
          ('no teams', 64), ('an empty team name', 0), ('blank line before the title', 0)]


def main():
    ok = True
    for kind, expected in GATHER:
        p, shape = run_reunir(kind)
        good = shape and (p.returncode == 64 if expected == 64 else says(p, 'NOT_RUN' if expected else 'PASS'))
        ok &= good
        print(f"{'ok  ' if good else 'FAIL'} reunir.py {kind}: expected {expected}, exit {p.returncode}")
    for case in json.loads((ROOT / 'evals' / 'casos.json').read_text(encoding='utf-8')):
        folder = ROOT / case['carpeta']
        p = run(folder / 'riesgos.json', folder / 'fuentes.json')
        good = says(p, case['espera'])
        ok &= good
        print(f"{'ok  ' if good else 'FAIL'} {case['caso']}: expected {case['espera']}, exit {p.returncode}")
    for name, riesgos, fuentes, expected in EDGES:
        p = run_edge(riesgos, fuentes)
        good = says(p, expected)
        ok &= good
        print(f"{'ok  ' if good else 'FAIL'} {name}: expected {expected}, exit {p.returncode}")
    for kind in ('folder', 'deep', 'unreadable'):
        p = run_broken(kind)
        if p is None:
            print(f'skip riesgos.json {kind}: this user can read a file without permissions')
            continue
        good = says(p, 'NOT_RUN')
        ok &= good
        print(f"{'ok  ' if good else 'FAIL'} riesgos.json {kind}: expected NOT_RUN, exit {p.returncode}")
    for args in ([], ['--help', 'x']):
        p = subprocess.run([sys.executable, str(CIFRAS), *args], capture_output=True, text=True)
        ok &= p.returncode == 64
        print(f"{'ok  ' if p.returncode == 64 else 'FAIL'} cifras.py {args}: expected 64, exit {p.returncode}")
    for riesgo, named in (('Hay 41 casos', '41'), ('Falla el 15 %', '15 %'), ('Cierra en Q4', 'q4')):
        good = f'- r1: {named} is not in equipo-a.md' in run_edge(risk(riesgo), sources('Hay 40 casos.')).stdout
        ok &= good
        print(f"{'ok  ' if good else 'FAIL'} cifras.py names the figure that is missing: {named}")
    print('selftest:', 'PASS' if ok else 'FAIL')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
