## 2 · Extrair riscos

Who: modelo. Expected inputs: {{semana}} do passo 1 (se faltar: volte ao passo 1); {{limite}} da pessoa (vazio: por padrão: alto).
S: `fontes.json` tem os relatórios de {{semana}}. P: listar os riscos de nível {{limite}}; ordenar é do passo 3.
E: `riscos.json` tem uma linha por risco, com sua citação. C: o passo 3 lê só esse arquivo.
