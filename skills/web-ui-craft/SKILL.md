---
name: web-ui-craft
description: >-
  Define direção estética intencional, tokens CSS, hierarquia visual e
  polimento de microdetalhes na criação de interfaces web (modos Operate, Read
  e Experience, incluindo exportação limpa em PDF), e conduz auditorias UI/UX
  em arquivos reais com relatório priorizado (Crítico, Alto, Médio) e correções
  concretas. Complementa web-design-guidelines sem duplicar checagens básicas
  de HTML/ARIA. Use ao projetar páginas, dashboards, documentações, portfólios,
  currículos web ou auditar qualidade visual, responsividade e acabamento CSS.
---

# Web UI Craft

Skill para elevar o acabamento visual, a coerência estrutural e a qualidade de interação de interfaces web em qualquer stack (HTML/CSS puro, React, Vue, Svelte, Astro, templates server-side ou aplicativos estáticos).

Opera de forma complementar à `web-design-guidelines`: regras básicas de semântica HTML, rotulagem de formulários e conformidade mecânica de atributos ARIA permanecem sob `web-design-guidelines`, enquanto `web-ui-craft` concentra-se em direção estética intencional, adequação ao modo de interface, arquitetura de tokens CSS, polimento de microdetalhes, responsividade e impressão/exportação em PDF.

---

## Quando Usar

- **Criação ou redesenho de interface web:** construir dashboards, aplicações internas, documentação técnica, landing pages editoriais, portfólios ou currículos web evitando estética genérica de IA.
- **Polimento visual e de microdetalhes:** refinar hierarquia tipográfica, contraste de superfícies, ritmo de espaçamento, raios concêntricos, alinhamento óptico, estados interativos e comportamento responsivo.
- **Exportação limpa para PDF / impressão:** estruturar folhas de estilo `@media print` e `@page` para currículos web, relatórios analíticos e documentação imprimível.
- **Auditoria UI/UX baseada em código real:** inspecionar arquivos de interface existentes no repositório e produzir diagnóstico priorizado por severidade com evidências por arquivo e seletor.

**Quando não ativar:**

- Auditoria estritamente mecânica de atributos ARIA, landmarks ou validação de formulários HTML sem escopo visual ou de acabamento (delegar para `web-design-guidelines`).
- Tarefas puramente de backend, modelagem de banco de dados, scripts de ETL ou infraestrutura sem camada de interface web.

---

## Modos de Interface

Antes de decidir paleta, densidade ou tipografia, classifique a interface em um dos três modos canônicos (detalhes completos em [references/modos-e-direcao-estetica.md](references/modos-e-direcao-estetica.md)):

| Modo | Contexto típico | Prioridades de design | Armadilha a evitar |
| :--- | :--- | :--- | :--- |
| **Operate** | Dashboards, aplicações web, painéis operacionais, CRUDs | Alta escaneabilidade, densidade controlada, `tabular-nums`, hierarquia clara de ações primária/secundária, feedback rápido de estado | Excesso de decoração, sombras pesadas ou espaçamento exagerado que quebra a leitura de tabelas e métricas |
| **Read** | Documentação técnica, blogs, artigos, guias, relatórios | Medida confortável (`60ch` a `72ch`), ritmo vertical estável, contraste equilibrado para leitura prolongada, blocos de código e tabelas legíveis | Linhas longas demais, tipografia sem contraste entre níveis de título ou ruído visual lateral |
| **Experience** | Portfólios, currículos web, páginas editoriais, vitrines | Identidade visual memorável, composição deliberada, contraste tipográfico expressivo, espaço negativo intencional e impressão/PDF fiel quando aplicável | Clichês genéricos de SaaS, gradientes arbitrários ou animações que comprometem legibilidade e impressão |

Quando uma página combinar dois modos (por exemplo, um portfólio com seção de estudo de caso longo), defina um modo principal e declare onde a regra secundária entra em vigor.

---

## Metodologia Passo a Passo

### Fluxo 1: Criação de Interface

Siga a sequência abaixo antes de escrever HTML, CSS ou componentes:

