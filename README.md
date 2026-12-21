# Skills de Nivel 0 · Level 0 skills · Skills do Nível 0

## Español

Terminaste Nivel 0 y nos mostraste lo que construiste. Este es tu set de skills: aceleradores para llevar tu rendimiento al siguiente nivel.

- `paso-a-prompt`: convierte un paso escrito en prosa en un paso SPEC y lo comprueba.
- `audita-determinismo`: revisa una skill entera. Trae dentro el caso de Diego, en `fixtures/informe-semanal/`.
- `deterministic-skill-generator`: te entrevista y construye una skill que se prueba sola.
- `aprender-aprehender-revolucionar`: te ayuda a aprender a aprender. Ordena un tema, te pone a explicarlo sin notas y te muestra qué te falta.

La última está escrita en español y las demás en inglés. Todas te responden en tu idioma y tienen Licencia MIT: puedes usarlas, cambiarlas y compartirlas. Necesitan Python 3.9 o posterior y una herramienta que use skills, como Claude Code.

1. Copia las carpetas de `skills/` en la carpeta de skills de tu herramienta. En Claude Code es `~/.claude/skills/`.
2. Comprueba que funcionan. Desde esta carpeta:

       python3 skills/paso-a-prompt/scripts/selftest.py
       python3 skills/audita-determinismo/scripts/selftest.py
       python3 skills/audita-determinismo/fixtures/informe-semanal/scripts/selftest.py
       python3 skills/aprender-aprehender-revolucionar/scripts/selftest.py
       bash skills/deterministic-skill-generator/scripts/check.sh

   Las cuatro primeras deben terminar en `selftest: PASS` y la última, en `OK`. Si la última nombra un archivo `.DS_Store`, bórralo y repítela: lo crea el Finder de macOS.

## English

You finished Level 0 and showed us what you built. This is your set of skills: accelerators to take your performance to the next level.

- `paso-a-prompt`: turns a step written in prose into a SPEC step and checks it.
- `audita-determinismo`: reviews a whole skill. Diego’s case is inside, in `fixtures/informe-semanal/`, in Spanish.
- `deterministic-skill-generator`: interviews you and builds a skill that tests itself.
- `aprender-aprehender-revolucionar`: helps you learn how to learn. It maps a topic, has you explain it without notes and shows you what is missing.

The last one is written in Spanish and the others in English. They all answer in your language and have the MIT License: you can use, change and share them. They need Python 3.9 or later and a tool that uses skills, such as Claude Code.

1. Copy the folders of `skills/` into your tool’s skills folder. In Claude Code it is `~/.claude/skills/`.
2. Check that they work: from this folder, run the commands above. The first four must end in `selftest: PASS` and the last one in `OK`. If the last one names a `.DS_Store` file, delete it and run it again: the macOS Finder creates it.

## Português

Você terminou o Nível 0 e nos mostrou o que construiu. Este é o seu conjunto de skills: aceleradores para levar seu desempenho ao próximo nível.

- `paso-a-prompt`: transforma um passo escrito em prosa em um passo SPEC e o verifica.
- `audita-determinismo`: revisa uma skill inteira. Traz dentro o caso do Diego, em `fixtures/informe-semanal/`, em espanhol.
- `deterministic-skill-generator`: entrevista você e constrói uma skill que se testa sozinha.
- `aprender-aprehender-revolucionar`: ajuda você a aprender a aprender. Organiza um tema, faz você explicá-lo sem anotações e mostra o que falta.

A última está escrita em espanhol e as demais em inglês. Todas respondem no seu idioma e têm a Licença MIT: você pode usar, alterar e compartilhar. Precisam de Python 3.9 ou posterior e de uma ferramenta que use skills, como o Claude Code.

1. Copie as pastas de `skills/` para a pasta de skills da sua ferramenta. No Claude Code é `~/.claude/skills/`.
2. Verifique se funcionam: nesta pasta, execute os comandos de cima. Os quatro primeiros devem terminar em `selftest: PASS` e o último, em `OK`. Se o último citar um arquivo `.DS_Store`, apague-o e execute de novo: o Finder do macOS cria esse arquivo.

---

Javier Montaño · MetodologIA · https://metodologia.info · 2026 · MIT
