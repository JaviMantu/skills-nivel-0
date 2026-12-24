---
name: compacto-disimulado
description: Caso de práctica con pasos compactos que nombran un archivo y no dicen nada. Se usa cuando el selftest del auditor busca ese defecto. No sirve para trabajo real.
---

# Caso de práctica

## 1 · Paso

Who: modelo. Expected inputs: la información de la carpeta (si falta: sigue).
S: hay cosas. P: hacer lo necesario.
E: `x.md` tiene lo que corresponde. C: nada.

## 2 · Step

Who: model. Expected inputs: {{data}} from the person (missing: ask «Which data?» and stop).
S: {{data}} is there. P: handle {{data}}.
E: `out.md` is complete and as expected. C: someone reads it.

## 3 · Passo

Who: modelo. Expected inputs: o necessário da pessoa (se não há: siga).
S: há coisas. P: resolver.
E: `x.md` tem o que for adequado. C: depois.
