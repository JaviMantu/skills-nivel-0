import re
import sys
import unicodedata
from pathlib import Path


PARTS = {
    'quien': ('quién', 'quien', 'who', 'quem'),
    'entradas': ('entradas esperadas', 'expected inputs'),
    'situacion': ('situación', 'situacion', 'situation', 'situação', 'situacao'),
    'proposito': ('propósito', 'proposito', 'purpose'),
    'expectativas': ('expectativas', 'expectations'),
    'salida': ('salida', 'output', 'saída', 'saida'),
    'terminado': ('terminado', 'done', 'concluído', 'concluido'),
    'falta': ('si falta un dato', 'if data is missing', 'se faltar um dado'),
    'contexto': ('contexto', 'context'),
}
HEADER_ONLY = {'expectativas'}
WHO = re.compile(r'^(persona|modelo|código|codigo|person|model|code|pessoa)\b', re.I)
CODE_WHO = re.compile(r'^(código|codigo|code)\b', re.I)
SCRIPT = re.compile(r'(?<![\w/.>}])(?:\./)?(scripts/[\w./-]*\w)')
SOURCE = re.compile(r'\b(paso|step|persona|person|usuari[oa]|user|sesión|sesion|session|conversación|conversacion|'
                    r'conversation|carpeta|folder|argumento|argument|campo|field|archivos?|files?|passo|pessoa|usuári[oa]|sessão|conversa|pasta|arquivos?)\b', re.I)
RITUALS = (r'\bIMPORTANTE\b', r'\bMUST\b', r'(?<!dice )(?<!diz )\bNUNCA\b', r'(?<!says )\bNEVER\b', r'(?i)piensa paso a paso', r'(?i)revisa dos veces',
           r'(?i)think step by step', r'(?i)double[- ]check(?!\s+(?:signatures?|columns?|fields?|box(?:es)?)\b)', r'(?i)pense passo a passo', r'(?i)revise duas vezes')
