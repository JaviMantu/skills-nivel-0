import re
import sys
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
SCRIPT = re.compile(r'\bscripts/[\w./-]*\w')
FILE = re.compile(r'\w\.(json|md|csv|pdf|ya?ml|txt|xlsx|docx|html|py)\b', re.I)
ORIGIN = re.compile(r'\b(sale de|sale del|viene de|viene del|se infiere de|se infiere del|infiérelo de|lo da|la da|los da|las da|'
                    r'from|comes from|inferred from|given by|vem d[eoa]|vem d[oa]s|é inferid[oa] d(?:[eoa]|[oa]s))\b', re.I)
SOURCE = re.compile(r'\b(paso|step|persona|person|usuari[oa]|user|sesión|sesion|session|conversación|conversacion|'
                    r'conversation|carpeta|folder|argumento|argument|campo|field|archivos?|files?|passo|pessoa|usuári[oa]|sessão|conversa|pasta|arquivos?)\b', re.I)
CLASS = re.compile(r'\b(por defecto|pregunta|se infiere de|infiérelo de|usa el de|usa la de|indaga en|indágalo en|supuesto|'
                   r'default|ask|asks|inferred from|infer it from|use the one from|look it up in|assumption|por padrão|pergunte|procure em|suposição)\b|\b(y para|and stop|e pare)(?=\s*[.;:]|\s*$)', re.I)
MEMORY = {'memoria', 'modelo', 'conocimiento', 'general', 'habitual', 'sepas', 'sabes', 'memory', 'model', 'knowledge',
          'usual', 'you_know', 'memória', 'conhecimento', 'geral'}
MEMORY_IN_DEFAULT = {'memoria', 'habitual', 'sepas', 'sabes', 'memory', 'usual', 'you_know', 'memória'}
DEFAULT_VALUE = re.compile(r'\b(?:por defecto|default|por padrão)\s*:([^.;]*)', re.I)
NEGATION = {'nunca', 'no', 'ni', 'jamás', 'never', 'not', 'nor', 'não', 'nem'}
NEGATION_REACH = 3
CLAUSE = re.compile(r'[,;:]|\.(?!\w)')
UNITS = (r'elementos?|líneas?|lineas?|filas?|archivos?|registros?|campos?|entradas?|items?|elements?|lines?|rows?|'
         r'files?|records?|fields?|entries|entry|linhas?|arquivos?|itens')
CHECKABLE = re.compile(r'\w\.(json|md|csv|pdf|ya?ml|txt|xlsx|docx|html|py)\b|`[^`\n]+`|'
                       r'\b(campo|field)\s+\w+|\b\d+\s+(' + UNITS + r')\b|\b(una?|one|an?)\s+(' + UNITS + r')\s+(por|per|for)\b|'
                       r'\b(sale|salió|salio|termina|exits?|exited|returns?|sai|saiu)\s+(con|with|com)?\s*\d|\bexit code\s*\d|'
                       r'\ben la tabla\b|\bin the table\b|\bna tabela\b', re.I)
CHECK_VERB = re.compile(r'\b(tiene|tienen|trae|traen|lleva|llevan|hay|existe|existen|aparece|aparecen|está|están|es|son|'
                        r'contiene|contienen|cuadra|pasa|pasan|sale|salió|salio|termina|responde|respondió|'
                        r'has|have|there is|there are|exists?|appears?|is|are|contains?|passes|exits?|returns?|lists?|tem|têm|traz|trazem|contém|contêm|são|aparecem?|sai|responde)\b', re.I)
WHERE = re.compile(r'\b(en la respuesta|na resposta|in the reply|in the answer|en el chat|in the chat)\b', re.I)
ACTION = re.compile(r'\bpregunta\b[^.]*\by para\b|\bask\b[^.]*\band stop\b|\bpergunte\b[^.]*\be pare\b|\bpara(?=\s+y\b|\s*[.;:]|\s*$)|'
                    r'\b(detente|anota|anótalo|anótala|anotalo|márcalo|márcala|ponlo|ponla|faltantes|por defecto|stop|record|note|'
                    r'default|pare|anote|anote-[oa]|marque|marque-[oa]|por padrão)\b|\b(sale|salió|exits?|sai)\s+(con|with|com)\s+2\b', re.I)
RITUALS = (r'\bIMPORTANTE\b', r'\bMUST\b', r'\bNUNCA\b', r'\bNEVER\b', r'(?i)piensa paso a paso', r'(?i)revisa dos veces',
           r'(?i)think step by step', r'(?i)double[- ]check', r'(?i)pense passo a passo', r'(?i)revise duas vezes')
QUOTED = re.compile(r'«[^»\n]*»|"[^"\n]*"|`[^`\n]*`|“[^”\n]*”')
FENCE = re.compile(r'^```.*?^```', re.M | re.S)
BLANK = re.compile(r'\{\{\s*([^{}\n]+?)\s*\}\}')
LABEL = re.compile(r'^\s*(?:[-*]\s+)?\**(?:[SPEC]\s*[·—–-]\s*)?([^:*\n{}]+?)\**\s*:\s*(.*)$')
DECL = re.compile(r'^\s*(?:[-*]\s+)?\**\{\{\s*([^{}\n]+?)\s*\}\}\**\s*:\s*(.*)$')
NO_COLON = re.compile(r'^\s*(?:[-*]\s+)?\**\{\{\s*([^{}\n]+?)\s*\}\}\**\s+[^\s:]', re.M)


