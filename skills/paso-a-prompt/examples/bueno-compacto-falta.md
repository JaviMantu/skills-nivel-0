## 1 · Verificar

Who: código corre los controles, modelo juzga cada regla.
Expected inputs: {{pieza}} = <carpeta de la pieza> (falta: pedir la ruta y parar). {{estado}}, de `obra estado` (none open: run `obra empieza` and stop).
S: {{pieza}} está hecha y falta juzgarla según {{estado}}.
P: reunir la evidencia de cada regla, sin tocar {{pieza}}.
E: `python3 controles.py <carpeta>` sale con 0 y `veredicto.json` tiene una clave por regla.
C: una regla sin evidencia no cumple.
