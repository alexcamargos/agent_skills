# Metodologia Acadêmica e Jornalística de Verificação Factual

Este documento estabelece os fundamentos epistemológicos, metodológicos e de avaliação de fontes adotados pela skill `fact-check`, sintetizando as práticas do jornalismo investigativo profissional e os critérios de validação da literatura científica.

---

## 1. Hierarquia Canônica de Fontes (Source Tiers 1-8)

Toda evidência documental deve ser categorizada conforme seu nível de confiabilidade estrutural, método de revisão por pares e integridade editorial:

| Nível (Tier) | Categoria de Fonte | Descrição e Critérios de Confiabilidade | Peso Base ($S$) |
| :---: | :--- | :--- | :---: |
| **Tier 1** | **Agências Certificadas de Fact-Checking** | Organizações signatárias do Código de Princípios da International Fact-Checking Network (IFCN) (ex.: *Aos Fatos, Lupa, PolitiFact, Snopes, FactCheck.org, Reuters Fact Check, AP Fact Check*). Foco estrito em histórico da alegação e desmistificação. | 0.95 |
| **Tier 2** | **Bases Oficiais e Dados Governamentais** | Órgãos de estatística, bancos centrais, agências reguladoras e entidades multilaterais (ex.: *IBGE, DataSUS, IPEA, Banco Central, CDC, WHO/OMS, Banco Mundial, OCDE, Eurostat, SEC*). Dados brutos, censos e relatórios auditados. | 0.95 |
| **Tier 3** | **Grandes Agências Noticiosas e Imprensa de Referência** | Agências de notícias globais com checagem rigorosa (*Reuters, Associated Press, AFP, Bloomberg*) e jornais de referência com conselho editorial independente (*BBC, Financial Times, The Guardian, The New York Times, The Wall Street Journal, Folha, Estadão*). | 0.90 |
| **Tier 4** | **Ciência Revisada por Pares (Peer-Reviewed)** | Artigos publicados em periódicos indexados (ex.: *Nature, Science, The Lancet, NEJM, JAMA, IEEE, Cell*) ou meta-análises e revisões sistemáticas (*Cochrane Library*). | 1.00 |
| **Tier 5** | **Institutos de Pesquisa e Sociedades Científicas** | Think tanks consolidados, academias nacionais de ciências, relatórios institucionais (*RAND Corporation, Brookings Institution, Fiocruz, Embrapa*). | 0.80 |
| **Tier 6** | **Mídia Geral com Padrões Editoriais Claros** | Publicações comerciais, portais de notícias de médio porte com expediente e política de correção pública visível. | 0.65 |
| **Tier 7** | **Blogs Especializados, Plataformas e Redes Sociais** | Posts de especialistas em canais próprios, newsletters substanciais ou discussões técnicas abertas. Usado apenas como suporte investigativo ou contextualização de rumores. | 0.40 |
| **Tier 8** | **Fontes Anônimas, Mídia Opaca e Conteúdo Viral** | Perfis não verificados, agregadores automáticos, fóruns abertos, páginas sem expediente ou portais que simulam veículos legítimos. Nível baixíssimo de confiabilidade; inadmissível para verificação isolada. | 0.15 |

---

## 2. Leitura Lateral (Lateral Reading Protocol)

Em vez de permanecer na página analisando seu design ou afirmações ("leitura vertical"), o auditor de fatos deve praticar a **Leitura Lateral**:

1. **Sair da aba/página:** Não confie em abas "Quem Somos", certificados auto-declarados ou selos estéticos no próprio site.
2. **Consultar o que terceiros independentes afirmam:** Realize pesquisas cruzadas em fontes neutras sobre a reputação do portal, autoria e proprietário real do domínio.
3. **Rastrear financiamento e conflitos de interesse:** Identifique quem mantém financeiramente a organização e quais incentivos econômicos ou políticos existem.
4. **Verificação de autoria real:** Busque as credenciais reais do autor assinado no Google Acadêmico, Lattes, ORCID ou LinkedIn.
5. **Busca reversa de alegações:** Pesquise a alegação exata entre aspas combinada com palavras-chave de escrutínio (`"alegação exata" checagem OR verificação OR estudo`).

---

## 3. Teste CRAAP (Avaliação Crítica de Fontes)

Cada fonte de suporte deve ser submetida aos 5 critérios CRAAP:

