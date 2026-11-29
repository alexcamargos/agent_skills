# ASD-STE100 PT-BR

<!-- AGENT_TRUST_HUB_BADGE_START -->
[![Agent Trust Hub: SAFE](https://img.shields.io/badge/Agent_Trust_Hub-SAFE-brightgreen?logo=shield)](https://ai.gendigital.com/skill-scanner)
<!-- AGENT_TRUST_HUB_BADGE_END -->

A skill **ASD-STE100 PT-BR** aplica os princípios de linguagem controlada da norma [ASD-STE100 Simplified Technical English](https://www.asd-ste100.org/) ao português do Brasil para tornar respostas de LLMs e textos técnicos diretos, claros e livres de ambiguidade na primeira leitura.

Além das regras estruturais e lexicais adaptadas às particularidades gramaticais do português (gerundismo, pretérito perfeito composto, cadeias de "de", pronomes ambíguos e desambiguação de `deve`/`pode`), a skill remove sistematicamente o ruído típico de conversas com IA: aberturas vazias, resumos redundantes, ofertas genéricas e rodeios empilhados.

> **Aviso de escopo:** a norma ASD-STE100 oficial define somente o inglês. As regras desta skill são uma adaptação para o português do Brasil inspirada na Issue 9 (janeiro de 2025). Este projeto não reproduz o dicionário proprietário da ASD e não é certificado nem endossado pela organização.

---

## Principais características

- **Agnóstica de modelo e plataforma:** funciona em qualquer agente, editor ou interface de LLM.
- **Limites calibrados para o português:** teto de **22 palavras** por frase no modo Estrito (instruções, comandos e mensagens de erro) e **28 palavras** no modo Estilo STE (respostas conversacionais e explicações), compensando artigos e preposições obrigatórias do português frente aos 20/25 da norma em inglês.
- **Proteção estrita de modalidade:** rodeios vazios (*"é importante ressaltar que"*) são cortados, mas incerteza real (*"pode ter falhado"*, *"talvez"*, *"teria"*) é sempre preservada como conteúdo factual.
- **Resolução explícita de conflitos:** define hierarquia clara frente às skills [`humanizer`](../humanizer/SKILL.md) e [`scientific-writing`](../scientific-writing/SKILL.md).
- **Linter determinístico autocontido:** CLI em Python 3.10+ (somente biblioteca padrão) com modos `--mode estrito|estilo`, verificação de regras estruturais, rotação de sinônimos e ruído de IA.

---

## Estrutura da skill

```text
skills/asd-ste100-ptbr/
├── SKILL.md                                     # Especificacao operacional principal
├── README.md                                    # Visao geral, arquitetura e uso
├── references/
│   ├── regras-de-escrita.md                     # Categorias ASD-STE100 e adaptacoes PT-BR
│   ├── matriz-conflitos-skills.md               # Precedencia vs. humanizer e scientific-writing
│   └── glossario-substituicoes-pt-br.md         # Guia pratico "evite -> prefira" em PT-BR
├── examples/
│   ├── antes-depois.md                          # Exemplos comentados de transformacao
│   └── casos-limite-linter.md                   # Fixture invalida para teste do linter
└── scripts/
    └── ste_lint_pt.py                           # Linter CLI deterministico (stdlib-only)
```

---

## Como usar

### Em respostas diretas ou reescrita via LLM

Ative a skill no agente ou informe o pedido diretamente:

```text
Responda em portugues tecnico simplificado (asd-ste100-ptbr): como resolver conflito de merge no Git?
Reescreva esta mensagem de erro usando asd-ste100-ptbr em modo Estrito.
Simplifique esta explicacao e mostre a tabela antes/depois com as regras violadas.
```

### Auditoria determinística via CLI

O linter em [`scripts/ste_lint_pt.py`](scripts/ste_lint_pt.py) não exige dependências externas e pode ser executado diretamente sobre arquivos Markdown ou `stdin` (substitua `<skill_dir>` pelo diretório onde a skill está instalada, como `~/.agents/skills/asd-ste100-ptbr` ou `skills/asd-ste100-ptbr` na raiz deste repositório):

```bash
# Modo padrao (estilo: teto de 28 palavras, rotacao de sinônimos como recomendacao)
uv run python <skill_dir>/scripts/ste_lint_pt.py ARQUIVO.md

# Modo estrito (teto de 22 palavras, rotacao de sinonimos como violacao grave)
uv run python <skill_dir>/scripts/ste_lint_pt.py --mode estrito ARQUIVO.md

# Leitura via stdin com saida JSON
echo "Otima pergunta! Vou estar enviando o relatorio; fico a disposicao." | uv run python <skill_dir>/scripts/ste_lint_pt.py --json

# Adocao gradual com baseline e regras silenciadas
uv run python <skill_dir>/scripts/ste_lint_pt.py --baseline 5 --disable voz-passiva --disable tempo-composto ARQUIVO.md

# Verificacao da fixture de casos-limite (deve acusar 2 violacoes graves)
uv run python <skill_dir>/scripts/ste_lint_pt.py <skill_dir>/examples/casos-limite-linter.md
```

### Regras verificadas pelo linter

- **Graves (retornam código de saída 1 acima do `--baseline`):** `ponto-e-virgula`, `gerundismo`, `jargao-corporativo`, `adjetivo-de-marketing`, `verbo-suporte`, `frase-longa`, `conjuncao-solta`, `introducao-vazia`, `oferta-generica`, `rodeio-vazio` e `rotacao-de-sinonimos` (no modo `estrito`).
- **Recomendações (nunca falham o código de saída):** `voz-passiva`, `tempo-composto`, `o-mesmo-pronome`, `cliche-ia` e `rotacao-de-sinonimos` (no modo `estilo`).
- **Nunca marcadas por projeto:** expressões de modalidade epistêmica (`pode`, `poderia`, `talvez`, `provavelmente`, `pode ter falhado`, `teria falhado`).

---

## Fontes oficiais da norma de referência

- [ASD-STE100: site oficial](https://www.asd-ste100.org/)
- [ASD-STE100: About STE](https://www.asd-ste100.org/about_STE.html)
- [ASD Europe: Simplified Technical English](https://www.asd-europe.org/standards-specifications/simplified-technical-english/)
- [Simplified Technical English: Wikipedia](https://en.wikipedia.org/wiki/Simplified_Technical_English)
- [TechScribe: ASD-STE100 Simplified Technical English](https://www.techscribe.co.uk/techw/asd-simplified-technical-english.htm)
- [SKYbrary: Simplified Technical English (STE)](https://skybrary.aero/articles/simplified-technical-english-ste)
