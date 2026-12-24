## 2 · Extraer riesgos

Who: modelo. Expected inputs: {{semana}} del paso 1 (si falta: vuelve al paso 1); {{umbral}} de la persona (vacío: por defecto: alto).
S: `fuentes.json` tiene los informes de {{semana}}. P: listar los riesgos de nivel {{umbral}}; ordenarlos es del paso 3.
E: `riesgos.json` tiene una fila por riesgo, con su cita. C: el paso 3 lee solo ese archivo.
