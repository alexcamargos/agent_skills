---
name: humanizer
description: >-
  Transforma textos gerados por inteligencia artificial em prosa autentica e
  naturalmente humana, sem alterar dados, fatos ou intencoes. Consolida os sinais
  de escrita de IA catalogados pela Wikipedia e o framework de nove alavancas
  fundamentado na literatura academica de deteccao e linguistica computacional.
  Agnostico de modelo, framework ou harness de execucao.
---

# Humanizer: AI-to-Human Text Refiner

A skill **Humanizer** reescreve textos gerados por modelos de linguagem para que soem como se tivessem sido redigidos por uma pessoa, preservando 100% da integridade factual, dos dados numéricos, das citações e dos objetivos originais do texto.

Esta implementação consolida e sintetiza as melhores práticas de referências consagradas:
- O catálogo de padrões e heurísticas da **Wikipédia** (*Wikipedia: Signs of AI writing*).
- O framework empírico das **Nove Alavancas de Humanização** (*Nine Levers*), baseado na literatura científica de detecção e entropia textual (perplexidade e *burstiness*).
- Arquitetura **totalmente agnóstica de modelo, plataforma e harness**, funcionando em Claude Code, Codex, ChatGPT, Gemini, Cursor, OpenCode ou qualquer sistema de agentes.

---

## 🛡️ Invariantes e Regra de Ouro da Humanização

1. **Preservação Factual Estrita (Zero Hallucination / Zero Loss):**
   - Todo dado quantitativo, métrica, data, nome próprio, citação ou alegação factual do texto original deve permanecer intocado.
   - É estritamente proibido inventar novas informações, inferências ou estatísticas que não constem na fonte.
2. **Entrega Limpa (Zero Assistant Slop):**
   - Não adicione introduções (*"Aqui está o texto revisado..."*) ou encerramentos corteses (*"Espero que tenha gostado!"*).
   - Entregue diretamente a versão humanizada e, quando solicitado, o relatório conciso de intervenções.
3. **Respeito ao Domínio e Contexto:**
   - Adapte o vocabulário e a densidade técnica ao público-alvo pretendido (artigo científico, post para blog, documentação de engenharia ou e-mail profissional).

---

## 🧭 Workflow de Execução em Três Etapas

```mermaid
flowchart LR
    A["Texto Original de IA"] --> B["1. Diagnostico & Mapeamento de Sinais"]
    B --> C["2. Reescrita com as 9 Alavancas"]
    C --> D["3. Auditoria Reversa e Calibracao"]
    D --> E["Prosa Humanizada Final"]
```

### Etapa 1: Diagnóstico e Mapeamento de Sinais (*Scan & Tell Marking*)
Identifique no texto de entrada os vícios mais frequentes de geração por LLM:
1. **Léxico de IA:** Procure por palavras de alta previsibilidade estatística (*delve, tapestry, pivotal, beacon, foster, realm, robust, seamless, testament to*).
2. **Estruturas Mecânicas:** Localize paralelismos negativos (*"It's not just X, it's Y"*), tríades forçadas (*"rápido, seguro e flexível"*), orações gerundiais conclusivas (*"...thereby maximizing efficiency"*).
3. **Simetria Sintática:** Meça a uniformidade do tamanho das frases e parágrafos.
4. **Cautela Excessiva (Hedging):** Identifique qualificadores desnecessários (*"It is important to consider that..."*).

### Etapa 2: Reescrita com as 9 Alavancas (*Nine Levers Execution*)
Aplique ativamente os nove princípios para reestruturar a cadência e o estilo:

