# Catálogo de Sinais de Escrita por IA (Wikipedia: Signs of AI Writing)

Este documento cataloga exaustivamente os padrões sintáticos, lexicais e retóricos identificados pela comunidade de editores da Wikipédia (*WikiProject AI Cleanup*) que caracterizam textos gerados por modelos de linguagem (LLMs).

---

## 1. Padrões Retóricos e Estruturais

### 1.1. Inflação de Legado e Significância Indevida
- **O que é:** Tendência de LLMs a inflar realizações rotineiras, conferindo status histórico ou monumental a fatos comuns.
- **Sinais Típicos:**
  - *"Serves as a testament to / É um testemunho de..."*
  - *"Stands as a pivotal moment / Marca um momento crucial..."*
  - *"A beacon of innovation / Um farol de inovação..."*
  - *"Cemented their place in history / Consolidou seu lugar na história..."*
- **Antídoto:** Substituir por descrição factual neutra e direta. Se algo é relevante, mostre os números, datas ou impacto mensurável; não adjetive a importância.

### 1.2. Paralelismos Negativos e Falsos Contrastes
- **O que é:** Estrutura binária mecânica onde se nega um aspecto óbvio para afirmar outro supostamente mais profundo.
- **Sinais Típicos:**
  - *"It's not just about X, it's about Y / Não se trata apenas de X, mas sim de Y..."*
  - *"More than just a tool, it is... / Mais do que uma simples ferramenta, é..."*
  - *"Not only did they achieve X, but they also pioneered Y / Não apenas alcançaram X, mas também..."*
- **Antídoto:** Afirmar diretamente o ponto Y sem o artifício retórico da negação prévia.

### 1.3. Tríades Forçadas ("Regra dos Três")
- **O que é:** Hábito compulsivo de LLMs de listar adjetivos, benefícios ou substantivos em grupos de exatamente três itens com cadência perfeitamente simétrica.
- **Exemplos:**
  - *"Fast, secure, and reliable / Rápido, seguro e confiável"*
  - *"Innovation, collaboration, and excellence / Inovação, colaboração e excelência"*
  - *"Streamlining operations, reducing costs, and improving outcomes / Otimizando operações, reduzindo custos e melhorando resultados"*
- **Antídoto:** Use 1 item forte, 2 itens se forem complementares, ou 4+ itens se for uma lista técnica exaustiva. Quebre a simetria de extensão silábica.

### 1.4. Conclusões Artificiais com Cláusulas em Gerúndio (`-ing` clauses)
- **O que é:** Encerramento de frases ou parágrafos com uma oração subordinada participial/gerúndio para soar analítico sem adicionar dado novo.
- **Exemplos:**
  - *"...thereby ensuring seamless scalability across systems."*
  - *"...highlighting the enduring impact of their work on future generations."*
  - *"...pavimentando o caminho para uma nova era de eficiência."*
- **Antídoto:** Cortar a cláusula final por completo ou transformá-la em uma oração independente com evidência empírica concreta.

### 1.5. Evitação de Verbo de Ligação Cópula (Copula Avoidance)
- **O que é:** Substituição pretensiosa de verbos simples como "é", "foi" ou "atua" por circunlóquios grandiosos.
- **Exemplos:**
  - Trocar *"Ele é o diretor"* por *"Ele atua como o arquiteto visionário que lidera..."*
  - Trocar *"O software calcula X"* por *"O software serve como um ecossistema abrangente para facilitar X"*.
- **Antídoto:** Retomar verbos fortes, diretos e econômicos ("é", "faz", "mede", "processa").

---

## 2. Léxico e Vocabulário Característico de IA (AI Slop)

| Termo em Inglês | Equivalente Típico em PT | Abordagem / Antídoto |
| :--- | :--- | :--- |
| **Delve / Delving into** | Aprofundar-se / Mergulhar em | Cortar ou usar "analisar", "examinar", "verificar" |
| **Tapestry (rich tapestry)** | Rico mosaico / Tapeçaria | Eliminar a metáfora. Descrever os elementos reais |
| **Testament to** | Testemunho de / Prova viva de | Descrever o fato sem o floreio emotivo |
| **Pivotal / Watershed** | Crucial / Divisor de águas | Especificar o que mudou com métricas concretas |
| **Beacon** | Farol / Guia | Substituir por papel ou função prática |
| **Foster / Nurture** | Fomentar / Promover / Cultivar | Especificar a ação exata (financiar, treinar, criar) |
| **Nuance / Nuanced** | Nuance / Matizado | Explicar diretamente a exceção ou contraste real |
| **Robust / Seamless** | Robusto / Perfeito / Sem atrito | Explicar a tolerância a falhas ou tempo de resposta |
| **Realm / Landscape** | Reino / Cenário / Panorama | Nomear o mercado, setor ou tecnologia exata |
| **Underscore / Highlight** | Ressaltar / Evidenciar | Deixar que os dados evidenciem o argumento |

---

## 3. Formatação Mecânica e Artefatos de Conversação

1. **Rótulos em Negrito Uniformes:**
   - Evitar estruturas onde cada item de uma lista obrigatoriamente inicia com `**Conceito:** Explicação uniforme de duas linhas`.
   - Variação natural humana: parágrafos corridos, itens curtos alternados com notas detalhadas.
2. **Em-Dashes Excessivos:**
   - LLMs costumam embutir travessões duplos ou em-dashes em quase todo parágrafo para criar uma quebra reflexiva.
   - Antídoto: Reduzir drasticamente o uso de travessões. Usar pontos finais ou vírgulas naturais.
3. **Falsas Profundidades de Encerramento (Fake Deep Takeaways):**
   - Evitar frases de efeito finais vazias como: *"Only time will tell...", "Let that sink in.", "The journey has just begun."*
   - O encerramento de um texto humano termina no ponto analítico substantivo, sem clichê motivacional.
