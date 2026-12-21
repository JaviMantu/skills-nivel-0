# Teoría de la mente para el generador: verificación de dos reportes y qué adoptamos

Fecha: 2026-10-24. Fuentes revisadas: dos reportes generados con Gemini, de 28 páginas cada uno, que no se incluyen aquí: «Theory of Mind como competencia crítica en 2026» (en adelante, A) y «Teoría de la Mente computacional» (en adelante, B). [DOC]

## En breve

1. Las fuentes que citan existen: ninguna de las 39 verificadas es inventada. [DOC]
2. Las cifras no son confiables tal como están escritas. Hay una afirmación contradicha (Kosinski, «niños de nueve años»), una cifra que no aparece en su fuente (SimToM, +22,9 %), una regla que el paper no contiene (A-ToM, «k propio = k del otro + 1»), dos identificadores arXiv equivocados (ToM-SWE e Inner Thoughts) y varias cifras tomadas de una ablación o de un subconjunto en lugar del resultado principal. [DOC]
3. A se apoya sobre todo en blogs y páginas personales de 2026. B se apoya más en literatura revisada por pares de 2024 y 2025. Para decidir, B pesa más. [INFERENCIA]
4. Adoptamos los mecanismos dentro del generador, en cada etapa: el intake pregunta por tres mentes y las devuelve en el playback; el procedimiento y los marcadores del spec las convierten en obligaciones; el compilador rechaza checkpoints sin contexto o con prompts que piden memoria imposible; y todo skill creado hereda reglas para quien responde sus checkpoints. [CÓDIGO]
5. No adoptamos las taxonomías que los reportes proponen sin validación (niveles L0 a L5, marcos de 7 y 8 capas, seis arquetipos), ni las fórmulas, ni la memoria persistente del usuario. [DOC]

## Qué dicen los reportes, en una frase

Un skill falla cuando su autor asume que quien lo ejecuta sabe lo que solo el autor sabe. La teoría de la mente, aplicada al diseño, consiste en modelar por escrito qué ve, qué quiere y qué cree cada mente que toca el skill: el modelo que lo ejecuta, la persona que lo invoca y la audiencia del resultado. [DOC]

## Verificación, fuente por fuente

Veredictos: **confirmado** (la fuente existe y dice eso), **parcial** (existe, pero cambian cifras, fecha, sede o atribución), **contradicho**, **no encontrado**.

### Diseño de skills (la base de lo que adoptamos)

| Afirmación de los reportes | Veredicto | Lo que dice la fuente |
|---|---|---|
| Wetch reescribió el skill `frontend-design` de Anthropic con «Model Theory of Mind» y ganó el 75 % de las comparaciones (p = 0,0063) en 50 escenarios; 80 % en Haiku 4.5, 70 % en Sonnet 4.5 y 60 % en Opus 4.5 | parcial | Blog del 5 de enero de 2026. Ganó 21 de 28 comparaciones decisivas sobre 30 evaluaciones, no 50 (50 es el banco de prompts). La p es de una cola (0,0125 de dos colas). Por modelo dice 8, 7 y 6 de 10. Un solo juez: Claude Opus 4.5. Sirve como indicio, no como benchmark. |
| La instrucción original decía «NEVER converge on common choices (Space Grotesk, for example) across generations» | confirmado | Está en el commit `0075614` de `anthropics/skills` (4 de diciembre de 2025); las versiones posteriores ya no la tienen. |
| Skill RSI mejora un skill como experimento campeón contra retador, cambiando una superficie por vez | confirmado | Página de Wetch del 2 de junio de 2026. SkillEval (13 de enero de 2026) es una herramienta de comparación A/B a ciegas. |
| Boggs: cuatro técnicas (decir qué sabes y qué no, describir a la audiencia, prueba del panel, metas antes que soluciones) | confirmado | Blog de Think Technologies Group, 25 de marzo de 2026. Que lo presentó en la cumbre HFTP de Austin lo afirma el propio blog; no hay otra fuente. |
| ToM-SWE: plugin de Claude Code con memoria del usuario en tres niveles, basado en arXiv:2505.15842 | parcial | El repositorio `sjarmak/tom-swe` existe y coincide en tres niveles, cuatro hooks y penalización 0,5. Pero 2505.15842 es otro paper (de grafos). El paper real de ToM-SWE es arXiv:2510.21903 (Zhou y otros, CMU y All Hands AI). |
| Un mensaje enviado no es conocimiento hasta que el receptor lo procesa (Prashu) | parcial | La página de datarekha existe y separa estado del mundo y creencia del agente. La frase está parafraseada y la hora del incidente no coincide. |

### Papers de 2026