1. **Injeção de Perplexidade no Nível da Palavra:** Troque termos corporativos genéricos por vocábulos contextuais, vivos e idiomáticos.
2. **Modulação de Burstiness:** Alterne deliberadamente frases curtas, médias e longas, quebrando a cadência metronômica de IA.
3. **Cirurgia de Hedging:** Remova ressalvas óbvias e adote frases declarativas diretas.
4. **Achatamento Estrutural:** Desmonte listas em tópicos desnecessárias e parágrafos formulaicos.
5. **Inserção de Especificidade:** Traga os substantivos e dados concretos para o sujeito das orações.
6. **Calibração de Tom:** Remova a solenidade excessiva ou a cortesia corporativa de chatbot; assuma uma postura direta e competente.
7. **Transições Naturais:** Elimine conectivos escolares (*"Furthermore,"*, *"Moreover,"*, *"Em conclusão"*) conectando as ideias pelo próprio fluxo de raciocínio.
8. **Normalização de Pontuação:** Reduza travessões (*em-dashes*) e dois-pontos ao mínimo necessário. Prefira pontos finais e vírgulas naturais.
9. **Remoção de Resíduos de RLHF:** Elimine saudações, desculpas, resumos didáticos desnecessários ou recaps vazios.

### Etapa 3: Auditoria Reversa e Calibração de Voz (*Audit & Verification*)
- **Checagem de Fatos:** Faça um confronto cruzado com o texto de entrada. Cada número e afirmação continua idêntico?
- **Leitura em Voz Alta (Cadência):** O texto soa natural ao ser falado? Há tropeços sintáticos ou repetição mecânica de conectivos?
- **Calibração por Amostra Pessoal (Personal Voice Override):** Se o usuário forneceu um texto de exemplo de sua autoria, alinhe a extensão média de frase, a informalidade e a pontuação ao estilo demonstrado.

---

## 📑 Tabela Rápida de Substituição de Vícios (Wikipedia Signs)

| Vício de Escrita de IA | Sintoma Típico | Correção Recomendada |
| :--- | :--- | :--- |
| **Inflação de Relevância** | *"Serves as a testament to the transformative power..."* | Vá direto ao fato mensurável ou corte o floreio emotivo. |
| **Falso Contraste Binário** | *"It is not merely a tool, but an indispensable catalyst..."* | *"It automates manual data pipelines."* |
| **Tríade Compulsiva** | *"Offering scalable, secure, and intuitive solutions."* | Foque no diferencial mais marcante ou use 1 ou 2 termos diretos. |
| **Cláusula de Fechamento Vazia** | *"...thereby ensuring sustainable growth and continuous alignment."* | Remova a oração inteira ou substitua por métrica real. |
| **Evitação de Cópula** | *"The framework functions as an engine designed to..."* | *"The framework calculates..."* / *"The framework is..."* |
| **Fechamento 'Fake Deep'** | *"As technology advances, only time will tell how..."* | Termine no último fato substancial da argumentação. |

---

## 🎯 Exemplos Práticos de Transformação

### Exemplo 1: Texto Corporativo / Produto

> **Antes (Gerado por IA):**  
> *"In today's fast-paced digital landscape, data security serves as a pivotal cornerstone for modern enterprises. It's not just about protecting information; it's about fostering trust, driving resilience, and empowering sustainable growth. By deploying robust encryption protocols, organizations can effectively navigate complex threats, thereby ensuring seamless compliance and peace of mind."*

> **Depois (Humanizado):**  
> *"Modern security is straightforward: protect your data or lose your customers. Encryption stops breaches before they become regulatory fines, and reliable backups keep the business running when a server fails. You don't need buzzwords to see that downtime costs money."*

---

### Exemplo 2: Resumo Analítico / Relatório de Dados

> **Antes (Gerado por IA):**  
> *"Furthermore, it is important to note that customer churn rates exhibited a marked increase of 14% during Q3. This trend serves as a clear indication of potential friction points within the onboarding funnel, underscoring the urgent need for cross-functional collaboration to optimize user retention."*

> **Depois (Humanizado):**  
> *"Customer churn climbed 14% in Q3. The drop-off concentrates in the second week after signup, pointing to friction in the onboarding flow rather than product pricing. Engineering and customer support need to prioritize that drop-off before next month's cohort begins."*

---

## 📚 Documentação e Referências Aprofundadas

Para consultar os catálogos completos e fundamentos de pesquisa:
- [Catálogo de Sinais da Wikipédia](references/wikipedia_signs_catalog.md)
- [Framework Completo das Nove Alavancas](references/nine_levers_framework.md)
