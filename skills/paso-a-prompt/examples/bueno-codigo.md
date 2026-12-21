## Paso 3 · Comprobar cifras
Quién: código
Entradas esperadas:
- {{riesgos}}: sale del paso 2, el archivo riesgos.json. Si no existe, pregunta «¿Corrió el paso 2?» y para.
- {{fuentes}}: sale del paso 1, el archivo fuentes.json; por defecto: fuentes.json en la carpeta de trabajo.
S · Situación: el paso 2 dejó {{riesgos}} con citas que llevan cifras, y {{fuentes}} trae el texto de cada informe.
P · Propósito: comprobar que cada cifra citada aparece en su fuente. No corriges citas: eso vuelve al paso 2.
E · Expectativas:
- Salida: en la respuesta, la línea verdict y una línea por cifra que no aparece, con el id del riesgo.
- Terminado: `python3 scripts/cifras.py riesgos.json fuentes.json` sale con 0 y ninguna cifra queda sin fuente.
- Si falta un dato: si el script sale con 2, para y muestra su mensaje; un 2 nunca se lee como verde.
C · Contexto: el script normaliza 1.200, 1200 y 1,2 mil antes de comparar. Si sale con 1, el paso 2 corrige las citas.
