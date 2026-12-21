import json
import re
import sys
from pathlib import Path


def es_de_la_semana(texto, anio, numero):
    titulo = next((linea for linea in texto.splitlines() if linea.strip()), '')
    otros = {int(n) for n in re.findall(r'\d+', titulo)} - {numero, int(anio)}
    return bool(re.search(rf'\b(?:semana|week)\s+0?{numero}\b', titulo, re.I)) and not otros


def leer(archivo, anio, numero):
    try:
        texto = archivo.read_text(encoding='utf-8')
    except FileNotFoundError:
        return None, 'falta su informe'
    except (OSError, UnicodeDecodeError):
        return None, 'su informe no se pudo leer'
    if not es_de_la_semana(texto, anio, numero):
        return None, f'la primera línea de su informe debe decir «semana {numero}» y ningún otro número, salvo {anio}'
    return texto, None


def reunir(carpeta, semana, equipos):
    archivos, faltantes = [], []
    for equipo in equipos:
        texto, falta = leer(carpeta / f'{equipo}.md', semana[:4], int(semana[-2:]))
        if falta:
            faltantes.append(f'{equipo}: {falta}')
        else:
            archivos.append({'nombre': f'{equipo}.md', 'texto': texto})
    return {'estado': 'error' if faltantes else 'ok', 'version': '1', 'datos': {'semana': semana, 'archivos': archivos},
            'faltantes': faltantes, 'supuestos': [], 'fuente': str(carpeta)}


def main(argv):
    equipos = [e.strip() for e in argv[3].split(',') if e.strip()] if len(argv) == 5 else []
    if not equipos or not re.fullmatch(r'\d{4}-W\d{2}', argv[2]):
        print('usage: reunir.py <carpeta> <semana, 2026-W50> <equipos, equipo-a,equipo-b> <fuentes.json>\n'
              'reads <equipo>.md for each team, and no other file; the first line of each report must say\n'
              '«semana 50» or «week 50», and no other number except the year\n'
              'exits 0 PASS, 2 NOT_RUN (a report is missing, unreadable or from another week), 64 usage')
        return 64
    fuentes = reunir(Path(argv[1]), argv[2], equipos)
    Path(argv[4]).write_text(json.dumps(fuentes, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print('verdict:', 'NOT_RUN' if fuentes['faltantes'] else f'PASS - {len(equipos)} files')
    for falta in fuentes['faltantes']:
        print('-', falta)
    return 2 if fuentes['faltantes'] else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
