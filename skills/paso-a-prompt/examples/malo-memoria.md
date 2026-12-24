## Paso 2 · Extraer riesgos
Quién: modelo
Entradas esperadas:
- {{semana}}: sale de fuentes.json, campo semana. Si falta, pregunta «¿De qué semana es?» y para.
- {{sector}}: sale del contexto general del modelo; por defecto: banca.
S · Situación: el paso 1 dejó fuentes.json con los informes de la semana {{semana}}.
P · Propósito: listar los riesgos típicos del sector {{sector}}.
E · Expectativas:
- Salida: riesgos.json, una lista con id, título y fuente de cada riesgo.
- Terminado: riesgos.json tiene una fila por riesgo, con fuente y cita de fuentes.json.
- Si falta un dato: anótalo en faltantes.
C · Contexto: lees solo fuentes.json.