def part_of(label):
    low = label.strip().lower()
    return next((k for k, names in PARTS.items() if low in names), None)


def sections(text):
    found, current = {}, None
    for line in text.splitlines():
        m = LABEL.match(line)
        key = m and part_of(m.group(1))
        if key:
            current = key
            found[key] = [m.group(2).lstrip('* ')]
        elif current and not line.startswith('#'):
            found[current].append(line)
    return {k: '\n'.join(v).strip() for k, v in found.items()}


def declarations(inputs):
    rows = {}
    for line in inputs.splitlines():
        m = DECL.match(line)
        if m:
            rows[m.group(1).strip()] = m.group(2)
    return rows


def from_memory(row):
    row = row.lower().replace('you know', 'you_know')
    defaults = ' '.join(DEFAULT_VALUE.findall(row))
    if MEMORY_IN_DEFAULT & {w.strip('.()«»"\'¿?¡!') for w in defaults.split()}:
        return True
    for clause in CLAUSE.split(DEFAULT_VALUE.sub(' ', row)):
        reach = -1
        for i, word in enumerate(w.strip('.()«»"\'¿?¡!') for w in clause.split()):
            if word in NEGATION:
                reach = i + NEGATION_REACH
            elif word in MEMORY:
                if i > reach:
                    return True
                reach = i + 2
    return False


def check_blanks(parts, text, findings):
    rows = declarations(parts.get('entradas', ''))
    used = '\n'.join(v for k, v in parts.items() if k not in ('entradas', 'quien'))
    no_colon = set(NO_COLON.findall(parts.get('entradas', '')))
    for name in sorted({n.strip() for n in BLANK.findall(text)}):
        if re.search(r'\s', name):
            slug = re.sub(r'[^\w]+', '_', name)
            findings.append(f'input name has spaces: {{{{{name}}}}}; write {{{{{slug}}}}}')
        elif name in no_colon and name not in rows:
            findings.append(f'input declaration lacks the colon: write - {{{{{name}}}}}: sale de …')
        elif name not in rows:
            findings.append(f'input without declaration in expected inputs: {{{{{name}}}}}')
    for name, row in sorted(rows.items()):
        if from_memory(row):
            findings.append(f'input filled from model memory: {{{{{name}}}}}')
        elif not (ORIGIN.search(row) and (FILE.search(row) or SOURCE.search(row))):
            findings.append(f'input without origin: {{{{{name}}}}}; say «sale de <archivo, paso, persona o sesión>»')
        if not CLASS.search(row):
            findings.append(f'input without gap treatment: {{{{{name}}}}}; say what to do if it is missing: indaga en …, supuesto por defecto: … or pregunta «…» y para')
        if name not in {n.strip() for n in BLANK.findall(used)}:
            findings.append(f'input declared but never used: {{{{{name}}}}}')


def check_parts(parts, present, findings, skill):
    for key in PARTS:
        if key not in present or (key not in HEADER_ONLY and not parts.get(key)):
            findings.append(f'missing part: {PARTS[key][0]}')
    who = parts.get('quien', '')
    if who and not WHO.match(who):
        findings.append('who must be persona, modelo or código')
    if who and CODE_WHO.match(who):
        named = SCRIPT.findall('\n'.join(parts.values()))
        if not named:
            findings.append('a code step must name the script it runs: scripts/<file>')
        elif skill:
            findings.extend(f'script not found in the skill: {s}' for s in named if not (skill / s).exists())
    output = parts.get('salida', '')
    if output and not (FILE.search(output) or WHERE.search(output)):
        findings.append('output does not say where it goes: name the file or write «en la respuesta»')
    done = parts.get('terminado', '')
    if done and not (CHECKABLE.search(done) and CHECK_VERB.search(done)):
        findings.append('done is not checkable: name the file, field, count (one per …), exit code or `command` that proves it')
    missing = parts.get('falta', '')
    if missing and not ACTION.search(missing):
        findings.append('if data is missing says no action: ask and stop, use the default and record it, '
                        'list it in faltantes, or stop and exit with 2')


def check(text, skill=None):
    text = FENCE.sub('', text.replace('\r\n', '\n'))
    findings = []
    parts = sections(text)
    present = set(parts)
    check_parts(parts, present, findings, skill)
    check_blanks(parts, text, findings)
    plain = '\n'.join(QUOTED.sub('', line) for line in text.splitlines())
    for pattern in RITUALS:
        hit = re.search(pattern, plain)
        if hit:
            findings.append(f'ritual: {hit.group(0)}')
    return findings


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
              'exits 0 PASS, 1 FAIL, 2 NOT_RUN (file missing or unreadable), 64 usage')
        return 64
    text, error = read(Path(args[0]))
    if error:
        print(f'verdict: NOT_RUN\n- {error}')
        return 2
    findings = check(text, skill)
    print('verdict:', 'FAIL' if findings else 'PASS')
    for f in findings:
        print('-', f)
    return 1 if findings else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