| Afirmación | Veredicto | Lo que dice la fuente |
|---|---|---|
| CToM: el asistente redacta, predice la respuesta del usuario y revisa; reduce las respuestas del usuario 8 % en código y 17 % en escritura; forzar más preguntas baja el puntaje | confirmado | arXiv:2610.12872 (9 de octubre de 2026), preprint. El modelo se entrenó con GRPO: instruir a un modelo con un prompt no es lo mismo que entrenarlo. |
| Agent-ToM: F1 0,861 frente a 0,722 de un ensamble de 17 llamadas; 0,966 con GPT-5 | parcial | El resultado principal es 0,782 frente a 0,727. El 0,861 sale de un subconjunto de una ablación, y el 0,966 es dentro de distribución (0,855 fuera). |
| Kostka y Chudziak: añadir creencias internas a la teoría de la mente hunde a Llama 3.1 8B de 38,33 a 30,02 | confirmado | Cifras exactas. arXiv del 24 de febrero de 2026; la sede es ICCCI 2025. |
| A-ToM: un agente debe ajustar su orden a «k del otro + 1» | contradicho en esa regla | El paper (AAAI-26) dice que los pares k ± 1 están alineados; no prescribe k + 1. |
| Gong y otros: las mejoras de teoría de la mente en benchmarks estáticos no se trasladan a la interacción | confirmado, con matiz | Findings of ACL 2026. El resumen dice «no siempre» se trasladan. |
| Caída de cerca del 40 % de confiabilidad en diálogos de varios turnos (Saßmannshausen y Wagener) | parcial | Ellos citan a Laban y otros (2025), que miden una caída de desempeño del 39 %, no de confiabilidad. |
| BRACE, Cukurova, Matta, revisión de Liu y otros | confirmados | Existen; BRACE es de un solo autor y su título dice «interaction», no «collaboration». |

### Literatura 2024–2025

| Afirmación | Veredicto | Lo que dice la fuente |
|---|---|---|
| Strachan y otros: GPT-4 iguala o supera a 1.907 humanos salvo en meteduras de pata (faux pas) | confirmado | Nature Human Behaviour 2024. En creencia falsa ambos llegan al techo, así que «superar» exagera. |
| Street y otros: GPT-4 supera a adultos en inferencias de sexto orden | confirmado | Publicado luego en Frontiers in Human Neuroscience. |
| Kosinski: GPT-4 rinde como niños de nueve años y adultos | contradicho | PNAS 2024: GPT-4 resolvió el 75 % de las tareas, como niños de seis años. Lo de nueve años es de una versión de 2023 sobre GPT-3. |
| ToMAgent: +2,33 en relación interpersonal frente a +1,51 (A) o +0,58 (B) | parcial | Ambas cifras existen con comparadores distintos (GPT-5-nano y el modelo base). El 82,4 % frente a 77,7 % es la proporción de estados de primer orden generados, no una exactitud. |
| SimToM mejora +22,9 % en BigToM | no encontrado | La tabla da +23,0, +20,5, +29,5 y +3,0 según el modelo. |
| SimpleToM: cerca de 90 % al preguntar por el estado mental, 50 % al predecir la conducta, 15 % al juzgarla | parcial | Para GPT-4o: 95,6, 49,5 y 15,3. Los modelos de razonamiento rinden bastante más. |
| Inner Thoughts: preferido el 82 % de las veces | parcial | Cifra correcta, pero el paper es arXiv:2501.00383 (CHI 2025), y el 82 % viene de evaluadores que comparaban 100 conversaciones simuladas. |
| Wang y Goel: teoría de la mente mutua en tres etapas; estudio con 218 participantes | parcial | Las tres etapas se confirman. El 218 no aparece: es la suma de dos estudios. |
| MindForge triplica los hitos frente a Voyager | confirmado, con matiz | Solo en el escenario de instrucción y por tres componentes juntos, no solo por modelar la mente del otro. |

## Qué adoptamos y por qué

