import json
import re
import sys
from decimal import Decimal
from pathlib import Path

SCALE = {**dict.fromkeys(('mil', 'thousand'), 10**3),
         **dict.fromkeys(('millones', 'millón', 'millon', 'milhões', 'milhão', 'million'), 10**6),
         **dict.fromkeys(('mil millones', 'mil milhões', 'billion', 'bilhões', 'bilhão'), 10**9),
         **dict.fromkeys(('billones', 'billón', 'billon', 'trillion', 'trilhões', 'trilhão'), 10**12)}
PERCENT = ('por ciento', 'por cento', 'per cent', 'percent')
UNITS = '|'.join(name.replace(' ', r'\s+') for name in sorted((*SCALE, *PERCENT), key=len, reverse=True))
SPACE = '[ \u00a0\u2009\u202f]'
JOIN = "(?:[-–./:,^×+]|['’](?=\\d))"
WORD = rf'(?=\S*\d)\w+(?:{JOIN}\w+)*'
ABBREVIATED = r'(?-i:MM|[kKM](?:USD|EUR)?|bn|mn|mln)\b[€$£]?'
DIGITS = rf'(?<!\w)(?<!\w[-–./:,^×+])(?:[1-9]\d{{0,2}}(?:{SPACE}\d{{3}})+(?:[.,]\d+)?(?!{JOIN}?\w)|(?:(?<![\w.,])[.,])?{WORD})'
NUMBER = re.compile(rf'({DIGITS})(?:\s*(%|(?:{UNITS})\b)|\s+({ABBREVIATED}))?', re.I)
RATIO = re.compile(rf'({DIGITS})\s+(?:de\s+cada|em\s+cada|of\s+every|out\s+of)\s+({DIGITS})(?!\w)', re.I)
GROUPED = re.compile(r'([1-9]\d{0,2}(?:([., ])\d{3})(?:\2\d{3})*)(?:(?!\2)[.,](\d+))?')
PLAIN = re.compile(r'(\d*)(?:[.,](\d+))?')
HAS_DIGIT = re.compile(r'\d')
CONTRACT = ('estado', 'version', 'datos', 'faltantes', 'supuestos', 'fuente')
IMPACTS = ('alto', 'medio', 'bajo', 'médio', 'baixo', 'high', 'medium', 'low')
USAGE = ('usage: cifras.py <riesgos.json> <fuentes.json>\n'
         'both files are contracts with estado (ok|error), version, datos, faltantes, supuestos and fuente\n'
         'checks that each cita is copied word for word from its fuente, with no word or figure cut, that every number in each riesgo and cita appears there, '
         'and that impacto is alto, medio or bajo\n'
         'a % only matches a % or its decimal form (15 % matches 15 %, 0,15 or 15 de cada 100), never a bare 15\n'
         'one separator before exactly three digits marks thousands (1.200 and 1,200 are 1200) unless the number starts with 0 (0.125 and 0,125 are 0.125); '
         'with two kinds of separator the last one marks decimals\n'
         'it reads 1.200.000, 1,200,000, 1 200 000, 1,2 millones, 1,2 milhão, 1.2 million, 2 mil millones, 2 bilhões, 2 billion, 15 por ciento and 15 percent\n'
         'any other word with a digit (20/12/2026, 12:30, 10-15, Q4, 200k, USD1.200) and a shortened amount (3 M€, 3 MM) must be written the same way in both; a minus sign is ignored\n'
         'limit: it does not read numbers written as words (twenty contracts)\n'
         'limit: it compares numbers, not their meaning; a person checks meaning when approving the report\n'
         'exits 0 PASS, 1 FAIL, 2 NOT_RUN (unreadable or malformed input, empty datos, or a contract with estado: error), '
         '64 usage')


def number(digits):
    digits = re.sub(SPACE, ' ', digits)
    grouped, plain = GROUPED.fullmatch(digits), PLAIN.fullmatch(digits)
    if grouped:
        return Decimal(re.sub(r'\D', '', grouped[1]) + '.' + (grouped[3] or '0'))
    return Decimal((plain[1] or '0') + '.' + (plain[2] or '0')) if plain else None


def verbatim(text):
    return {('text', ' '.join(text.lower().split()))}


def percent(value):
    return {('pct', value), ('num', value / 100)}


def ratio(text, part, whole):
    part, whole = number(part), number(whole)
    return percent(100 * part / whole) if part is not None and whole else verbatim(text)


def figure(text, digits, unit, abbreviated):
    value, unit = number(digits), ' '.join(unit.lower().split())
    if value is None or abbreviated:
        return verbatim(text)
    return percent(value) if unit == '%' or unit in PERCENT else {('num', value * SCALE.get(unit, 1))}


def found(text):
    ratios = [m for m in RATIO.finditer(text) if HAS_DIGIT.search(m[1]) and HAS_DIGIT.search(m[2])]
    inside = {i for m in ratios for i in range(*m.span())}
    return ratios, [m for m in NUMBER.finditer(text) if HAS_DIGIT.search(m[1]) and m.start() not in inside]


