# Microdetalhes de UI e Impressão em PDF

Referência técnica de acabamento fino para criação e auditoria de interfaces web: tipografia, contraste, espaçamento, raios concêntricos, alinhamento óptico, estados interativos, responsividade e exportação limpa em PDF.

## Sumário

- [1. Hierarquia Tipográfica e Legibilidade](#1-hierarquia-tipográfica-e-legibilidade)
- [2. Contraste e Camadas de Superfície](#2-contraste-e-camadas-de-superfície)
- [3. Espaçamento Consistente e Proximidade](#3-espaçamento-consistente-e-proximidade)
- [4. Raio Concêntrico](#4-raio-concêntrico)
- [5. Alinhamento Óptico](#5-alinhamento-óptico)
- [6. Matriz de Estados Interativos e Movimento](#6-matriz-de-estados-interativos-e-movimento)
- [7. Responsividade Fluida](#7-responsividade-fluida)
- [8. Exportação e Impressão Limpa em PDF](#8-exportação-e-impressão-limpa-em-pdf)

---

## 1. Hierarquia Tipográfica e Legibilidade

- **Entrelinha inversamente proporcional ao tamanho:**
  - Display e H1 (`>= 32px`): `line-height` entre `1.08` e `1.2`, `letter-spacing` levemente negativo (`-0.02em` a `-0.03em`).
  - Subtítulos H2/H3 (`20px` a `28px`): `line-height` entre `1.2` e `1.35`.
  - Corpo de texto (`14px` a `18px`): `line-height` entre `1.5` (Operate) e `1.7` (Read).
  - Rótulos em caixa alta (`11px` a `12px`, `text-transform: uppercase`): `letter-spacing` positivo (`0.06em` a `0.09em`).
- **Quebra equilibrada:** use `text-wrap: balance` em títulos curtos (evita palavra órfã na última linha) e `text-wrap: pretty` em parágrafos de destaque.
- **Alinhamento numérico:** aplique `font-variant-numeric: tabular-nums` em tabelas, indicadores KPI, preços, datas em colunas e cronômetros para impedir saltos horizontais e facilitar comparação vertical.
- **Medida de linha:** restrinja parágrafos longos a `60ch–72ch` (`max-width: 68ch`).

---

## 2. Contraste e Camadas de Superfície

- **Piso mínimo de contraste (WCAG AA):**
  - Texto normal (`< 18pt` / `24px` normal ou `< 14pt` / `~18.66px` negrito): mínimo `4.5:1`.
  - Texto grande (`>= 18pt` / `24px` normal ou `>= 14pt` / `~18.66px` negrito): mínimo `3:1`.
  - Bordas de inputs, ícones funcionais e anéis de foco: mínimo `3:1` contra o fundo adjacente.
- **Hierarquia por superfície:** prefira degraus sutis de luminosidade entre canvas, card e superfície aninhada com borda `1px solid var(--border-subtle)`. Em tema escuro, superfícies mais próximas do usuário ficam ligeiramente mais claras, nunca mais escuras.
- **Texto sobre cor de destaque ou imagem:** valide o contraste no pior ponto do fundo; aplique scrim/overlay quando houver texto sobre mídia.

---

## 3. Espaçamento Consistente e Proximidade

- **Grade única:** derive margens, paddings e gaps de uma escala regular (`4px` ou `8px`: `4, 8, 12, 16, 24, 32, 48, 64`). Evite valores arbitrários como `13px`, `19px` ou `27px`, salvo ajuste óptico documentado.
- **Regra da proximidade (Gestalt):**
  - `espaco_interno_do_grupo <= espaco_entre_grupos`.
  - Em títulos de seção, `margin-top` deve ser claramente maior que `margin-bottom` (ex.: `margin-top: 2.5rem; margin-bottom: 0.75rem`) para ancorar o título ao conteúdo que ele introduz, e não à seção anterior.
- **Ritmo vertical previsível:** use `gap` em Flex/Grid em vez de combinar `margin-bottom` heterogêneos em filhos.

---

## 4. Raio Concêntrico

Quando um componente arredondado envolve outro elemento arredondado (por exemplo, um card envolvendo uma imagem, um banner interno ou um botão encostado na margem), raios idênticos criam cantos visualmente desalinhados porque a espessura da margem varia na diagonal.

**Fórmula prática:**

```text
raio_externo = raio_interno + padding
```

Ou, ao partir do container externo:

```css
.card {
  --card-padding: 12px;
  --card-radius: 20px;
  padding: var(--card-padding);
  border-radius: var(--card-radius);
}

.card-inner {
  border-radius: calc(var(--card-radius) - var(--card-padding)); /* 8px */
}
```

- Se `raio_externo - padding <= 0`, use `border-radius: 0` ou reduza o padding/aumente o raio externo de forma proporcional.
- Evite misturar cantos retos (`0px`), semi-arredondados (`8px`) e pílulas exageradas (`24px`) sem critério dentro da mesma família de componentes.

---

## 5. Alinhamento Óptico

Alinhar apenas caixas geométricas (`bounding box`) costuma deixar elementos visualmente tortos ao olho humano:

- **Ícones ao lado de texto:** centralize com `display: inline-flex; align-items: center; gap: 0.5rem`, usando ícones com `flex-shrink: 0` e ajuste fino (`translateY` de `0.5px` a `1px` se a métrica da fonte deslocar a altura-x).
- **Botões com ícone de um lado:** reduza ligeiramente o padding do lado do ícone (ex.: `padding-inline: 12px 16px` quando o ícone está à esquerda) para equilibrar o peso visual.
- **Ícones assimétricos (ex.: triângulo de play):** desloque o glifo `1px` a `2px` na direção da ponta para centralizar seu centro de massa óptico dentro de círculos ou quadrados.
- **Títulos display grandes à esquerda:** glifos largos (`T`, `W`, `V`, `O`) criam um pequeno recuo óptico; quando alinhados a uma coluna de corpo ou linha divisória, considere `margin-inline-start: -0.04em` em tamanhos acima de `40px`.
- **Bordas ópticas em cards com listas:** alinhe o texto do cabeçalho ao texto dos itens, não à barra de rolagem ou a ícones decorativos desalinhados.

---

## 6. Matriz de Estados Interativos e Movimento

Todo controle interativo (`a`, `button`, `input`, `select`, `summary`, card clicável) deve cobrir explicitamente:

| Estado | Requisito mínimo |
| :--- | :--- |
| **Default** | Aparência reconhecível como acionável (affordance clara) |
| **Hover** | Mudança sutil de superfície, borda ou texto (`150ms–200ms`); evitar saltos de layout |
| **Focus-visible** | Anel visível de alto contraste (`outline: 2px solid var(--accent-primary); outline-offset: 2px`), nunca remover sem substituto equivalente |
| **Active / Pressed** | Resposta tátil sutil (escurecimento leve ou `transform: translateY(1px)` quando não causar reflow) |
| **Disabled** | Contraste claramente reduzido, `cursor: not-allowed`, sem resposta de hover enganosa |
| **Loading / Empty / Error** | Feedback informativo real (estado vazio com próxima ação, erro junto ao campo/contexto, skeleton ou indicador discreto sem bloquear layout) |

**Respeito à redução de movimento:**

```css
@media (prefers-reduced-motion: reduce) {
  *,
  *::before,
  *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}
```

---

## 7. Responsividade Fluida

- **Zero overflow horizontal:** teste larguras de `320px`, `375px`, `768px`, `1024px` e `1440px`. Proteja imagens e mídias com `max-width: 100%; height: auto;` e tabelas largas com container `overflow-x: auto`.
- **Tipografia e grade fluidas:** use `clamp(min, preferido, max)` para títulos e `grid-template-columns: repeat(auto-fit, minmax(min(100%, 260px), 1fr))` para evitar media queries frágeis.
- **Alvos de toque:** mantenha botões, links de navegação e controles de filtro com área útil mínima de `44px x 44px` em viewports móveis (`@media (pointer: coarse)`).
- **Ordem de leitura em empilhamento:** garanta que, ao colapsar de múltiplas colunas para uma coluna, resumo e ação principal permaneçam no topo.

---

## 8. Exportação e Impressão Limpa em PDF

Obrigatório ao criar ou auditar currículos web, portfólios imprimíveis, relatórios analíticos e documentação destinada à exportação via navegador (`Ctrl+P` / Print to PDF).

```css
@page {
  size: A4 portrait;
  margin: 14mm 15mm;
}

@media print {
  :root {
    --surface-canvas: #ffffff;
    --surface-elevated: #ffffff;
    --text-primary: #111111;
    --text-secondary: #374151;
    --border-subtle: #d1d5db;
  }

  body {
    background: #ffffff;
    color: #111111;
    font-size: 10.5pt;
    line-height: 1.45;
  }

  /* Ocultar chrome interativo que não pertence ao PDF */
  nav,
  .no-print,
  .theme-toggle,
  .print-button,
  .site-footer-nav {
    display: none !important;
  }

  /* Remover sombras e fundos caros de tinta */
  * {
    box-shadow: none !important;
    text-shadow: none !important;
  }

  /* Proteção contra quebras ruins */
  h1,
  h2,
  h3 {
    break-after: avoid;
    page-break-after: avoid;
  }

  .experience-item,
  .project-card,
  figure,
  table,
  blockquote {
    break-inside: avoid;
    page-break-inside: avoid;
  }

  /* Preservar cores semânticas essenciais apenas onde necessário */
  .status-badge,
  .accent-bar {
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }
}
```

### Checklist específico de PDF / Impressão
1. **Nenhum corte no meio de blocos:** experiência profissional, card de projeto, tabela pequena ou figura não parte ao meio entre páginas (`break-inside: avoid`).
2. **Nenhum título órfão no rodapé da página:** `break-after: avoid` em todos os cabeçalhos.
3. **Links úteis no papel:** para currículos e relatórios, exiba URLs curtas limpas (ex.: `github.com/usuario`) ou use `a[href^="http"]::after` com seleção criteriosa apenas onde o destino importa fora da tela.
4. **Tema escuro neutralizado:** mesmo que o usuário esteja com dark mode ativo na tela, `@media print` força fundo branco e texto escuro de alto contraste.
5. **Margens e escala previsíveis:** defina `@page { size: A4; margin: ... }` e evite larguras fixas em pixels maiores que a área imprimível (~`180mm`).