1. **Classificar contexto e modo de interface:** identifique público, tarefa principal do usuário, modo predominante (`Operate`, `Read` ou `Experience`), dispositivos prioritários e necessidade de exportação em PDF.
2. **Definir direção visual intencional (pré-código):** registre em 4 a 6 linhas:
   - Conceito estético e tom visual (ex.: editorial técnico de alto contraste, painel instrumental sóbrio, currículo tipográfico inspirado em impressão suíça).
   - Par tipográfico intencional (display/títulos + corpo + monoespaçada quando houver dados ou código) com justificativa funcional.
   - Paleta semântica enxuta (superfície base, superfície elevada, texto primário/secundário, borda sutil e no máximo uma cor de destaque com variante de estado).
   - Decisões explícitas do que evitar (rejeição de estética genérica de IA).
3. **Projetar arquitetura de tokens CSS e hierarquia de informação:**
   - Declare tokens em `:root` (`--surface-*`, `--text-*`, `--border-*`, `--accent-*`, `--font-*`, `--space-*`, `--radius-*`).
   - Defina a ordem de leitura da tela (nível 1: objetivo/valor principal; nível 2: contexto e ações de suporte; nível 3: metadados e detalhes secundários).
4. **Implementar com polimento de microdetalhes:**
   - Aplique a escala tipográfica, contraste verificado, grade de espaçamento consistente, raios concêntricos, alinhamento óptico, matriz completa de estados interativos e layout fluido responsivo.
   - Inclua regras `@media print` e `@page` sempre que a interface representar currículo, relatório, documentação ou página imprimível.
5. **Executar verificação final de acabamento:** revise o código gerado contra o checklist de [references/microdetalhes-e-impressao.md](references/microdetalhes-e-impressao.md) antes de entregar.

### Fluxo 2: Auditoria UI/UX de Projeto Existente

1. **Inspecionar arquivos reais de interface:** leia os arquivos concretos do repositório (HTML, CSS/SCSS, configurações de tokens/temas, componentes de UI e estilos de impressão). Nunca invente seletores, classes ou linhas que não foram verificados diretamente no código.
2. **Identificar o modo da interface e o sistema de design atual:** determine se a aplicação pertence a `Operate`, `Read` ou `Experience` e mapeie tokens, breakpoints e folhas de estilo já existentes para que as correções respeitem a arquitetura do projeto.
3. **Executar varredura estruturada por dimensão:** avalie cada eixo de [references/protocolo-auditoria-ui.md](references/protocolo-auditoria-ui.md):
   - Direção visual, hierarquia de informação e sinais de estética genérica.
   - Tipografia, contraste de texto/superfícies e disciplina de tokens CSS.
   - Espaçamento, proximidade, raios concêntricos e alinhamento óptico.
   - Estados interativos (`hover`, `focus-visible`, `active`, `disabled`, vazio, carregamento, erro) e respeito a `prefers-reduced-motion`.
   - Responsividade (overflow horizontal, fluidez de grade, alvos de toque).
   - Exportação/impressão em PDF (`@media print`, quebras de página, contraste em papel) quando pertinente ao artefato.
4. **Priorizar achados por severidade:** classifique cada problema em **Crítico**, **Alto** ou **Médio**, agrupando causas-raiz compartilhadas em vez de listar dezenas de sintomas repetidos.
5. **Entregar correções concretas:** cada achado deve trazer `arquivo:linha`, seletor ou componente exato, impacto observável e patch concreto (CSS, token ou ajuste estrutural). Se houver problemas de HTML/ARIA fora do escopo desta skill, sinalize em uma nota curta recomendando complementação com `web-design-guidelines`.

---

## Regras e Boas Práticas

### Direção Estética e Rejeição de Estética Genérica de IA
- Não gere telas com layout padrão de "hero centralizado + gradiente roxo/índigo genérico + três cards idênticos com ícone em círculo colorido" sem justificativa real de marca ou produto.
- Evite fontes padrão usadas no piloto automático sem ajuste de escala, peso ou entrelinha; escolha tipografia alinhada ao modo da interface e configure `font-variant-numeric: tabular-nums` em números, KPIs e tabelas.
- Limite cores de destaque: uma cor primária funcional e cores semânticas reservadas para estado (sucesso, alerta, erro). Superfícies devem se diferenciar por luminosidade e borda fina antes de recorrer a sombras pesadas.

