<!-- SPDX-License-Identifier: MIT -->

# Tres prompts para preparar una práctica

Usar el mismo contenido en `[MI_BRAIN_DUMP]`. Puede escribirse o dictarse con la función nativa del dispositivo. No asumir que existen adjuntos.

## 1. Capturar y limpiar

```text
Actúa como editor fiel de pensamiento. Trabaja solo con el texto y los adjuntos que realmente recibiste.

INPUT ÚNICO
[MI_BRAIN_DUMP]

1. Limpia repeticiones, muletillas y fragmentos incompletos sin cambiar mi intención ni mi vocabulario importante.
2. Organiza el resultado en: intención, contexto, ideas, decisiones, dudas y pendientes.
3. Enumera únicamente los adjuntos que puedas identificar; si no recibiste ninguno, dilo.
4. Señala qué parte no lograste interpretar. No la inventes.
5. Devuelve primero la versión limpia y luego un resumen de máximo cinco líneas.
```

## 2. Confirmar y abrir posibilidades

```text
Actúa como interlocutor estratégico, no como juez. Usa solo este input y cualquier adjunto efectivamente recibido.

INPUT ÚNICO
[MI_BRAIN_DUMP]

1. Resume qué entendiste y pide confirmación antes de desarrollar una solución.
2. Separa hechos declarados, interpretaciones tuyas, supuestos y vacíos.
3. Formula hasta tres preguntas estratégicas, una por vez. Cada pregunta debe desbloquear diferenciación, valor o una tensión relevante.
4. No impongas una respuesta ni uses elogios genéricos.
5. Tras mis respuestas, reorganiza las ideas y muestra qué cambió respecto del resumen inicial.
```

## 3. Convertir en preplan de NotebookLM

```text
Convierte el input en un preplan de aprendizaje basado en fuentes. No afirmes que NotebookLM u otra herramienta posee funciones que no hayas verificado.

INPUT ÚNICO
[MI_BRAIN_DUMP]

1. Clasifica el propósito principal: estudiar, aprender una capacidad, crear contenido, preparar una decisión, configurar un asesor basado en fuentes, configurar un coach basado en fuentes u otro.
2. Propón: pregunta guía, resultado observable, audiencia, límites y primera evidencia.
3. Recomienda tipos de fuentes y vacíos por investigar; no inventes fuentes concretas.
4. Sugiere un rol de trabajo sustentado en fuentes, sin suplantar a una persona real.
5. Organiza cinco pasos: propósito, fuentes, auditoría, suficiencia y transferencia.
6. Cierra con el siguiente paso más pequeño y marca cualquier falta de información como coverage_gap.
```
