## Passo 2 · Extrair riscos
Quem: modelo
Entradas esperadas:
- {{semana}}: vem de fontes.json, campo semana. Se faltar, pergunte “De que semana é o relatório?” e pare.
- {{limite}}: vem da pessoa; por padrão: alto e médio.
- {{equipes}}: vem dos arquivos da pasta. Se faltarem, pergunte “Quais equipes?” e pare.
S · Situação: o passo 1 deixou fontes.json com os relatórios da semana {{semana}}, um para cada equipe de {{equipes}}.
P · Propósito: listar os riscos com impacto {{limite}}. Você não redige nem ordena: isso é o passo 3.
E · Expectativas:
- Saída: riscos.json, uma lista; cada risco com id, título, impacto, fonte (arquivo e página) e a citação textual que o sustenta.
- Concluído: riscos.json tem uma linha por risco, com sua fonte e sua citação, e nenhum vem de fora de fontes.json.
- Se faltar um dado: não invente; anote em faltantes com a pergunta que resolveria.
C · Contexto: você lê só fontes.json. O passo 3 usa riscos.json para redigir o relatório do comitê.