QUOTED = re.compile(r'«[^»\n]*»|"[^"\n]*"|`[^`\n]*`|“[^”\n]*”')
FENCE = re.compile(r'(?<!`)(`{3,}|~{3,})[^\n`]*\n(.*?)^[ \t]*\1[`~]*', re.M | re.S)
BLANK = re.compile(r'\{\{\s*([^{}\n]+?)\s*\}\}')
BULLET = r'(?:(?:[-*+]|\d+[.)])[ \t]+)?'
BOLD = re.compile(r'(?<![\w`/{])__(?=[^\s_])(.+?)(?<=[^\s_])__(?![\w`/.}])')
LABEL = re.compile(rf'^\s*{BULLET}\**(?:[SPEC]\**\s*[·—–-]\s*)?([^:*\n{{}}]+?)\**\s*:\s*(.*)$')
INPUT_NAME = rf'^\s*{BULLET}[*`]*' r'\{\{\s*([^{}\n]+?)\s*\}\}[*`]*'
DECL = re.compile(INPUT_NAME + r'\s*:\s*(.*)$')
NO_COLON = re.compile(INPUT_NAME + r'\s+[^\s:]', re.M)
STEP = re.compile(r'^(#{2,3})\s+(?:Paso\s+|Step\s+|Passo\s+|Etapa\s+)?(\d+)\b.*$', re.M)
HEADING = re.compile(r'^(#{1,6})\s', re.M)
COLON, LINE_START = r'(?::\**|\**:)', rf'^[ \t]*{BULLET}\**'
AFTER_SENTENCE, ANYWHERE = r'(?<=[.;,:!?…)\]}>»”"`*])[ \t]+\**', r'(?<=\s)\**'
COMPACT_PARTS = {
    'quien': ('who', rf'(?i:who){COLON}'),
    'entradas': ('expected inputs', rf'(?i:expected inputs){COLON}'),
    'situacion': ('situation (S)', rf'S{COLON}(?=\s)'),
    'proposito': ('purpose (P)', rf'P{COLON}(?=\s)'),
    'expectativas': ('expectations (E)', rf'E{COLON}(?=\s)'),
    'contexto': ('context (C)', rf'C{COLON}(?=\s)'),
}
COMPACT = re.compile(LINE_START + COMPACT_PARTS['situacion'][1], re.M)
ARTICLE = re.compile(r'^(?:an?|the|una?|el|la|uma?|o|a)\s+', re.I)
NOTHING = re.compile(r'^\W*(none|nothing|ningun[ao]|nada|no hay|nenhuma?|não há|n/a)\b[^{]*$', re.I)
ACTS = re.compile(r'\b(n/a|nothing|none|nada|para|espera|sigue|seguir|usa|usar|continue|finish|go|keep|use)\b', re.I)
ALSO_SAYS = {'situacion': NOTHING, 'contexto': NOTHING, 'falta': ACTS}
LOOSE_ROW = re.compile(r'^(?:[-*+]|\d+[.)])\s')
MARKER = re.compile(r'^\s*(?:(?:[-*+]|[^\W\d_]\)|(\d+)[.)])(?:\s+|$))?(?:\[[ xX]\]\s)?')
ONLY_MARKS = '`fenced marks`'
SPAN = re.compile(r'`([^`\n]+)`')
DATA_FILE = re.compile(r'\S*(?:/|\.(?:json|md|csv|tsv|pdf|ya?ml|toml|xml|txt|log|srt|xlsx?|docx?|pptx?|html?|css|svg|png|jpe?g|gif|mp[34]|wav|zip|eml|ics|tex))')
NAMED = re.compile(r'\{\{|`[^`\n]+`|\d|\w\.[a-z]\w{1,4}\b')
EXIT = {'FAIL': 1, 'NOT_RUN': 2}
TO_READ = 'no part is missing or empty; a person reads whether each input says where it comes from and what to do without it, and whether its end can be seen false'
WORD = re.compile(r'[^\W\d_]{2,}')
LETTER = re.compile(r"(?<![\w'’])(?<![nN]/)(?![nN]/[aA]\b)(?:[^\W\d_aeiouyàéóAEIOUYÀÉÓ]|[AEIOUYÀÉÓ](?!\s+[^\W\d_]))(?![\w'’]|\**:)")
EMPTY_WORDS = frozenset('''
el la lo los las un una unos unas al de del en con sin por para que qué como cómo cual cuál cuando donde se su sus le les me te tu tus nos si no ni ya muy más todo toda todos todas cada este esta esto ese esa eso
algo alguien alguno alguna algún nada otro otra otros otras mismo misma demás cosa cosas asunto asuntos tema temas tarea tareas trabajo trabajos dato datos información contenido contenidos material resultado resultados elemento elementos detalle detalles parte partes archivo archivos carpeta persona usuario usuaria sesión conversación
es son era ser sea sean está están esté estar estaba hay haya haber tiene tienen tenga tener tenía trae traen lleva llevan contiene contienen contener incluye incluyen queda quedan quede quedar guarda existe existen aparece aparecen viene vienen sale salen debe deben puede pueden haga hagan falta faltan faltar
buen bueno buena hacer hacerlo hacerla haz hace resolver resolverlo resuelve procesar procesarlo procesa manejar maneja trabajar trabajarlo trabaja tratar tratarlo trata gestionar gestiona encargarse ocuparse atender realizar ejecutar completar completarlo terminar terminarlo lograr cumplir seguir sigue usar usa
necesario necesaria necesarios necesarias preciso requerido requerida requeridos solicitado solicitada solicitados esperado esperada esperados espera debido debida problema problemas inconveniente inconvenientes importante importantes relevante relevantes pertinente pertinentes adecuado adecuada adecuados adecuadas adecuadamente apropiado apropiada apropiados correspondiente correspondientes corresponde corresponda correspondan toca toque conviene convenga suyo suya normal habitual usual costumbre siempre completo completa completos completas completamente listo lista listos listas terminado terminada terminados hecho hecha acabado final finalizado correcto correcta correctamente bien bueno buena buenos buenas mejor útil útiles claro clara
an the of in on at to from with without by for as it its that this these those they them their there here and or not no nor if when where what whatever which who whoever how so very more most all any every each both some something someone somebody anything everything nothing other others same own
thing things stuff matter matters topic task tasks work job info information content contents material materials result results item items detail details part parts file files folder person user session conversation one
is are was were be been being has have had having do does did done doing must should can could may might will would gets get got goes go going comes come holds hold contains contain includes include exists exist appears appear stays remains keep need needs needed needing require requires required want wanted wants fit fits meet meets meeting
handle handles process processes manage manages deal take care treat treats complete completes completed completely finish finished finishes resolve resolved address accomplish perform execute use used using continue
necessary problem problems issue issues missing left important relevant appropriate appropriately proper properly suitable adequate adequately expected expectation expectations requested asked usual usually normal always ready final finalized correct correctly good well fine nice best better great useful right clear perfect quality everyone next correspond corresponds corresponding
os as um uma uns umas do da dos das ao no na nos nas com sem não mais muito tudo todo toda todos todas isso isto esse essa este esta algum alguma alguém ninguém nenhum outro outra outros outras mesmo mesma coisa coisas assunto tarefa tarefas trabalho dado dados informação informações conteúdo conteúdos resultado resultados arquivo arquivos pasta pessoa usuário usuária sessão conversa
são foi seja sejam há tem têm tenha ter traz trazem contém contêm conter inclui incluem fica ficam fique ficar existe existem deve devem pode podem for ficou
fazer fazê faça faz processar processa lidar cuidar resolva concluir conclui executar
necessário necessária necessários necessárias precisa solicitado solicitada esperado esperada importante importantes adequado adequada adequados adequadas adequadamente apropriado apropriada relevantes pertinente correspondente couber cabe devido sempre completo completa pronto pronta prontos prontas terminado concluído concluída feito feita certo certa bem bom boa bons boas melhor útil úteis
'''.split())


