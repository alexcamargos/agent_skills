# Framework das Nove Alavancas de Humanização (The Nine Levers)

Baseado na literatura contemporânea de detecção de IA, linguística computacional e métricas de entropia informacional (perplexidade e *burstiness*), as 9 alavancas constituem a metodologia sistemática para transformar redação sintética em prosa autenticamente humana.

---

## 1. Injeção de Perplexidade no Nível da Palavra (Word-Level Perplexity Injection)
- **Fundamento Teórico:** LLMs operam por amostragem probabilística de tokens, escolhendo predominantemente os tokens de maior probabilidade estatística média no contexto (*low perplexity*). Isso gera vocabulário previsível, seguro e sem atrito.
- **Mecanismo:** Substituir termos prototípicos de IA por escolhas contextuais idiomáticas e vivas:
  - *"utilize"* $\rightarrow$ *"use"*, *"rely on"*, *"lean on"*, *"apply"*
  - *"address the issue"* $\rightarrow$ *"tackle"*, *"fix"*, *"untangle"*
  - *"crucial"* $\rightarrow$ *"central"*, *"key"*, *"vital"*, ou apenas substantivar o argumento.
- **Regra de Aplicação:** Variar a densidade vocabular sem recorrer a palavras obscuras ou rebuscadas; preferir o vocabulário real usado por especialistas na área.

---

## 2. Modulação de Burstiness no Nível da Frase (Sentence Cadence & Burstiness)
- **Fundamento Teórico:** Textos gerados por LLM tendem a apresentar distribuição gaussiana estreita de comprimento de frases (todas entre 15 e 22 palavras). A escrita humana é naturalmente *bursty*: frases de 3 palavras coladas a períodos complexos de 35 palavras.
- **Mecanismo:**
  - Alternar deliberadamente o ritmo sintático.
  - Inserir frases curtas e declarativas para ancorar ideias fortes.
  - Permitir períodos longos e compostos com ritmo narrativo ou argumentativo natural.
  - Evitar que dois parágrafos vizinhos possuam exatamente a mesma quantidade de linhas ou frases.

---

## 3. Cirurgia de Cautela e Hedging (Hedge Surgery)
- **Fundamento Teórico:** O alinhamento via RLHF ensina os modelos a se protegerem de afirmações categóricas, gerando uma espessa camada de qualificadores defensivos.
- **Mecanismo:**
  - Eliminar marcadores epistêmicos desnecessários: *"It is important to remember that"*, *"It is worth noting that"*, *"tends to generally suggest"*.
  - Assumir a voz declarativa direta: em vez de *"Evidence tends to potentially indicate that adoption is slowing"*, escrever *"Adoption is slowing down"*.
  - Manter ressalvas apenas quando houver incerteza factual genuína no dado original.

---

## 4. Achatamento e Quebra de Rigidez Estrutural (Structural Flattening)
- **Fundamento Teórico:** Modelos formatam respostas como mini-ensaios padronizados com introdução retórica, lista enumerada perfeitamente simétrica de 3 a 5 pontos e parágrafo conclusivo reiterativo.
- **Mecanismo:**
  - Desmanchar blocos mecânicos de marcadores (bullet points) quando um fluxo contínuo de parágrafos for mais legível.
  - Cortar introduções óbvias que apenas repetem a pergunta ou o tema.
  - Eliminar conclusões que apenas resumem o que acabou de ser lido 10 linhas acima sem adicionar novas perspectivas.

---

## 5. Inserção de Especificidade Concreta (Specificity Insertion)
- **Fundamento Teórico:** IA recorre a generalizações abstratas (*"many stakeholders"*, *"various factors"*, *"numerous benefits"*).
- **Mecanismo:**
  - Ancorar cada argumento em entidades, números, processos e exemplos concretos já presentes no contexto original.
  - Substituir categorias vagas por nomes reais (em vez de *"ferramentas modernas"*, citar a classe ou os exemplos em questão).
  - Nunca inventar novos dados; apenas trazer para o primeiro plano os detalhes concretos que o texto original obscureceu com jargão.

---

## 6. Calibração de Tom e Registro Natural (Voice & Register Calibration)
- **Fundamento Teórico:** O tom padrão de IA é um "assistente corporativo polido, entusiasta e solícito".
- **Mecanismo:**
  - Adotar o registro adequado ao veículo e ao público: ensaio crítico, memorando executivo, post técnico de blog ou artigo de opinião (para documentação técnica operacional controlada, encaminhe a `asd-ste100-ptbr`; para textos acadêmicos/TCC, encaminhe a `scientific-writing`).
  - Eliminar o tom bajulador ou excessivamente diplomático.
  - Incorporar firmeza, pragmatismo e perspectiva de primeira pessoa (quando condizente com o estilo original).

---

## 7. Coerência Discursiva e Transições Humanas (Human Transitions)
- **Fundamento Teórico:** LLMs utilizam transições de livro didático no início de cada parágrafo (*"Furthermore,"*, *"Moreover,"*, *"Consequently,"*, *"In conclusion,"*).
- **Mecanismo:**
  - Estabelecer conexão lógica pelo próprio encadeamento das ideias, sem precisar do advérbio marcador.
  - Utilizar conexões naturais como contraste temático, continuação causal direta ou simplesmente mudar de foco sem anúncio prévio.

---

## 8. Higienização e Normalização de Pontuação (Punctuation Normalization)
- **Fundamento Teórico:** Fórmulas de pontuação mecânica denunciam o texto: pares simétricos de travessões (*em-dashes*), pontos e vírgulas em excesso e pontos de exclamação artificiais.
- **Mecanismo:**
  - Reduzir travessões para o mínimo indispensável (no máximo um a cada várias páginas, se estritamente necessário).
  - Usar pontuação simples: pontos finais para fechar ideias, vírgulas para pausas naturais de fala.

---

## 9. Remoção do "RLHF Assistant Voice" (RLHF Voice Strip)
- **Fundamento Teórico:** Resíduos de conversação e alinhamento de segurança que vazam para artigos, redações e relatórios.
- **Mecanismo:**
  - Eliminar preâmbulos: *"Certamente! Aqui está uma análise detalhada sobre..."*
  - Eliminar saudações finais: *"Espero que isso ajude! Fique à vontade para perguntar se precisar de ajustes."*
  - Entregar exclusivamente o texto final puro, pronto para publicação e consumo humano.
