# Matriz de precedência: ASD-STE100 PT-BR vs. Humanizer vs. Scientific Writing

Este guia define como resolver conflitos estilísticos quando a skill `asd-ste100-ptbr` coexiste com as skills `humanizer` e `scientific-writing` no mesmo ambiente ou fluxo de trabalho.

---

## Critério de seleção de skill

| Situação ou gênero textual | Skill prioritária | Motivo |
| :--- | :--- | :--- |
| Respostas operacionais de IA, explicações técnicas, diagnósticos de erro, runbooks, passo a passo, READMEs técnicos, mensagens de erro, prompts de agente | **`asd-ste100-ptbr`** | Prioriza leitura imediata, literalidade e eliminação total de ambiguidade. |
| Artigos científicos, TCCs, dissertações, teses, revisões bibliográficas e relatórios acadêmicos com citações | **`scientific-writing`** | Prioriza norma culta acadêmica, tempos verbais de metodologia/resultados, cautela epistêmica formal e fidelidade bibliográfica. |
| Textos editoriais, ensaios, posts profissionais, comunicações executivas ou narrativas em que naturalidade e voz humana são essenciais | **`humanizer`** | Prioriza fluidez, variação rítmica (*burstiness*) e riqueza idiomática sem vícios de IA. |

---

## Matriz de resolução de conflitos

Quando `asd-ste100-ptbr` está ativa, suas regras prevalecem em todos os pontos de atrito abaixo:

| Dimensão textual | `humanizer` | `scientific-writing` | `asd-ste100-ptbr` (PREVALECE quando ativa) |
| :--- | :--- | :--- | :--- |
| **Tamanho de frase e ritmo** | Alternar frases curtas, médias e longas (*burstiness*) para soar orgânico. | Mesclar sentenças analíticas compostas com conclusivas curtas. | **Teto rígido calibrado:** até 22 palavras (Estrito) ou 28 palavras (Estilo STE). Clareza imediata supera variação estética. |
| **Escolha lexical e repetição** | Variar sinônimos para aumentar entropia lexical. | Repetir exatamente o termo científico definido. | **Um termo por conceito.** Repetir o mesmo substantivo técnico e o mesmo verbo para a mesma ação (obrigatório no modo Estrito; recomendado no modo Estilo STE). |
| **Listas e estrutura visual** | Achatar listas desnecessárias em prosa contínua. | Permitir listas, quadros e tabelas metodológicas. | **Listas verticais obrigatórias** para 3 ou mais passos, itens ou condições. Evitar listas decorativas para frases únicas. |
| **Hedging e modalidade** | Cirurgia de hedging: cortar qualificadores defensivos e afirmar diretamente. | Preservar cautela epistêmica calibrada à evidência empírica. | **Separar rigorosamente os dois:** cortar 100% dos rodeios vazios (*"é importante ressaltar que"*), mas preservar 100% da modalidade epistêmica (*"pode ter falhado"*, *"talvez"*, *"teria"*). |
| **Voz verbal e pessoa** | Permite primeira pessoa natural e tom próximo. | Impessoalidade ou plural acadêmico sob norma culta. | **Voz ativa direta** e imperativo consistente com "você" (ou infinitivo único em listas). Proibição de passiva sintética (`-se`) em instruções. |
| **Conectivos e transições** | Cortar conectivos didáticos (*"além disso"*, *"portanto"*). | Manter conectivos lógicos explícitos (*"por conseguinte"*, *"não obstante"*). | **Frases curtas em sequência lógica direta** com conectivos simples (`Se`, `Quando`, `Porque`, `Depois`). Evitar conectivos rebuscados ou prolixos. |
| **Pontuação** | Reduzir travessões e dois-pontos artificiais. | Pontuação formal da norma culta sem travessões excessivos. | **Proibição absoluta de ponto e vírgula (`;`).** Preferir ponto final para separar ideias. |
| **Ruído de IA / Slop** | Eliminar aberturas, fechamentos e clichês de LLM. | Eliminar clichês acadêmicos de LLM e inflação retórica. | **Convergência total:** eliminar os 9 padrões de ruído conversacional de IA e começar a resposta já na primeira frase. |

---

## Regra prática de composição

Se o usuário solicitar explicitamente uma revisão acadêmica, ative `scientific-writing` e não force o teto de 22/28 palavras da STE. Se o usuário pedir prosa editorial natural, ative `humanizer`. Em qualquer tarefa técnica, operacional ou de resposta objetiva de IA em português, ative `asd-ste100-ptbr` como norma dominante.
