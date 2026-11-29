# Protocolo de Auditoria UI/UX

Rubrica operacional para executar o Fluxo 2 (Auditoria UI/UX) sobre arquivos reais de interface, classificar severidades, delimitar a fronteira com `web-design-guidelines` e redigir achados acionáveis.

## Sumário

- [1. Premissas de Evidência](#1-premissas-de-evidência)
- [2. Fronteira com web-design-guidelines](#2-fronteira-com-web-design-guidelines)
- [3. Rubrica de Severidade (Crítico, Alto, Médio)](#3-rubrica-de-severidade-crítico-alto-médio)
- [4. Dimensões de Inspeção](#4-dimensões-de-inspeção)
- [5. Modelo de Relatório de Auditoria](#5-modelo-de-relatório-de-auditoria)

---

## 1. Premissas de Evidência

1. **Somente arquivos reais:** inspecione diretamente os arquivos de marcação, estilo, tokens e componentes do projeto alvo. Não emita diagnósticos hipotéticos sobre seletores não lidos.
2. **Rastreabilidade exata:** todo achado deve citar `caminho/relativo:linha` (ou intervalo de linhas) e o seletor CSS, token ou componente concreto onde o problema ocorre.
3. **Agrupamento por causa-raiz:** se 12 cards compartilham a mesma classe `.card` sem raio concêntrico ou sem contraste, reporte um único achado consolidado na causa-raiz com todas as ocorrências relevantes.
4. **Calibragem pelo modo:** avalie `Operate`, `Read` e `Experience` pelos critérios do respectivo modo; não penalize uma ferramenta operacional por ser densa nem um portfólio por usar espaço negativo generoso.

---

## 2. Fronteira com web-design-guidelines

`web-ui-craft` e `web-design-guidelines` atuam em camadas complementares sem sobreposição desnecessária:

| Eixo | Responsabilidade de `web-design-guidelines` | Responsabilidade de `web-ui-craft` |
| :--- | :--- | :--- |
| **HTML e ARIA** | Semântica de landmarks, `aria-*`, associação `<label>`/`id`, `alt`, hierarquia de headings para leitores de tela | Não duplicar; apenas sinalizar em nota final se houver bloqueio evidente |
| **Direção visual e identidade** | Fora de escopo | Modo de interface (`Operate`/`Read`/`Experience`), direção estética, combate à estética genérica de IA |
| **Tipografia e contraste** | Verificações básicas de conformidade web | Escala tipográfica, medida `ch`, `tabular-nums`, ritmo vertical, contraste de texto/superfícies/bordas |
| **Geometria e acabamento** | Fora de escopo detalhado | Escala de espaçamento, proximidade, raio concêntrico, alinhamento óptico |
| **Interação visual** | Mecânica de foco por teclado e comportamento padrão de controles | Matriz completa de estados visuais (`hover`, `focus-visible`, `active`, `disabled`, vazio, erro, loading) e motion sóbrio |
| **Responsividade e PDF** | Responsividade básica de página | Fluidez de grade/tipografia, zero overflow em `320px–1440px+`, alvos de toque e `@media print` / `@page` |

---

## 3. Rubrica de Severidade (Crítico, Alto, Médio)

| Nível | Critério objetivo | Exemplos típicos |
| :--- | :--- | :--- |
| **Crítico** | Impede uso, leitura, interação ou exportação essencial em dispositivos reais | Overflow horizontal que corta conteúdo ou botões no mobile; texto ilegível (contraste muito abaixo de `3:1`); remoção de foco (`outline: none`) sem alternativa visível; `@media print` quebrado que gera PDF em branco, fundo escuro ilegível ou corta blocos centrais em currículo/relatório |
| **Alto** | Degrada fortemente escaneabilidade, hierarquia, consistência ou confiança visual | Ausência de hierarquia clara entre ação primária e secundária; contraste insuficiente (`< 4.5:1`) em texto de corpo ou metadados importantes; ausência de estados `hover`/`disabled`/`error`; estética genérica de IA que descaracteriza a proposta da interface; alvos de toque menores que `44px` em navegação mobile |
| **Médio** | Prejudica acabamento fino, polimento ou manutenibilidade sem bloquear tarefas | Raios não concêntricos em cards aninhados; desalinhamento óptico entre ícone e texto; valores de espaçamento inconsistentes (`magic numbers`) fora dos tokens; falta de `tabular-nums` em colunas numéricas; falta de `prefers-reduced-motion` em animações secundárias |

---

## 4. Dimensões de Inspeção

Percorra o código real nesta ordem durante o Fluxo 2:

1. **Tokens e tema (`:root`, variáveis CSS, config Tailwind/SCSS):** há tokens semânticos ou cores/espaçamentos espalhados em valores literais?
2. **Hierarquia e modo:** a primeira dobra e o fluxo visual refletem o modo (`Operate`, `Read`, `Experience`) sem ruído decorativo?
3. **Tipografia:** família coerente, escala entre níveis, `line-height`, `max-width` em `ch` para textos longos, `tabular-nums` em dados?
4. **Contraste e superfícies:** contraste válido em tema claro/escuro e separação limpa entre camadas?
5. **Geometria e microdetalhes:** escala espacial regular, proximidade de títulos, `raio_externo = raio_interno + padding`, alinhamento óptico?
6. **Estados interativos e movimento:** `hover`, `focus-visible`, `active`, `disabled`, `loading`, `empty`, `error` e `prefers-reduced-motion`?
7. **Responsividade:** comportamento em `320px–1440px+`, mídia fluida, tabelas com container rolável, alvos de toque?
8. **Impressão e PDF:** se o artefato for currículo, portfólio imprimível, relatório ou documentação, existe `@media print` e `@page` funcional?

---

## 5. Modelo de Relatório de Auditoria

Use a estrutura abaixo ao entregar o diagnóstico no Fluxo 2:

```markdown
## Contexto Auditado
- **Modo identificado:** Experience (currículo web com exportação em PDF)
- **Arquivos inspecionados:** `index.html`, `styles/tokens.css`, `styles/main.css`, `styles/print.css`

## Resumo Executivo
- **Crítico:** 1 | **Alto:** 2 | **Médio:** 2
- **Prioridades imediatas:** corrigir quebra de página no PDF, elevar contraste do texto secundário e unificar raios concêntricos nos cards de projetos.

### Crítico

#### 1. Blocos de experiência quebram no meio ao exportar PDF
- **Evidência:** `styles/print.css:18-29` (`.timeline-item`)
- **Diagnóstico:** A folha de impressão oculta a barra lateral, mas não protege blocos de experiência nem títulos contra quebra de página, partindo cargo e descrições entre páginas A4.
- **Correção concreta:**
  ```css
  @media print {
    h2, h3 {
      break-after: avoid;
      page-break-after: avoid;
    }
    .timeline-item {
      break-inside: avoid;
      page-break-inside: avoid;
    }
  }
  ```

### Alto

#### 2. Contraste insuficiente em datas e metadados secundários
- **Evidência:** `styles/tokens.css:11` (`--text-muted: #9ca3af` sobre `--surface-canvas: #f8f7f4`)
- **Diagnóstico:** A combinação gera contraste aproximado de `2.4:1`, abaixo do piso `4.5:1` para texto de `13px`, dificultando leitura em telas de baixo brilho.
- **Correção concreta:**
  ```css
  :root {
    --text-muted: #52525b; /* contraste > 7:1 sobre #f8f7f4 */
  }
  ```

### Médio

#### 3. Raio não concêntrico em cards de projeto com miniatura interna
- **Evidência:** `styles/main.css:142-154` (`.project-card` e `.project-card img`)
- **Diagnóstico:** Ambos usam `border-radius: 16px` com `padding: 12px`, criando folga visual irregular nos cantos.
- **Correção concreta:**
  ```css
  .project-card {
    --card-pad: 12px;
    --card-radius: 18px;
    padding: var(--card-pad);
    border-radius: var(--card-radius);
  }
  .project-card img {
    border-radius: calc(var(--card-radius) - var(--card-pad));
  }
  ```

## Nota de Fronteira
- Caso precise validar landmarks HTML, ordem de tabulação completa e atributos ARIA em formulários, execute a auditoria complementar com `web-design-guidelines`.
```
