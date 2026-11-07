# Fidelidade a Fontes, Citações e Integridade Epistêmica

A autoridade e a credibilidade de um Trabalho de Conclusão de Curso (TCC) e de artigos científicos dependem estritamente da veracidade, coerência e fidelidade às fontes consultadas. Nenhuma técnica de redação ou "humanização" pode se sobrepor à integridade dos dados e das atribuições intelectuais.

---

## 1. Segregação de Três Planos Epistêmicos

Ao redigir parágrafos acadêmicos, o texto deve tornar perfeitamente transparente para a banca examinadora e para os leitores a origem de cada afirmação:

```mermaid
flowchart TD
    A["Proposição no Texto do TCC"] --> B{"Origem do Enunciado"}
    B -- "Fonte Externa Consultada" --> C["Atribuição Estrita com Citação Formal (Autor, Ano)"]
    B -- "Resultado Gerado no Trabalho" --> D["Relato Empírico Próprio (Métricas, Gráficos, Tabelas)"]
    B -- "Interpretação e Inferência do Autor" --> E["Argumentação Lógica Fundamentada nos Dados"]
```

1. **Afirmação de Terceiros (Literatura):** Deve conter chamada bibliográfica formal imediatamente após a proposição ou no corpo da frase (*"Conforme aponta Souza (2021)..."* ou *"(SOUZA, 2021)"*).
2. **Resultado Empírico do Trabalho:** Deve ser documentado e rastreável no conjunto de dados, experimentos ou código do projeto.
3. **Interpretação do Autor:** Deve ser apresentada como inferência apoiada nos resultados (*"Estes resultados sugerem que..."*), e nunca como fato consensual universal se não houver literatura que o valide.

---

## 2. Parafraseamento Íntegro vs. Distorção Semântica

Parafrasear não é substituir palavras aleatórias por sinônimos decorativos, mas sim reconstruir a ideia central da fonte preservando rigorosamente seu sentido, escopo e condições.

### Violações Típicas de Parafraseamento Cometidas por IA:
- **Transformação de Possibilidade em Certeza:** Se a fonte afirma que *"o uso de redes neurais pode mitigar falhas sob condições específicas de iluminação"*, a IA costuma parafrasear como *"redes neurais eliminam falhas no sistema"*. Essa distorção é inaceitável.
- **Ampliação Indevida de Amostra:** Se o estudo de Oliveira (2023) avaliou 40 empresas do setor metalúrgico no interior de São Paulo, o texto não pode parafrasear como *"a indústria brasileira como um todo enfrenta esse gargalo"*.
- **Fusão de Ideias Divergentes:** Atribuir a um único autor uma tese que sintetiza posicionamentos opostos de diferentes tradições teóricas.

### Protocolo de Parafraseamento Seguro:
1. Identifique a tese central, as variáveis medidas e as ressalvas da fonte original.
2. Formule a proposição com suas próprias palavras na norma culta, mantendo as condições restritivas estabelecidas pelo autor original.
3. Posicione a referência bibliográfica junto ao trecho parafraseado.

---

## 3. Normas de Citação: Padrão ABNT e APA

### 3.1. Citação Indireta (Paráfrase)
- **ABNT (NBR 10520):**
  - No corpo do texto: *"De acordo com Silva (2023), o pré-processamento de dados reduz o ruído estatístico."*
  - Entre parênteses no final da frase: *"O pré-processamento de dados reduz o ruído estatístico (SILVA, 2023)."*
  - Dois autores: *"Silva e Martins (2022)"* ou *"(SILVA; MARTINS, 2022)"*.
  - Três ou mais autores: *"Santos et al. (2024)"* ou *"(SANTOS et al., 2024)"*.
- **APA 7ª Edição:**
  - *"Silva (2023) argued that..."* ou *"(Silva, 2023)"*.
  - Dois autores: *"Silva & Martins (2022)"* (entre parênteses) ou *"Silva and Martins (2022)"* (em texto).
  - Três ou mais autores: *"Santos et al. (2024)"* desde a primeira citação.

### 3.2. Citação Direta Curta (até 3 linhas)
Deve vir incorporada ao texto corrida, entre aspas duplas, com indicação exata da página:
- Exemplo ABNT: *"Segundo Lima (2020, p. 45), 'a convergência estocástica depende da taxa de aprendizado adotada'."*

### 3.3. Citação Direta Longa (mais de 3 linhas)
- Deve ser destacada em parágrafo próprio, com recuo de 4 cm da margem esquerda, fonte com corpo menor (tamanho 10 ou 11), espaçamento entrelinhas simples e sem aspas.

---

## 4. Política Anti-Alucinação e Combate à Fabricação de Fontes

O erro mais grave em textos assistidos por inteligência artificial é a geração de referências fantasmas (autores fictícios, periódicos inexistentes ou títulos inventados que combinam palavras-chave plausíveis).

### Regras Mandatórias:
1. **Proibição Absoluta de Referências Inventadas:** Nunca gerar uma citação com base em probabilidade linguística. Toda obra citada deve existir no mundo real e ter sido efetivamente consultada ou fornecida no contexto.
2. **Tratamento de Lacunas de Conhecimento:**
   - Se o usuário solicitar uma afirmação que necessita de embasamento bibliográfico e a fonte não estiver presente no contexto nem for fornecida, utilize um marcador explícito de pendência: `[CITAÇÃO NECESSÁRIA: fonte empírica para a taxa de adesão]`.
   - Jamais preencha a lacuna com nomes plausíveis gerados pela IA.
3. **Fidelidade aos Metadados:** Títulos de artigos, nomes de periódicos, volume, número, páginas e DOI devem refletir o registro oficial da publicação.