- **C - Currency (Atualidade):** A data da publicação é recente o suficiente para o tema? Estatísticas econômicas, dados médicos e cenários geopolíticos mudam rapidamente; verifique se há atualizações posteriores que contradigam o estudo.
- **R - Relevance (Relevância):** A fonte responde diretamente à afirmação ou apenas tangencia o tema?
- **A - Authority (Autoridade):** Quem é o autor ou instituição? O autor possui formação e histórico relevante na disciplina específica?
- **A - Accuracy (Exatidão):** Os dados e conclusões são sustentados por referências verificáveis, experimentos reprodutíveis ou metodologia transparente?
- **P - Purpose (Propósito):** A intenção do texto é informar com rigor, persuadir, vender um produto, atrair tráfego por sensacionalismo ou mobilizar ideologicamente?

---

## 4. Ledger de Evidências (Evidence Ledger)

Para cada alegação substancial examinada, deve ser mantido um registro padronizado contendo:

```json
{
  "id": "S01",
  "name": "IBGE - Pesquisa Nacional por Amostra de Domicílios Contínua (PNAD)",
  "url": "https://www.ibge.gov.br/estatisticas/sociais/trabalho/...",
  "tier": "Tier 2: Dados Oficiais e Estatísticas Governamentais",
  "accessed_date": "2026-10-31",
  "independence": "Independent (Fonte Primária Oficial)",
  "contribution": "Apresenta a taxa de desocupação do 3º trimestre, refutando o valor citado.",
  "access_status": "Full Access"
}
```

> **Atenção:** Vários portais reproduzindo a mesma nota de assessoria de imprensa ou o mesmo tweet **não** configuram fontes independentes. A contagem de independência deve ser balizada pela origem primária da evidência.

---

## 5. Fórmula Ponderada de Pontuação de Credibilidade

A CLI distingue duas métricas complementares:

1. **Qualidade das Fontes da Auditoria (`evidence_quality_score`):** mede a robustez do dossiê de fontes consultadas (Tiers, metodologia `M`, atualidade `R` e corroboração independente `C`):

$$\text{Evidence Quality} = (S \times 0.40) + (M \times 0.30) + (R \times 0.15) + (C \times 0.15)$$

Onde:
- **$S$ (Source Credibility - 40%):** Peso intrínseco do nível da fonte na hierarquia (Tiers 1 a 8).
- **$M$ (Methodology & Rigor - 30%):** Clareza amostral, transparência de premissas, reprodutibilidade e presença de revisão por pares (`methodology_score` no payload).
- **$R$ (Recency & Temporal Alignment - 15%):** Adequação cronológica da evidência em relação ao momento da alegação auditada (`recency_score` no payload).
- **$C$ (Cross-Corroboration & Independence - 15%):** Confirmação convergente por múltiplas entidades desvinculadas entre si (fontes marcadas como dependentes/derivadas não inflam a corroboração).

2. **Credibilidade Factual do Conteúdo (`credibility_score`):** quando o relatório possui alegações verificáveis (`TRUE`, `PARTIALLY_TRUE`, `FALSE`), escala `evidence_quality_score` pela proporção de veracidade factual observada (penalizando deal breakers e falsidades `S1`). Assim, um texto refutado por fontes de alta autoridade apresenta alta qualidade de auditoria e baixa credibilidade factual do conteúdo.

### Calibração do Nível de Confiança
- **Alta Confiança (HIGH: 0.85 – 1.00):** Fontes primárias de Tier 1 a 4 convergentes, consenso científico ou estatísticas oficiais consolidadas.
- **Média Confiança (MEDIUM: 0.60 – 0.84):** Fontes secundárias confiáveis, reportagens com apuração sólida porém sem acesso aos dados primários, ou estudo único sem replicação direta.
- **Baixa Confiança (LOW: 0.00 – 0.59):** Evidências circunstanciais, relatos anedóticos, fontes de Tier 7/8 ou ausência de dados empíricos robustos.

---

## 6. Categorias Canônicas de Veredito

1. **TRUE (Verdadeiro):** A alegação é factual, exata e integralmente sustentada por fontes primárias confiáveis, sem contradições relevantes de contexto.
2. **FALSE (Falso):** A alegação é manifestamente incorreta, contradita de forma conclusiva por fontes de alta credibilidade, ou baseada em dados forjados.
3. **PARTIALLY TRUE (Parcialmente Verdadeiro):** O núcleo da afirmação possui respaldo factual, porém a conclusão é distorcida por omissão de contexto crucial, desatualização, extrapolação indevida ou recorte tendencioso de dados.
4. **UNVERIFIED (Não Verificado):** As evidências públicas disponíveis são insuficientes, confusas ou inacessíveis para atestar a veracidade ou a falsidade no momento.
5. **OPINION / SUBJECTIVE (Opinião / Subjetivo):** Trata-se de juízo de valor, interpretação estética, moral ou projeção futura imensurável (não suscetível a checagem empírica direta, embora suas premissas devam ser auditadas).
