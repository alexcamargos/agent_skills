# Web UI Craft

<!-- AGENT_TRUST_HUB_BADGE_START -->
[![Agent Trust Hub: SAFE](https://img.shields.io/badge/Agent_Trust_Hub-SAFE-brightgreen?logo=shield)](https://ai.gendigital.com/skill-scanner)
<!-- AGENT_TRUST_HUB_BADGE_END -->

Skill agnóstica de plataforma voltada à direção estética intencional, polimento de microdetalhes de interface e auditoria UI/UX em arquivos reais de projetos web.

## Escopo e Complementaridade

`web-ui-craft` complementa `web-design-guidelines` sem duplicar checagens básicas de semântica HTML ou atributos ARIA:

- **Fluxo 1 (Criação de Interface):** classifica o modo de interface (`Operate`, `Read` ou `Experience`), define direção visual, paleta/tokens CSS e hierarquia de informação antes de gerar código, rejeitando estética genérica de IA.
- **Fluxo 2 (Auditoria UI/UX):** inspeciona arquivos reais de interface do projeto e entrega relatório priorizado (**Crítico**, **Alto**, **Médio**) com evidência por arquivo/seletor e correções concretas.

## Dimensões Cobertas

- Modos de interface: `Operate` (dashboards e apps), `Read` (documentação e leitura longa) e `Experience` (portfólios, currículos web e páginas editoriais).
- Microdetalhes de acabamento: hierarquia tipográfica, contraste de superfícies, espaçamento consistente, raio concêntrico, alinhamento óptico, matriz de estados interativos, responsividade fluida e exportação/impressão limpa em PDF (`@media print` e `@page`).

## Estrutura da Skill

- [`SKILL.md`](SKILL.md): instruções operacionais dos dois fluxos, regras de acabamento e formato de saída.
- [`references/modos-e-direcao-estetica.md`](references/modos-e-direcao-estetica.md): guia dos três modos de interface, blueprint pré-código, tokens CSS e catálogo de estética genérica a evitar.
- [`references/microdetalhes-e-impressao.md`](references/microdetalhes-e-impressao.md): fórmulas de raio concêntrico, alinhamento óptico, tipografia, estados interativos, responsividade e impressão em PDF.
- [`references/protocolo-auditoria-ui.md`](references/protocolo-auditoria-ui.md): rubrica de severidade, fronteira com `web-design-guidelines` e modelo de relatório.
- [`evals.json`](evals.json): casos positivos e negativos de disparo e comportamento esperado.
