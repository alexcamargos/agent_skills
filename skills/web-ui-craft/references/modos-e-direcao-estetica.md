# Modos de Interface e Direção Estética

Guia de referência para classificar o modo de interface, estabelecer direção visual intencional antes de gerar código, estruturar tokens CSS e rejeitar clichês de estética genérica de IA.

## Sumário

- [1. Três Modos de Interface](#1-três-modos-de-interface)
- [2. Blueprint de Direção Visual Pré-Código](#2-blueprint-de-direção-visual-pré-código)
- [3. Arquitetura Mínima de Tokens CSS](#3-arquitetura-mínima-de-tokens-css)
- [4. Catálogo de Estética Genérica de IA a Evitar](#4-catálogo-de-estética-genérica-de-ia-a-evitar)

---

## 1. Três Modos de Interface

Cada categoria de produto exige uma calibragem distinta de densidade, tipografia, cor e movimento. Avaliar ou desenhar sem declarar o modo gera compromissos ruins (como um dashboard com espaçamento de landing page ou uma documentação carregada de efeitos decorativos).

### Modo Operate (Dashboards, Apps, Ferramentas Internas)

- **Objetivo do usuário:** inspecionar dados, comparar métricas, filtrar listas e executar ações repetitivas com baixa fricção.
- **Densidade e layout:** grade previsível (sidebar compacta ou barra superior fixa + área de trabalho principal), padding contido (`12px` a `20px` em cards), alta densidade informacional sem colisão visual.
- **Tipografia:** sans-serif neutra de alta legibilidade em tamanhos reduzidos (`13px` a `15px`), `font-variant-numeric: tabular-nums` obrigatório em colunas numéricas, valores monetários e timestamps.
- **Hierarquia de ações:** apenas uma ação primária destacada por contexto de tela; ações secundárias em estilo neutro/outline; ações destrutivas isoladas e com confirmação clara.
- **Cor e superfícies:** fundo neutro calmo, cards diferenciados por superfície e borda `1px` sutil; cores vivas reservadas para status semântico (ativo, alerta, erro, tendência) e foco.

### Modo Read (Documentação, Artigos, Relatórios, Guias)

- **Objetivo do usuário:** compreender texto contínuo, navegar entre seções, consultar tabelas e copiar trechos de código sem fadiga ocular.
- **Densidade e layout:** coluna principal com largura controlada (`60ch` a `72ch`), navegação lateral discreta, sumário ancorado quando o documento for longo.
- **Tipografia:** corpo confortável (`16px` a `18px`), `line-height` entre `1.6` e `1.75`, títulos com hierarquia imediata e espaço superior maior que o inferior (princípio da proximidade), blocos de código com fonte monoespaçada clara e rolagem horizontal controlada.
- **Cor e superfícies:** contraste confortável (ex.: texto `#18181b` sobre `#fcfcfb` em vez de preto puro sobre branco estourado quando adequado), callouts diferenciados por borda lateral fina e fundo suave.
- **Movimento:** praticamente nulo; transições restritas a foco, hover de links e abertura de seções recolhíveis.

### Modo Experience (Portfólios, Currículos Web, Páginas Editoriais)

- **Objetivo do usuário:** avaliar identidade, critério técnico, repertório ou narrativa de forma memorável e direta.
- **Densidade e layout:** composição deliberada (grade assimétrica, coluna editorial com notas marginais ou seção de destaque limpa), uso intencional de espaço negativo para guiar o olhar.
- **Tipografia:** contraste claro entre fonte de exibição/títulos (serifa editorial, grotesca expressiva ou geométrica com personalidade) e corpo legível; `text-wrap: balance` em títulos e `text-wrap: pretty` em parágrafos curtos.
- **Cor e superfícies:** paleta autoral enxuta (1 base, 1 superfície secundária, 1 tinta principal, 1 destaque marcante). Em currículos web e portfólios imprimíveis, prever adaptação fiel para papel/PDF.
- **Movimento:** coreografia contida (entrada sutil ou transição de estado significativa), jamais bloqueando conteúdo ou causando atraso artificial na leitura.

---

## 2. Blueprint de Direção Visual Pré-Código

Antes de gerar HTML ou CSS no Fluxo 1, formalize um resumo curto contendo cinco decisões verificáveis:

| Decisão | Pergunta orientadora | Exemplo concreto |
| :--- | :--- | :--- |
| **Modo** | A tela serve para operar, ler ou apresentar? | `Experience` (currículo web + exportação PDF A4) |
| **Conceito** | Qual referência visual guia a composição? | Editorial técnico sóbrio inspirado em tipografia suíça |
| **Tipografia** | Qual par de fontes cria hierarquia clara? | `Newsreader` (display) + `IBM Plex Sans` (corpo) + `IBM Plex Mono` (datas/tags) |
| **Paleta** | Quais papéis semânticos cada cor cumpre? | Papel `#f8f7f4`, tinta `#171717`, secundário `#52525b`, destaque `#0f5132`, borda `#e4e2dc` |
| **Antipadrões** | O que será explicitamente descartado? | Sem gradientes roxos, sem barras de "skill 90%", sem sombras difusas |

---

## 3. Arquitetura Mínima de Tokens CSS

Centralize decisões visuais em `:root` antes de estilizar componentes individuais. Isso elimina valores soltos (`magic numbers`) e simplifica tema escuro e impressão:

```css
:root {
  /* Superfícies e tinta */
  --surface-canvas: #f8f7f4;
  --surface-elevated: #ffffff;
  --surface-subtle: #f0eee9;
  --text-primary: #171717;
  --text-secondary: #404040;
  --text-muted: #5c5c63;
  --border-subtle: #e2dfd7;    /* divisores decorativos/estruturais */
  --border-strong: #c8c3b8;    /* separadores estruturais */
  --border-control: #76736b;   /* bordas de inputs e controles (>= 3:1) */

  /* Destaque e estados semânticos */
  --accent-primary: #0f5132;
  --accent-primary-hover: #0b3d26;
  --accent-on-primary: #ffffff;
  --status-success: #166534;
  --status-warning: #92400e;
  --status-danger: #991b1b;

  /* Tipografia */
  --font-display: "Fraunces", Georgia, serif;
  --font-body: "IBM Plex Sans", system-ui, -apple-system, sans-serif;
  --font-mono: "IBM Plex Mono", ui-monospace, SFMono-Regular, monospace;

  /* Escala espacial (base 4px) */
  --space-1: 0.25rem;  /* 4px */
  --space-2: 0.5rem;   /* 8px */
  --space-3: 0.75rem;  /* 12px */
  --space-4: 1rem;     /* 16px */
  --space-6: 1.5rem;   /* 24px */
  --space-8: 2rem;     /* 32px */
  --space-12: 3rem;    /* 48px */

  /* Raios concêntricos (ex.: card 16px = padding 8px + filho 8px) */
  --radius-sm: 6px;
  --radius-md: 8px;
  --radius-lg: 16px;
  --radius-pill: 9999px;

  /* Movimento */
  --duration-fast: 150ms;
  --duration-base: 200ms;
  --ease-standard: cubic-bezier(0.2, 0, 0, 1);
}
```

---

## 4. Catálogo de Estética Genérica de IA a Evitar

| Sintoma genérico | Por que enfraquece a interface | Alternativa intencional |
| :--- | :--- | :--- |
| **Gradiente roxo/índigo padrão em fundo branco ou preto** | Carimbo visual imediatamente associado a templates automáticos sem identidade | Paleta ancorada no domínio (neutros quentes ou frios + 1 destaque sóbrio com contraste real) |
| **Hero centralizado + 3 cards simétricos com ícone em círculo** | Estrutura formulaica que dilui hierarquia e ocupa espaço sem comunicar valor | Composição assimétrica, tabela de evidência, exemplo interativo ou bloco editorial direto |
| **Sombras difusas pesadas em todo container** | Polui a leitura, achata a hierarquia e falha em tema escuro e impressão | Separação por tom de superfície + borda `1px` sutil; sombra reservada a popovers e modais |
| **Excesso de badges, pills e tags coloridas** | Compete com a ação primária e transforma a tela em ruído visual | Usar texto monoespaçado discreto ou no máximo 1 indicador semântico por item |
| **Tipografia plana sem escala nem contraste de peso** | Tudo parece ter a mesma importância, atrasando a escaneabilidade | Definir escala clara entre display, seções, corpo e metadados; calibrar `line-height` e `letter-spacing` |
| **Barras de progresso arbitrárias em currículos ("Python 92%")** | Métrica inventada sem significado prático que reduz credibilidade | Listar tecnologias agrupadas por contexto de uso, projetos reais ou anos de prática comprovados |
| **Botões e cards sem estados reais de interação** | Passa impressão de protótipo estático ou quebrado | Definir `hover`, `focus-visible`, `active`, `disabled` e estados de erro/vazio |