| Etapa | Mecanismo adoptado | Dónde vive | Evidencia | Cómo se verifica |
|---|---|---|---|---|
| Intake | Tres mentes: `user_mind`, `model_mind` (obligatorias) y `audience_mind` (opcional) | `assets/intake/question-bank.json` | Boggs; Strachan y SimpleToM: los modelos saben responder sobre mentes, pero no lo aplican si nadie lo pide | El ledger no queda completo sin ellas; el demo sellado llega a `BUILT_VERIFIED`. |
| Intake | El playback abre con lo sabido, supuesto y desconocido, y con las tres mentes, para que la persona confirme cómo se la modeló | `assets/intake/playback.md.tpl` | Boggs (técnica 1); Wang y Goel (la persona reconoce cómo la interpreta el sistema) | El hash del playback cambia si cambia una respuesta. |
| Intake | Preguntar solo lo que vive en la cabeza de la persona | `references/intake.md`, entrevistador | Ablación de CToM | Práctica documentada (no se puede verificar con un script). |
| Proceso | «Minds the procedure serves»: cada mente con la obligación de diseño que crea | `assets/intake/procedure.md.tpl` | CToM, Boggs | Se genera desde el ledger. |
| Proceso | Los marcadores `TODO(judgment)` de `to-spec` llevan las obligaciones: contexto de cada checkpoint, checkpoint de revisión si hay audiencia, caso desde la creencia falsa | `scripts/intake.py` | CToM, Strachan | Ningún spec compila con un marcador sin resolver. |
| Proceso | Andamiaje de teoría de la mente solo cuando un caso que falla lo justifica | `references/procedure.md` | Kostka y Chudziak | Práctica documentada. |
| Compilador | Rechazar checkpoints con `context` vacío | `scripts/runtime.py`, fixture `checkpoint-empty-context` | Prashu; la arquitectura: el checkpoint solo ve su prompt y su contexto | El fixture debe fallar; si alguien quita la regla, la autoevaluación se pone roja. |
| Compilador | Rechazar prompts que piden memoria de sesiones, conversaciones o ejecuciones anteriores, o elecciones «entre generaciones» | `scripts/runtime.py`, fixtures en `tests/tom/` | Wetch (indicio) | Dos fixtures, en inglés y en español. |
| Skills creados | Reglas para quien responde un checkpoint: trabajar solo con lo recibido y nombrar lo que falta, separar lo dicho de lo inferido, y borrador, objeción y revisión para textos que lee otro | `assets/child/operator.md.tpl`, `assets/child/SKILL.md.tpl` | Boggs, CToM, Strachan | Todo hijo compilado lleva esas reglas. |
| Skills creados | Pautas de diseño de checkpoints: contexto suficiente, NEVER/INSTEAD, lista `unknowns`, revisión aislada | `references/pattern.md` | Wetch, CToM | Pauta documentada; las dos primeras tienen regla en el compilador. |
| Referencia | `theory-of-mind-review`: las pautas aplicadas en un spec que también compila como skill de revisión | `examples/theory-of-mind-review` | CToM y las tres mentes | La autoevaluación lo construye dos veces en cada corrida. |

## Hoja de ruta para seguir mejorando el generador

Ordenada por valor sobre costo. Ninguna está hecha. [INFERENCIA]

1. **Campos citados que no se pasan.** Avisar cuando un prompt nombra un campo de `input_schema` que no está en su `context`. Es determinista, pero puede dar falsos positivos con palabras comunes; conviene empezar como aviso.
2. **Contradicción mecánica entre mentes y nivel.** Que el intake marque una contradicción cuando `model_mind` dice que no hay pasos de juicio pero `judgments` lista alguno, o al revés.
3. **Revisión de audiencia como paso del esqueleto.** Hoy el marcador la exige; un paso pre-armado en el spec reduciría el trabajo del autor.
4. **Campeón contra retador.** Comparar a ciegas dos versiones construidas de un skill con un evaluador independiente y una prueba de signo, cambiando una sola superficie por vez (patrón de Skill RSI).
5. **Evaluación en primera persona.** Además de los trigger evals, casos con un usuario simulado que trae una creencia falsa o una meta no dicha (Gong y otros, SimpleToM).
6. **Afinar el lint con casos reales.** Registrar falsos positivos y prompts imposibles que se escaparon; cada uno entra como fixture.

## Glosario

- **Teoría de la mente:** capacidad de atribuir a otro creencias, deseos, intenciones y conocimiento distintos de los propios, y de anticipar su conducta a partir de ellos.
- **Model ToM:** la teoría de la mente que el autor de un skill tiene sobre el modelo que lo ejecuta: qué ve, qué puede recordar y qué puede hacer dentro de una sola petición.
- **Checkpoint:** paso del skill que requiere juicio; un modelo o una persona responde con un esquema fijo.
- **`context`:** los datos que un checkpoint recibe junto a su prompt. Es todo lo que su lector ve.
- **Creencia falsa:** algo que una mente da por cierto y no lo es; la prueba de Sally y Anne lo mide en niños.
- **CToM:** Collaborative Theory of Mind; el asistente redacta, predice cómo responderá el usuario y revisa antes de mostrar.
- **Fixture:** caso de prueba que el generador debe rechazar; si deja de fallar, la autoevaluación se pone roja.
- **Ablación:** experimento que quita o fuerza una pieza para medir cuánto aporta.
