<!-- SPDX-License-Identifier: MIT -->

# Evidencia, fuentes y triangulación

## Registro mínimo

Para cada fuente registrar: identificador, título, autor o entidad, fecha si existe, tipo, localizador público, claim asociado y estado de verificación.

## Jerarquía contextual

Preferir la fuente responsable del hecho: documentación oficial para capacidades de producto, publicación original para resultados de investigación, norma vigente para requisitos y datos primarios para métricas. Una fuente secundaria puede orientar, pero no reemplaza la autoridad necesaria para un claim material.

## Diversidad real

La triangulación exige independencia de evidencia, no cantidad de interfaces. Tres respuestas de IA basadas en la misma página equivalen a una fuente. Buscar perspectivas con autoridad y métodos diferentes cuando el tema lo requiera.

En los datos de `triangulate`, `authority` es el nombre de la entidad que produjo la evidencia. Un artículo que resume un estudio ajeno lleva la entidad del estudio, no la del artículo. Solo cuentan las fuentes verificadas. Una fuente verificada sin `authority` no suma diversidad y aparece en `without_authority`.

## Citas

No crear una cita que no pueda recuperarse. Parafrasear con precisión y conservar el localizador. Si una fuente es privada, no publicar su ubicación ni información personal derivada.

## Evidencia insuficiente

No rellenar vacíos. Usar `coverage_gap`, explicar qué falta y proponer la verificación más pequeña que permitiría avanzar.