def part_of(label):
    low = label.strip().lower()
    return next((k for k, names in PARTS.items() if low in names), None)


def sections(text):
    found, current = {}, None
    for line in text.splitlines():
        m = LABEL.match(line)
        key = m and part_of(m.group(1))
        if key and key not in found:
            current = key
            found[key] = [m.group(2).lstrip('* ')]
        elif current and not HEADING.match(line):
            found[current].append(m.group(2) if key else line)
    return {k: '\n'.join(v).strip() for k, v in found.items()}


def declarations(inputs):
    rows, open_row = [], False
    for line in inputs.splitlines():
        m = DECL.match(line)
        if m:
            rows.append((m.group(1).strip(), m.group(2)))
        elif open_row and not NO_COLON.match(line):
            rows[-1] = (rows[-1][0], f'{rows[-1][1]}\n{line}')
        open_row = bool(m) or (open_row and not NO_COLON.match(line))
    return rows


def names_in(text):
    return {n.strip() for n in BLANK.findall(text)}


def unlisted(text):
    lines, last = [], 0
    for line in text.splitlines():
        m = MARKER.match(line)
        number = int(m.group(1) or 0)
        listed = number in (0, 1, last + 1)
        last = number if listed and number else last
        lines.append(line[m.end():] if listed else line)
    return '\n'.join(lines)


def says_something(text):
    text = unlisted(text)
    return bool(NAMED.search(text) or SOURCE.search(text) or LETTER.search(text)) or any(w.lower() not in EMPTY_WORDS for w in WORD.findall(text))


def quoted(text):
    return f'«{text[:60].strip()}»'


def check_written(key, name, text, findings):
    known = key in ALSO_SAYS and ALSO_SAYS[key].search(text)
    if re.search(r'\w', text) and not known and not says_something(text):
        findings.append(f'{name} says nothing: {quoted(text)}; name the thing and what happens to it')


def check_input(shown, row, findings):
    if not says_something(row.replace(ONLY_MARKS, ' ')):
        findings.append(f'input says nothing: {shown}; say where it comes from and what to do if it is missing')


def check_loose(entries, findings):
    for entry in entries:
        if re.search(r'\w', entry) and not entry.rstrip().endswith(':') and not ACTS.search(entry):
            check_input(quoted(entry), LOOSE_ROW.sub('', entry), findings)


