<!-- SPDX-License-Identifier: MIT -->

# Aprender · Aprehender · (R)Evolucionar

Skill abierta de MetodologIA para convertir una intención de aprendizaje en investigación trazable, práctica y transferencia. Funciona sin red y sin guardar estado por defecto.

## Qué aporta

- Un router breve para aprender, practicar, auditar o actualizar conocimiento.
- Tres prompts de *brain dump* con un único input.
- Reglas para comprobar fuentes sin confundir consenso de modelos con evidencia.
- Una CLI determinista para planificar, auditar, triangular y registrar progreso opt-in.
- Un ejemplo sintético y pruebas de la CLI.

## Instalación

1. Copia la carpeta `aprender-aprehender-revolucionar` en la carpeta de skills de tu herramienta. En Claude Code es `~/.claude/skills/`.
2. Comprueba que funciona. Desde esta carpeta, `python3 scripts/selftest.py` debe terminar en `selftest: PASS`.

La ubicación de las skills cambia según la herramienta: confírmala en su documentación.

## Inicio rápido

Invocar con frases como:

- “Ayúdame a aprender este tema con fuentes verificables.”
- “Convierte estas notas en un plan de aprendizaje.”
- “Audita si esta investigación sustenta sus conclusiones.”
- “Necesito practicar para explicarlo sin notas.”

Probar la CLI:

```bash
python3 scripts/learning_tool.py plan --input examples/case-study.json
python3 scripts/selftest.py
```

## Licencias y procedencia

Esta implementación v2.0.0, sus nuevos prompts, scripts, plantillas y ejemplos están bajo licencia MIT. El playbook histórico y la skill histórica permanecen bajo CC BY-NC-SA 4.0 y **no forman parte** del paquete MIT. Consultar `NOTICE.md`.

## Privacidad

La skill no incluye telemetría, conectores ni persistencia automática. Los ejemplos son sintéticos. Revisar los datos antes de compartirlos con cualquier proveedor externo.

## Contribuir

Escribe a contacto@metodologia.info con un caso reproducible y evidencia.