### Microdetalhes de Acabamento
- **Raio concêntrico:** em elementos aninhados (card com botão, input ou imagem interna), mantenha `raio_externo = raio_interno + padding` (ou ajuste equivalente) para preservar curvas paralelas sem folgas irregulares.
- **Alinhamento óptico:** alinhe visualmente ícones com a altura-x do texto, compense padding lateral em botões com ícone e ajuste margem óptica de títulos grandes para evitar deslocamento visual à esquerda.
- **Espaçamento e proximidade:** use escala consistente (múltiplos de `4px` ou `8px`); o espaço interno de um componente deve ser menor ou igual à distância entre grupos distintos.
- **Contraste e legibilidade:** garanta contraste mínimo WCAG AA (`4.5:1` para texto normal, `3:1` para texto grande e componentes gráficos/bordas interativas) tanto em tema claro quanto escuro.
- **Estados interativos completos:** todo elemento clicável ou editável precisa definir estados distinguíveis (`hover`, `focus-visible`, `active`, `disabled`) e transições sóbrias (`150ms` a `220ms`) protegidas por `@media (prefers-reduced-motion: reduce)`.
- **Responsividade real:** elimine overflow horizontal em larguras de `320px` a `1440px+`, use tamanhos fluidos (`clamp()`, `minmax()`) e mantenha alvos de toque de pelo menos `44px x 44px` em telas móveis.
- **Impressão e PDF limpos:** em `@media print`, oculte navegação fixa e controles não imprimíveis, remova fundos escuros custosos de tinta, preserve cores essenciais apenas quando semânticas, aplique `break-inside: avoid` em blocos indivisíveis e `break-after: avoid` em títulos.

### Fronteira com `web-design-guidelines`
- Não repita checklists extensos de atributos ARIA, hierarquia de landmarks HTML ou associação básica de rótulos de formulário quando o foco for acabamento visual; trate apenas os pontos que cruzam diretamente com legibilidade, foco visível e contraste visual, referenciando `web-design-guidelines` para auditoria normativa de acessibilidade HTML.

---

## Formato de Saída

### Na Criação de Interface (Fluxo 1)
1. **Resumo de Direção Visual:** modo escolhido (`Operate`, `Read` ou `Experience`), conceito estético, par tipográfico, paleta semântica e antipadrões evitados.
2. **Tokens e Hierarquia:** bloco de tokens CSS (`:root`) e mapa curto de hierarquia de informação.
3. **Código de Implementação:** arquivos ou blocos prontos, responsivos e com estados interativos e `@media print` (quando aplicável).
4. **Checklist de Acabamento Aplicado:** confirmação objetiva dos microdetalhes implementados.

### Na Auditoria UI/UX (Fluxo 2)
1. **Contexto Auditado:** lista dos arquivos reais inspecionados e modo de interface identificado (`Operate`, `Read` ou `Experience`).
2. **Resumo Executivo:** contagem de achados por severidade (`Crítico`, `Alto`, `Médio`) e 2 a 3 prioridades imediatas.
3. **Achados Priorizados:** seções `### Crítico`, `### Alto` e `### Médio`. Cada item deve conter:
   - **Evidência:** `caminho/do/arquivo:linha` e seletor/componente real.
   - **Diagnóstico:** causa técnica e impacto observável na experiência do usuário.
   - **Correção concreta:** trecho de CSS, token ou ajuste pronto para aplicar.
4. **Nota de Fronteira (opcional):** quando existirem lacunas de HTML/ARIA fora do escopo visual, indicar verificação complementar via `web-design-guidelines`.

---

## Referências

- [Modos de Interface e Direção Estética](references/modos-e-direcao-estetica.md): especificação detalhada de `Operate`, `Read` e `Experience`, blueprint de tokens CSS e catálogo de estética genérica de IA a evitar.
- [Microdetalhes de UI e Impressão em PDF](references/microdetalhes-e-impressao.md): fórmulas de raio concêntrico, alinhamento óptico, escala tipográfica, matriz de estados, responsividade e receita `@media print`.
- [Protocolo de Auditoria UI/UX](references/protocolo-auditoria-ui.md): rubrica de severidade (`Crítico`, `Alto`, `Médio`), fronteira com `web-design-guidelines` e modelo de relatório com evidência por seletor.