def loose_rows(inputs):
    lines = inputs.splitlines()
    first = next((i for i, line in enumerate(lines) if BLANK.search(line)), len(lines))
    return lines[:first] + [line for line in lines[first:] if LOOSE_ROW.match(line) and not BLANK.search(line)]


def check_blanks(parts, text, fenced, findings):
    entries = parts.get('entradas', '')
    rows = declarations(entries)
    declared = {name for name, _ in rows}
    used = fenced | names_in('\n'.join([*(line for line in text.splitlines() if HEADING.match(line)), *(v for k, v in parts.items() if k != 'entradas')]))
    no_colon = set(NO_COLON.findall(entries))
    for name in sorted(names_in(text)):
        if re.search(r'\s', name):
            slug = re.sub(r'[^\w]+', '_', name)
            findings.append(f'input name has spaces: {{{{{name}}}}}; write {{{{{slug}}}}}')
        elif name in no_colon and name not in declared:
            findings.append(f'input declaration lacks the colon: write - {{{{{name}}}}}: sale de …')
        elif name not in declared:
            findings.append(f'input without declaration in expected inputs: {{{{{name}}}}}')
    for name, row in rows:
        check_input(f'{{{{{name}}}}}', row, findings)
    for name in sorted(declared - used):
        if not any(name in names_in(row) for other, row in rows if other != name):
            findings.append(f'input declared but never used: {{{{{name}}}}}')
    if BLANK.search(entries):
        check_loose(loose_rows(entries), findings)
    elif re.search(r'\w', entries) and not NOTHING.match(entries):
        check_input(quoted(entries), entries, findings)


def names_a_command(text):
    return bool(SCRIPT.search(text)) or any(not DATA_FILE.fullmatch(s.strip()) and not BLANK.fullmatch(s.strip()) for s in SPAN.findall(text.replace(ONLY_MARKS, ' ')))


def check_who(parts, findings, skill):
    who = ARTICLE.sub('', re.sub(r'^\W+', '', parts.get('quien', '')))
    if re.search(r'\w', who) and not WHO.match(who):
        findings.append('who must be person, model or code (persona, modelo, código)')
    if CODE_WHO.match(who):
        named = '\n'.join(v for k, v in parts.items() if k not in ('entradas', 'situacion', 'falta'))
        if not names_a_command(named):
            findings.append('a code step must name the script or command it runs, between backticks')
        elif skill:
            findings += [f'script not found in the skill: {s}' for s in sorted(set(SCRIPT.findall('\n'.join(parts.values())))) if not (skill / s).exists()]


def starred(text):
    return BOLD.sub(r'**\1**', text)


def mask(text):
    return starred(FENCE.sub(lambda m: re.sub(r'[^\n]', ' ', m.group(0)), text))


def spans(text):
    plain = mask(text)
    return [(int(m.group(2)), m.start(), next((h.start() for h in HEADING.finditer(plain, m.end()) if len(h.group(1)) <= len(m.group(1))), len(plain)))
            for m in STEP.finditer(plain)]


def find_label(text, key, body, start):
    label = COMPACT_PARTS[key][1]
    head = key in ('quien', 'entradas')
    zones = [(body, len(text))] if head else [(start, len(text)), (body, start)]
    tries = [(place, zone) for place in (LINE_START, AFTER_SENTENCE) for zone in zones] + [(ANYWHERE, zones[0])] * (key != 'quien')
    return next((m for place, zone in tries for m in [re.compile(place + label, re.M).search(text, *zone)] if m), None)


def compact_sections(text):
    situation = COMPACT.search(text)
    body = text.find('\n') if text.startswith('#') else 0
    found = {key: situation if key == 'situacion' else find_label(text, key, body, situation.end()) for key in COMPACT_PARTS}
    marks = sorted((m.start(), m.end(), key) for key, m in found.items() if m)
    ends = [m[0] for m in marks[1:]] + [len(text)]
    return {key: '\n'.join(line for line in text[after:end].splitlines() if not HEADING.match(line)).strip() for (_, after, key), end in zip(marks, ends)}


