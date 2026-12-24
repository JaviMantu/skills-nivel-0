---
name: terminado-sin-archivo
description: Caso de práctica con un terminado que no nombra ningún archivo. Se usa cuando el selftest del auditor busca ese defecto. No sirve para trabajo real.
---

# Caso de práctica

## 1 · Paso

Who: model. Expected inputs: {{topic}} from the person (missing: ask «Which topic?» and stop).
S: {{topic}} changes one table.
P: write the change and the way back.
E: both files exist and `down` undoes `up`.
C: the next step applies the change.
