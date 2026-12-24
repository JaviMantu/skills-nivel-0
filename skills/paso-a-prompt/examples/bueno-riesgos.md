## Paso 2 · Extraer riesgos
Quién: modelo
Entradas esperadas:
- {{semana}}: sale de fuentes.json, campo semana. Si falta, pregunta «¿De qué semana es el informe?» y para.
- {{umbral}}: sale de la persona; por defecto: alto y medio.
S · Situación: el paso 1 dejó fuentes.json con los informes de la semana {{semana}}, uno por equipo.
P · Propósito: listar los riesgos con impacto {{umbral}}. No redactas ni priorizas: eso es el paso 3.
E · Expectativas:
- Salida: riesgos.json, una lista; cada riesgo con id, título, impacto, fuente (archivo y página) y la cita textual que lo sostiene.
- Terminado: riesgos.json tiene una fila por riesgo, con su fuente y su cita, y ninguno viene de fuera de fuentes.json.
- Si falta un dato: no lo inventes; anótalo en faltantes con la pregunta que lo resolvería.
C · Contexto: lees solo fuentes.json. El paso 3 usa riesgos.json para redactar el informe del comité.