def readings(text):
    ratios, numbers = found(text)
    return [ratio(m[0], m[1], m[2]) for m in ratios] + [figure(m[0], m[1], m[2] or '', m[3]) for m in numbers]


def shown(options):
    kind, value = max(options)
    return value if kind == 'text' else f'{value.normalize():f}' + (' %' if kind == 'pct' else '')


def load(path):
    try:
        return json.loads(Path(path).read_bytes().decode('utf-8-sig')), None
    except FileNotFoundError:
        return None, f'file not found: {path}'
    except IsADirectoryError:
        return None, f'{path} is a folder, not a file'
    except OSError as e:
        return None, f'cannot read {path}: {e.strerror}'
    except UnicodeDecodeError:
        return None, f'{path} is not UTF-8'
    except RecursionError:
        return None, f'{path} is nested too deep to read'
    except ValueError as e:
        return None, f'{path} is not valid JSON: {e}'


def text_fields(item, keys):
    return isinstance(item, dict) and all(isinstance(item.get(k), str) for k in keys)


def contract_error(name, doc):
    if not isinstance(doc, dict):
        return f'{name} must be a contract object with {", ".join(CONTRACT)}'
    missing = [k for k in CONTRACT if k not in doc]
    if missing:
        return f'{name} lacks {", ".join(missing)}'
    if doc['estado'] not in ('ok', 'error'):
        return f'{name} has estado «{doc["estado"]}»; it must be ok or error'
    if doc['estado'] == 'error':
        return f'{name} has estado: error, so the step before did not finish; faltantes: {doc["faltantes"]}'
    if not isinstance(doc['faltantes'], list) or not isinstance(doc['supuestos'], list):
        return f'{name} needs faltantes and supuestos as lists'
    return None


def risk_error(i, r):
    if not text_fields(r, ('id', 'riesgo', 'impacto', 'cita', 'fuente')):
        return f'riesgo #{i + 1} needs id, riesgo, impacto, cita and fuente as text'
    if not r['cita'].strip():
        return f'riesgo #{i + 1} has an empty cita'
    if isinstance(r.get('pagina'), bool) or not isinstance(r.get('pagina'), int) or r['pagina'] < 1:
        return f'riesgo #{i + 1} needs pagina as a whole number from 1'
    return None


def schema_error(riesgos, fuentes):
    error = contract_error('riesgos.json', riesgos) or contract_error('fuentes.json', fuentes)
    if error:
        return error
    risks, sources = riesgos['datos'], fuentes['datos']
    if not isinstance(risks, list):
        return 'datos of riesgos.json must be a list of riesgos'
    if not risks:
        return 'datos of riesgos.json is empty: nothing to check'
    error = next((e for e in (risk_error(i, r) for i, r in enumerate(risks)) if e), None)
    if error:
        return error
    if not isinstance(sources, dict) or not isinstance(sources.get('archivos'), list):
        return 'datos of fuentes.json needs a list «archivos»'
    bad = next((i for i, a in enumerate(sources['archivos']) if not text_fields(a, ('nombre', 'texto'))), None)
    if bad is not None:
        return f'archivo #{bad + 1} of fuentes.json needs nombre and texto as text'
    return None


def flat(text):
    return ' '.join(text.split())


def figures(text):
    return [m.span() for matches in found(text) for m in matches]


def quoted(cita, source):
    cita, text = flat(cita), flat(source)
    starts = [m.start() for m in re.finditer(rf'(?<!\w)(?={re.escape(cita)}(?!\w))', text)]
    return any(all(b <= start or a >= start + len(cita) or start <= a < b <= start + len(cita) for a, b in figures(text)) for start in starts)


def check(risks, sources):
    texts = {a['nombre']: a['texto'] for a in sources['archivos']}
    problems = []
    for r in risks:
        if r['impacto'] not in IMPACTS:
            problems.append(f"{r['id']}: impacto «{r['impacto']}» is not alto, medio or bajo")
        source = texts.get(r['fuente'])
        if source is None:
            problems.append(f"{r['id']}: source «{r['fuente']}» is not in fuentes.json")
            continue
        if not quoted(r['cita'], source):
            problems.append(f"{r['id']}: its cita is not word for word in {r['fuente']}")
        present = set().union(*readings(source))
        absent = [shown(o) for o in readings(r['riesgo']) + readings(r['cita']) if not o & present]
        problems.extend(f"{r['id']}: {amount} is not in {r['fuente']}" for amount in dict.fromkeys(absent))
    return problems


def main(argv):
    if len(argv) != 3 or argv[1] in ('-h', '--help'):
        print(USAGE)
        return 64
    riesgos, e1 = load(argv[1])
    fuentes, e2 = load(argv[2])
    error = e1 or e2 or schema_error(riesgos, fuentes)
    if error:
        print('verdict: NOT_RUN\n- ' + error)
        return 2
    problems = check(riesgos['datos'], fuentes['datos'])
    print('verdict:', 'FAIL' if problems else 'PASS')
    for p in problems:
        print('-', p)
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
