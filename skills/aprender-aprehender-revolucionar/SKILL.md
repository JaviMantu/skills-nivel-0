---
name: aprender-aprehender-revolucionar
description: This skill should be used when the user asks to "aprender un tema con fuentes", "crear un plan de aprendizaje", "preparar un NotebookLM", "comprobar una investigación", "practicar para explicar sin notas", or "decidir qué conocimiento actualizar o dejar atrás", in any language. Not for writing code or for work that is not learning, research or practice.
version: 2.0.0
license: MIT
---

<!-- SPDX-License-Identifier: MIT -->

# Aprender · Aprehender · (R)Evolucionar

Convertir una intención difusa en un ciclo verificable de investigación, práctica y transferencia. Mantener el criterio humano como autoridad y tratar las respuestas de IA como borradores hasta comprobar sus fuentes.

Responder en el idioma de quien pide. Los nombres de archivos, comandos y estados se dejan como están.

## Contrato operativo

1. **Encuadrar.** Identificar propósito, audiencia, resultado observable, restricciones y tiempo disponible. Si falta una decisión material, formular una pregunta breve.
2. **Aprender.** Construir un mapa inicial con fuentes primarias o autoridades pertinentes. Separar hechos, interpretaciones, hipótesis y vacíos.
3. **Aprehender.** La persona recupera y explica sin apoyo, contrasta con las fuentes y practica en un caso nuevo.
4. **(R)Evolucionar.** Revisar qué conservar, actualizar, reemplazar o dejar de usar, documentando la evidencia.
5. **Cerrar.** Entregar el artefacto, sus fuentes, límites, vacíos y la siguiente práctica. No declarar dominio sin evidencia observable.

## Límites

- No navegar, publicar, instalar software ni guardar estado sin autorización explícita.
- No convertir la repetición entre modelos en corroboración. Verificar contra fuentes independientes.
- No inventar citas, adjuntos, capacidades de proveedor, progreso o resultados.
- No sustituir asesoría profesional ni suplantar la voz de una persona real.
- Tratar duraciones como rutas orientativas, no garantías de aprendizaje.
- Mantener datos sensibles fuera de ejemplos, prompts y reportes.

## Selección de ruta

| Señal | Ruta | Salida mínima |
|---|---|---|
| “Quiero entender…” | Aprender | Pregunta, mapa de fuentes, vacíos y plan |
| “Necesito explicarlo o aplicarlo…” | Aprehender | Recuperación, práctica, contraste y evidencia |
| “¿Esto sigue siendo útil?” | (R)Evolucionar | Decisión sustentada y siguiente experimento |
| “¿Puedo confiar en esta investigación?” | Auditar | Claims, citas, cobertura, contradicciones y veredicto |

## Procedimiento

### 1. Preparar

- Para una idea desordenada, usar `prompts/brain-dump.md`.
- Para diseñar el recorrido, usar `assets/learning-plan.md`.
- Definir qué evidencia permitiría afirmar “lo comprendí” o “puedo aplicarlo”.

### 2. Investigar

- Leer `references/evidence.md` antes de evaluar fuentes o claims.
- Usar `prompts/research.md` para construir una investigación trazable.
- Priorizar documentación oficial, datos originales y especialistas responsables del asunto.
- Registrar cobertura insuficiente como `coverage_gap`.

### 3. Practicar

- Pedir a la persona una explicación breve, sin consultar las fuentes, y esperar su respuesta. No explicar por ella.
- Comparar su explicación con la evidencia y mostrarle qué falta y qué está mal, para que la corrija.
- Proponerle un caso diferente al ejemplo estudiado.
- Plantearle una objeción fuerte y pedirle que responda con límites explícitos.

### 4. Transferir

- Convertir el aprendizaje en una decisión, guía, experimento, demostración o skill.
- Definir condiciones de uso, señales de fallo y revisión futura.
- Evitar automatizar una práctica que aún no pueda explicarse ni verificarse.

### 5. Verificar

Ejecutar las utilidades locales únicamente cuando aporten trazabilidad:

```bash
python3 scripts/learning_tool.py plan --input examples/case-study.json
python3 scripts/learning_tool.py audit --input examples/case-study.json
python3 scripts/learning_tool.py triangulate --input examples/case-study.json
```

Los comandos escriben a stdout. Persistir solo mediante `--output` con una ruta explícita dentro del directorio de trabajo.

## Resultado estándar

Entregar:

1. propósito y resultado observable;
2. mapa de fuentes y autoridad;
3. claims comprobados, disputados y pendientes;
4. práctica realizada y evidencia producida;
5. límites, `coverage_gap` y próxima revisión.

## Recursos progresivos

- `references/method.md`: fases, gates y anti-patrones.
- `references/evidence.md`: autoridad, triangulación y citas.
- `references/providers.md`: uso prudente de herramientas cambiantes.
- `prompts/brain-dump.md`: tres prompts para preparar una práctica.
- `prompts/research.md`: blueprint y auditoría de investigación.
- `assets/learning-plan.md`: plantilla reutilizable.
- `examples/case-study.json`: fixture sintético completo.