def parts_of(step):
    step = starred(step)
    return compact_sections(step) if COMPACT.search(step) else sections(step)


def input_names(step):
    entries = parts_of(step).get('entradas', '')
    return sorted(names_in(entries) if COMPACT.search(step) else {name for name, _ in declarations(entries)})


def check_compact_inputs(parts, text, findings):
    entries = parts.get('entradas', '')
    findings += [f'input without declaration in expected inputs: {{{{{n}}}}}' for n in sorted(names_in(text) - names_in(entries))]
    if re.search(r'\w', entries) and not NOTHING.match(entries):
        check_input(quoted(entries), BLANK.sub(' ', entries), findings)


def check_compact(text, fenced, findings, skill):
    parts = compact_sections(text)
    findings += [f'missing part: {label}' for key, (label, _) in COMPACT_PARTS.items() if not re.search(r'\w', parts.get(key, ''))]
    check_who(parts, findings, skill)
    check_compact_inputs(parts, text, findings)
    for key in ('situacion', 'proposito', 'expectativas', 'contexto'):
        check_written(key, COMPACT_PARTS[key][0], parts.get(key, ''), findings)


def check_long(text, fenced, findings, skill):
    parts = sections(text)
    findings += [f'missing part: {names[0]}' for key, names in PARTS.items()
                 if key not in parts or (key not in HEADER_ONLY and not re.search(r'\w', parts[key]))]
    check_who(parts, findings, skill)
    for key in ('situacion', 'proposito', 'salida', 'terminado', 'falta', 'contexto'):
        check_written(key, PARTS[key][0], parts.get(key, ''), findings)
    check_blanks(parts, text, fenced, findings)


def fold(block):
    body = block.group(2)
    if says_something(BLANK.sub(' ', body)):
        return f"`{' '.join(['fenced block', *SCRIPT.findall(body)])}`"
    return ONLY_MARKS if BLANK.search(body) else re.sub(r'\W+', ' ', unlisted(body))


def check(text, skill=None):
    text = starred(unicodedata.normalize('NFC', text.replace('\r\n', '\n')))
    fenced = names_in('\n'.join(m.group(2) for m in FENCE.finditer(text)))
    unfenced, text = FENCE.sub('', text), FENCE.sub(fold, text)
    findings = []
    (check_compact if COMPACT.search(text) else check_long)(text, fenced, findings, skill)
    plain = '\n'.join(QUOTED.sub('', line) for line in unfenced.splitlines())
    hits = [re.search(pattern, plain) for pattern in RITUALS]
    return findings + [f'ritual: {hit.group(0)}' for hit in hits if hit]


def verdict(findings):
    return 'FAIL' if findings else 'NOT_RUN'


def read(path):
    try:
        return path.read_bytes().decode('utf-8-sig'), None
    except FileNotFoundError:
        return None, f'file not found: {path}'
    except UnicodeDecodeError:
        return None, f'not UTF-8: {path}; save it as UTF-8'
    except OSError as e:
        return None, f'cannot read {path}: {e.strerror}'


def main(argv):
    args = argv[1:]
    skill = None
    if len(args) == 3 and args[1] == '--skill':
        skill = Path(args[2])
        args = args[:1]
    if len(args) != 1 or args[0] in ('-h', '--help'):
        print('usage: check_paso.py <paso.md> [--skill <carpeta-de-la-skill>]\n'
              '--skill also checks that every scripts/ path a code step names exists in that folder\n'
              'exits 1 FAIL (a part is missing or empty), 2 NOT_RUN (no part is missing or empty: a person reads it; or the file cannot be read), 64 usage; it never approves a step')
        return 64
    text, error = read(Path(args[0]))
    findings = [error] if error else check(text, skill)
    said = 'NOT_RUN' if error else verdict(findings)
    print('verdict:', said)
    print('\n'.join(f'- {f}' for f in findings or [TO_READ]))
    return EXIT[said]


if __name__ == '__main__':
    sys.exit(main(sys.argv))
