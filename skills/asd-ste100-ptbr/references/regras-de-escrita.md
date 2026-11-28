# Regras de escrita da ASD-STE100 e adaptação para o português do Brasil

Este documento resume as categorias públicas da norma ASD-STE100 (Simplified Technical English) e documenta as decisões de adaptação adotadas para o português do Brasil em respostas de IA e textos técnicos. O arquivo parafraseia categorias gerais e não reproduz o texto da especificação nem o dicionário oficial em inglês.

---

## O que é a ASD-STE100

A ASD-STE100 é uma linguagem natural controlada lançada originalmente em 1986 (como documento AECMA PSC-85-16598) e hoje mantida pelo Simplified Technical English Maintenance Group (STEMG), ligado à ASD (AeroSpace and Defence Industries Association of Europe).

A especificação surgiu a pedido de companhias aéreas europeias cujos técnicos, em grande parte não nativos em inglês, precisavam ler manuais de manutenção sem risco de erro. A norma é gratuita para solicitação desde a Issue 6 (2013) e encontra-se na Issue 9 (janeiro de 2025).

### Estrutura da norma original

- **53 regras de escrita distribuídas em 9 seções:** escolha de palavras, substantivos, verbos, frases, procedimentos, descrições, avisos de segurança, pontuação e práticas gerais de redação.
- **Dicionário controlado:** cerca de 900 palavras aprovadas em inglês (cada uma restrita a um significado e uma classe gramatical) e cerca de 1.200 palavras não aprovadas acompanhadas de substituições sugeridas.
- **Glossário técnico estendido:** organizações podem definir listas próprias de substantivos e verbos técnicos do domínio não cobertos pelo dicionário base.

---

## Categorias de regras da norma (síntese parafraseada)

### 1. Escolha de palavras
- Empregue cada palavra sempre no mesmo significado e na mesma classe gramatical.
- Prefira a palavra mais curta, comum e direta a sinônimos formais ou raros.
- Descreva ações com verbos, não com substantivos derivados acompanhados de verbos-suporte (Regra 3.7).
- Evite locuções verbais cujo sentido não decorre da soma literal das partes (Regra 9.3, originalmente voltada a *phrasal verbs* em inglês).

### 2. Formas verbais e voz
- Utilize formas verbais simples: infinitivo, imperativo, presente, passado simples, futuro simples e particípio apenas com valor adjetivo.
- Evite tempos compostos e formas contínuas desnecessárias.
- Use voz ativa em procedimentos e instruções.
- Reserve a voz passiva para descrições em que o agente da ação seja desconhecido ou irrelevante.

### 3. Estrutura de frase e pontuação
- Escreva uma instrução por frase em procedimentos.
- Mantenha frases curtas (20 palavras em procedimentos e 25 em descrições na norma em inglês; calibradas para **22** e **28** nesta adaptação para português).
- Não omita sujeito, verbo ou artigo apenas para reduzir o tamanho da frase.
- Limite agrupamentos de substantivos modificadores a no máximo 3 núcleos.
- Proíba o ponto e vírgula em qualquer contexto (Regra 8.1); divida em frases independentes.

### 4. Parágrafos, listas e segurança
- Mantenha um assunto por parágrafo, com no máximo 6 frases.
- Use listas verticais para sequências, condições múltiplas ou enumerações com 3 ou mais itens.
- Coloque condições de segurança e comandos críticos no início da frase, nunca escondidos no encerramento.

---

## Decisões de adaptação para o português do Brasil

Como não existe norma oficial da ASD para o português, cada categoria foi traduzida para os problemas estruturais reais do idioma em textos técnicos e saídas de LLM:

| Elemento da ASD-STE100 | Adaptação para o português do Brasil | Justificativa linguística |
| :--- | :--- | :--- |
| **Phrasal verbs (Regra 9.3)** | Proibição de gíria corporativa e verbos aportuguesados (`dar um start`, `startar`, `performar`, `inputar`, `endereçar`, `alavancar`) | O português quase não possui *phrasal verbs*; o equivalente de opacidade semântica em textos técnicos é o jargão de escritório e o anglicismo verbal. |
| **Present perfect e tempos compostos** | Evitar pretérito perfeito composto (`tem feito`) e mais-que-perfeito composto (`tinha feito`) | Em português, `tem feito` indica ação repetida ou contínua, não ação concluída uma vez. Traduções de LLMs frequentemente trocam o sentido factual aqui. |
| **Formas em `-ing`** | Proibição do gerundismo (`vou estar enviando`, `vamos estar analisando`) | O gerúndio legítimo de estado em curso (`o serviço está rodando`) é permitido, mas `ir + estar + gerúndio` cria ruído e indefinição temporal. |
| **Noun clusters (3 palavras)** | Limite de 3 substantivos encadeados com `de/da/do` | O português expressa modificadores nominais por sintagmas preposicionados com `de`, gerando cadeias densas difíceis de decompor. |
| **Omissão de termos (elipse)** | Proibição de sujeito oculto ambíguo e referente pronominal vago (`ele/ela`, `isso`) | O português licencia sujeito oculto; em instruções técnicas com dois agentes (cliente e servidor), omitir o sujeito gera dúvida sobre quem executa a ação. |
| **Um significado por palavra** | Desambiguação explícita de `deve` (obrigação vs. probabilidade) e `pode` (permissão vs. possibilidade) | São os dois verbos modais mais ambíguos do português técnico. Quando o original não permite inferir o sentido, a skill sinaliza a dúvida em vez de adivinhar. |
| **Sem equivalente direto em inglês** | Proibição de `o mesmo` como pronome, controle do possessivo `seu` e restrição de `onde` a lugar | Vícios recorrentes em português técnico e jurídico que obscurecem o referente da frase. |
| **Sem equivalente direto em inglês** | Forma única de imperativo por documento (imperativo com "você" ou infinitivo, sem mistura) | Procedimentos em português frequentemente alternam "Abra o arquivo" e "Fechar o painel", quebrando a previsibilidade das instruções. |
| **Ordem de segurança** | Condição sempre antes da ação e aviso crítico acionável antes do comando | Em instruções interativas de IA, colocar a ressalva no fim da frase leva o usuário a executar um comando destrutivo antes de concluir a leitura. |
| **Limites de 20 e 25 palavras** | Calibrados para **22 palavras** (Modo Estrito) e **28 palavras** (Modo Estilo STE) | Textos equivalentes em português possuem em média 12% a 20% mais palavras que em inglês devido a artigos definidos obrigatórios, preposições e contrações. A calibração preserva rigor sem forçar frases telegráficas. |
| **Sem equivalente em manuais** | Seção dedicada de **Ruído de IA** (9 padrões conversacionais) | A ASD-STE100 foi criada para manuais técnicos estáticos; respostas de LLM sofrem com aberturas vazias, resumos repetidos, entusiasmo artificial e ofertas genéricas. |

---

## Fontes oficiais

- [ASD-STE100: site oficial](https://www.asd-ste100.org/)
- [ASD-STE100: About STE](https://www.asd-ste100.org/about_STE.html)
- [ASD Europe: Simplified Technical English](https://www.asd-europe.org/standards-specifications/simplified-technical-english/)
- [Simplified Technical English: Wikipedia](https://en.wikipedia.org/wiki/Simplified_Technical_English)
- [TechScribe: ASD-STE100 Simplified Technical English](https://www.techscribe.co.uk/techw/asd-simplified-technical-english.htm)
- [SKYbrary: Simplified Technical English (STE)](https://skybrary.aero/articles/simplified-technical-english-ste)
