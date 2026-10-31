# Humanizer

<!-- AGENT_TRUST_HUB_BADGE_START -->
[![Agent Trust Hub: SAFE](https://img.shields.io/badge/Agent_Trust_Hub-SAFE-brightgreen?logo=shield)](https://ai.gendigital.com/skill-scanner)
<!-- AGENT_TRUST_HUB_BADGE_END -->

A skill **Humanizer** reescreve textos gerados por inteligência artificial para que soem naturais, autênticos e humanos, preservando com rigor absoluto todos os dados, fatos, métricas, datas e intenções do autor original.

Esta skill tem como base fundamental e referência direta a skill de base [humanizer — blader/humanizer](https://www.skills.sh/blader/humanizer/humanizer), consolidando os princípios catalogados pelo guia da Wikipédia sobre sinais de escrita por IA (*Wikipedia: Signs of AI writing*) e a literatura moderna de detecção e entropia textual.

---

## 🎯 Propósito e Princípios Inegociáveis

1. **Preservação Factual Estrita (Zero Loss, Zero Hallucination):**  
   Nenhum número, citação, alegação empírica, data ou argumento pode ser alterado, omitido ou inventado. O que muda é exclusivamente a embalagem retórica e a cadência sintática.
2. **Eliminação do "Chatbot Slop":**  
   Remoção de saudações artificiais (*"Certamente!"*), encerramentos formulaicos (*"Espero ter ajudado!"*) e resumos redundantes.
3. **Independência de Plataforma (Agnóstica):**  
   Desenvolvida para operar em qualquer agente autônomo, LLM ou assistente de código compatível com o padrão de skills (Claude Code, Codex, Gemini, Cursor, ChatGPT, OpenCode, entre outros).

---

## ⚙️ Principais Processos da Skill

O fluxo operacional do **Humanizer** é executado em três processos encadeados:

```mermaid
flowchart TD
    A["Texto Sintetico de IA"] --> B["1. Diagnostico & Mapeamento de Vicios (Scan & Tell)"]
    B --> C["2. Reescrita Estrutural (Nine Levers)"]
    C --> D["3. Auditoria Reversa & Calibracao de Voz"]
    D --> E["Texto Humanizado Final"]
```

### 1. Diagnóstico e Mapeamento de Vícios (*Scan & Tell Marking*)
O agente realiza uma varredura crítica no texto original em busca dos principais indicadores de redação gerada por IA:
- **Vocabulário de Baixa Perplexidade:** Palavras superutilizadas por LLMs (*delve*, *tapestry*, *pivotal*, *testament to*, *foster*, *beacon*, *robust*, *seamless*).
- **Paralelismos Negativos Mecânicos:** Estruturas de contraste artificial (*"It's not just X, it's Y"* / *"Não se trata apenas de X, mas sim de Y"*).
- **Tríades Compulsivas:** Tendência do modelo em listar atributos e adjetivos em grupos de três com cadência simétrica (*"rápido, seguro e escalável"*).
- **Cláusulas Participiais Finais:** Orações em gerúndio que tentam simular profundidade analítica sem acrescentar conteúdo (*"...thereby ensuring optimal efficiency"*).
- **Simetria de Frases:** Parágrafos e períodos com extensão uniforme e ritmo monótono.

### 2. Reescrita Estrutural com as Nove Alavancas (*Nine Levers*)
A intervenção de reescrita aplica os seguintes mecanismos sobre o texto diagnosticado:
1. **Injeção de Perplexidade no Nível da Palavra:** Substituição de jargões prototípicos por vocabulário vivo, idiomático e contextual.
2. **Modulação de Burstiness:** Alternância intencional entre períodos curtos/declarativos e períodos longos/narrativos.
3. **Cirurgia de Hedging:** Supressão de ressalvas excessivas (*"it is important to note that"*), adotando afirmações assertivas diretas.
4. **Achatamento Estrutural:** Desmonte de listas de marcadores dispensáveis e parágrafos formulaicos de três partes.
5. **Inserção de Especificidade:** Reposicionamento de dados empíricos e entidades concretas para o núcleo das frases.
6. **Calibração de Tom e Registro:** Eliminação de solenidade e postura bajuladora; adoção de um tom técnico, claro e profissional.
7. **Transições Naturais:** Conexão entre parágrafos orientada pela lógica do argumento, abolindo conectivos escolares (*"Furthermore"*, *"Moreover"*).
8. **Normalização de Pontuação:** Redução drástica de travessões (*em-dashes*), pontos e vírgulas desnecessários e exclamações artificiais.
9. **Limpeza de Resíduos de RLHF:** Supressão de preâmbulos e notas de alinhamento moral/assistencial.

### 3. Auditoria Reversa e Calibração de Voz (*Audit & Voice Override*)
- **Confronto Factual Cruzado:** Verificação linha a linha para confirmar que nenhuma métrica ou alegação foi distorcida.
- **Teste de Leitura Natural:** Avaliação do ritmo e da fluidez orgânica da leitura.
- **Calibração por Amostra Autoral:** Caso o usuário forneça um texto de sua própria autoria como referência, o estilo, vocabulário e padrão de pontuação são ajustados para espelhar a voz do autor.

---

## 🚀 Como Utilizar

### Invocação Direta em Ambientes de Agentes
Para utilizar a skill, invoque-a explicitamente no contexto do seu agente ou ferramenta:

```markdown
/humanizer Reescreva o texto abaixo eliminando marcas de escrita de IA, preservando todos os dados:
[cole seu texto aqui]
```

### Com Amostra de Voz Personalizada (*Voice Calibration*)
Você pode instruir a skill a adotar o seu próprio padrão de escrita fornecendo um exemplo prévio:

```markdown
/humanizer Use a amostra abaixo como referencia de voz e pontuacao:
[sua amostra autoral]

Texto a ser humanizado:
[texto gerado por IA]
```

---

## 📁 Estrutura de Arquivos da Skill

- [`SKILL.md`](SKILL.md): Instrução mestra e diretrizes operacionais consumidas pelos agentes.
- [`references/wikipedia_signs_catalog.md`](references/wikipedia_signs_catalog.md): Catálogo detalhado de padrões e substituições baseado na Wikipédia.
- [`references/nine_levers_framework.md`](references/nine_levers_framework.md): Guia de fundamentos teóricos e aplicação prática das nove alavancas.

---

## 🔗 Referência Canônica de Origem

- [humanizer — blader/humanizer](https://www.skills.sh/blader/humanizer/humanizer)
