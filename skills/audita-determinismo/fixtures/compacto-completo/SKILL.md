---
name: compacto-completo
description: Caso de práctica con pasos compactos completos en tres idiomas. No sirve para trabajo real.
when_to_use: 'Usar cuando el selftest del auditor busca pasos que deben pasar.'
---

# Caso de práctica

## 1 · Extract risks

Who: model. Expected inputs: {{week}} from the person (missing: ask «Which week?» and stop); {{threshold}} from the person (if empty: default: high).
S: `sources.json` has the reports of {{week}}. P: list the risks at {{threshold}}; ranking belongs to step 3.
E: `risks.json` has one row per risk, with its quote. C: step 3 reads only that file.

## 2 · Extraer riesgos

Who: modelo. Expected inputs: {{semana}} del paso 1 (si falta: vuelve al paso 1); {{umbral}} de la persona (vacío: por defecto: alto).
S: `fuentes.json` tiene los informes de {{semana}}. P: listar los riesgos de nivel {{umbral}}; ordenarlos es del paso 3.
E: `riesgos.json` tiene una fila por riesgo, con su cita. C: el paso 3 lee solo ese archivo.

## 3 · Extrair riscos

Who: modelo. Expected inputs: {{semana}} do passo 1 (se faltar: volte ao passo 1); {{limite}} da pessoa (vazio: por padrão: alto).
S: `fontes.json` tem os relatórios de {{semana}}. P: listar os riscos de nível {{limite}}; ordenar é do passo 3.
E: `riscos.json` tem uma linha por risco, com sua citação. C: o passo 3 lê só esse arquivo.

## 4 · Enviar

Who: persona. Expected inputs: `resumen.md` (si falta: vuelve al paso 3).
S: el resumen está aprobado. P: enviar el resumen al comité.
E: `envio.json` tiene 2 campos: la hora y quién dijo que sí. C: nadie más lo manda.
