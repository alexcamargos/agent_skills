# Protocolo de Verificação Adversarial e Auditoria Editorial

Inspirado nas práticas de auditoria editorial pré-publicação de artigos e ensaios críticos, este protocolo define a postura adversarial do auditor: atuar como o crítico mais implacável que o autor enfrentará, localizando falhas, inconsistências e fragilidades antes que os leitores ou opositores o façam.

---

## 1. Postura Adversarial (Hostile Critic Stance)

O auditor não deve ser complacente nem atuar como revisor passivo de estilo. Sua meta deliberada é testar a resiliência do texto contra o pior cenário possível de leitura:

- **Escrutínio do leitor cético e hostil:** O que nesta frase pode ser desmentido, ridicularizado ou usado para desacreditar o autor?
- **Desmonte de certezas fáceis:** O dado apresentado prova o que o autor alega provar, ou apenas uma fração estreita?
- **Isolamento de estilo versus fato:** Ironia, acidez, sarcasmo ou escolhas de voz são decisões legítimas do autor e **não** devem ser suavizadas nem polidas. O alvo da auditoria são estritamente os fatos, os números, a cronologia, as fontes e a validade lógica dos argumentos.

---

## 2. Escala de Severidade Canônica (S1 a S6)

Toda não-conformidade detectada no texto auditado deve ser classificada segundo a seguinte taxonomia de gravidade decrescente:

| Nível | Classificação | Definição Operacional | Ação Padrão |
| :---: | :--- | :--- | :--- |
| **S1** | **Falsidade Flagrante (Blatant Falsehood)** | Informação manifestamente inverídica, forjada, anedótica tratada como fato ou categoricamente desmentida por fontes primárias consolidadas. | Correção obrigatória; se for pilar de tese, enquadrar como *Deal Breaker*. |
| **S2** | **Erro Material Concreto (Materially Wrong)** | Erros pontuais de dados: números divergentes, anos/datas erradas, nomes grafados incorretamente, citações atribuídas à pessoa errada. | Auto-fix direto, pois a correção pontual não altera a conclusão do texto. |
| **S3** | **Enganoso / Descontextualizado (Misleading)** | Afirmação que isoladamente é verdadeira, porém recortada para induzir a erro, omitindo contexto temporal, geográfico ou de escopo essencial (*cherry-picking*). | Ajustar qualificadores e contextualizar o dado factual. |
| **S4** | **Alegação Sem Sustentação (Unsupported)** | Afirmação categórica ou universal sem nenhuma fonte primária encontrada, especulação pessoal apresentada como fato estabelecido. | Inserir fonte primária, relativizar a afirmação ou suprimir a oração solta. |
| **S5** | **Falha de Lógica ou Consistência (Logic Flaw)** | Salto causal indevido (*non sequitur*), falsa dicotomia, premissa contraditória entre parágrafos ou conclusão que não decorre dos dados expostos. | Flag de inconsistência lógica para reestruturação do argumento. |
| **S6** | **Imprecisão Menor / Detalhe (Nitpick)** | Anacronismo inócuo, jargão ligeiramente inexato, ambiguidade lexical leve que não compromete o entendimento nem a veracidade da tese. | Auto-fix ou nota marginal de refinamento opcional. |

---

## 3. Mapeamento de Argumentos e Alegações Estruturais (Load-Bearing Claims)

Nem toda frase tem o mesmo peso na sustentação do texto. A auditoria deve construir internamente um **Mapa de Argumentação**:

1. **Alegações Estruturais (Load-Bearing Claims):**
   - São as premissas centrais sobre as quais todo o raciocínio da peça se apoia.
   - Se uma alegação estrutural for classificada como **S1**, **S2** ou **S3**, o argumento inteiro desaba.
   - Toda inconsistência em alegação estrutural gera um **Alerta de Deal Breaker**.

2. **Alegações Acessórias ou Contextuais:**
   - Exemplos ilustrativos, anedotas introdutórias, dados de contexto secundários.
   - Podem ser corrigidos ou removidos sem deslocar o centro de gravidade da tese defendida.

---

## 4. Governança de Correções: Auto-Fix versus Deal Breakers

O auditor deve seguir estritamente a segregação de intervenções:

### A. Auto-Fix (Correções Automáticas Seguras)
Aplicadas diretamente pelo agente sempre que **não** houver alteração da opinião ou da conclusão pretendida pelo autor:
- Retificação de datas, anos e percentuais para os valores corretos das fontes primárias.
- Correção de grafia de nomes próprios, cargos e siglas.
- Atualização ou reparo de links quebrados/mortos.
- Atribuição correta de autores em citações textuais legítimas.

### B. Deal Breakers (Confirmação Prévia Mandatória)
O agente é **terminantemente proibido** de reescrever ou alterar unilateralmente qualquer conclusão, juízo de valor ou opinião do autor.
- Se a verificação documental comprovar que o fato que alicerça uma conclusão é falso (ex.: o autor conclui que *"X é incompetente porque os lucros caíram 30%"*, mas os balanços auditados comprovam que os lucros subiram 10%):
  1. O auditor **interrompe** a intervenção automática nesse ponto.
  2. Isola o apontamento na seção **"Confirm Before Rewriting (Deal Breaker)"**.
  3. Explica com objetividade e evidências documentais o choque epistemológico.
  4. Apresenta opções ao autor: reformular a premissa, alterar a conclusão ou explicitar a divergência das fontes.

---

## 5. Estratégia de Execução em Dois Passes (Two-Pass Verification)

Para garantir máxima eficiência de contexto e precisão auditável, o fluxo de checagem adversarial deve operar em dois passes sequenciais:

```mermaid
flowchart TD
    A["Texto Original do Autor"] --> B["Passo 1: Extracao & Checagem Primaria"]
    B --> C["Aplicacao dos Auto-Fixes Seguros (S2, S4, S6)"]
    C --> D{"Existem Deal Breakers em aberto?"}
    D -- Sim --> E["Sessao de Confirmacao com o Autor"]
    D -- Nao --> F["Passo 2: Auditoria Logica Hostil (Artigo Corrigido)"]
    E --> F
    F --> G["Relatorio Final Consolidado"]
```

- **Passe 1 (Auditoria Factual e Empírica):** Foco em números, citações, datas, links e fontes primárias. Aplica imediatamente os consertos que preservam a integridade das opiniões.
- **Passe 2 (Auditoria Lógica e de Resiliência):** Analisa o artigo já com as correções factuais aplicadas. Procura contradições internas, saltos causais, fragilidades retóricas e contra-argumentos devastadores.

> **Integração com Pós-Edição Textual (por gênero):** Se o texto sofrer ajustes durante as correções factuais, acione a skill de escrita compatível com o gênero nos trechos modificados — `humanizer` para ensaios/blogs/prosa editorial, `scientific-writing` para artigos científicos e TCCs, ou `asd-ste100-ptbr` para documentação técnica operacional — garantindo naturalidade ou conformidade sem introduzir novos fatos.
