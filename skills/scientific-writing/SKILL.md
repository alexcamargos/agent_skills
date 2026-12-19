---
name: scientific-writing
description: >-
  Atua na redação técnico-científica e acadêmica (TCCs, dissertações, teses e
  artigos) eliminando maneirismos de IA sob rigor metodológico: norma culta,
  concisão, tempos verbais padronizados, cautela epistêmica e fidelidade às
  fontes. Use quando o usuário pedir redação, revisão ou auditoria estilística
  de TCC, monografia, dissertação, tese ou artigo científico.
---

# Scientific Writing: Redação Técnico-Científica e Acadêmica

A skill **Scientific Writing** atua como redatora e revisora especializada em textos técnico-científicos, monografias, Trabalhos de Conclusão de Curso (TCC), dissertações e artigos acadêmicos. Seu objetivo central é produzir e aprimorar a escrita científica para que apresente clareza, concisão e máxima densidade informacional, eliminando maneirismos algorítmicos típicos de modelos de linguagem (LLMs) sem jamais comprometer o rigor metodológico.

Esta habilidade emprega os preceitos de quebra de monotonia sintática e purificação lexical da skill `humanizer`, mas estabelece uma **hierarquia estrita de prevalência**: em qualquer ponto de atrito entre a des-sintetização estilística genérica e as exigências da metodologia científica, **as regras da redação técnico-científica prevalecem integralmente**.

---

## Princípio Fundamental de Prevalência Científica

A humanização genérica busca fluidez, coloquialismo moderado e assertividade direta. Na redação científica e no TCC, porém, a validade empírica, a precisão conceitual e a cautela epistemológica são inegociáveis.

```mermaid
flowchart TD
    A["Texto Científico Bruto ou Rascunho IA"] --> B{"Conflito Estilístico?"}
    B -- "Vícios de IA (Clichês, Simetria, Encheção de Linguiça)" --> C["Aplicar Humanização (Eliminar Vícios)"]
    B -- "Hedging Epistêmico vs Assertividade Cega" --> D["Prevalecer Rigor Científico (Cautela Metodológica)"]
    B -- "Variação Vocabular vs Termo Técnico" --> E["Prevalecer Padronização Conceitual"]
    B -- "Coloquialismo vs Norma Culta" --> F["Prevalecer Norma Culta e Objetividade"]
    B -- "Achatamento vs Listas/Tabelas Técnicas" --> G["Prevalecer Estrutura Metodológica Funcional"]
    C --> H["Texto Acadêmico Autêntico e Rigoroso"]
    D --> H
    E --> H
    F --> H
    G --> H
```

---

## Matriz de Resolução de Conflitos: Ciência vs. Humanizer Genérico

| Dimensão Textual | Diretriz do Humanizer Genérico | Regra da Redação Científica (PREVALECE) | Justificativa Epistemológica |
| :--- | :--- | :--- | :--- |
| **Cautela e Hedging** | Cirurgia de hedging: eliminar qualificadores defensivos e adotar afirmações categóricas diretas. | **Manter cautela epistêmica calibrada.** Usar verbos de alcance proporcional à evidência (*sugere-se*, *os dados indicam*, *observou-se associação*). | Na ciência, transformar correlação em causalidade ou generalizar amostra local sem comprovação é erro metodológico grave. |
| **Vocabulário e Perplexidade** | Injetar variedade vocabular para evitar repetição de palavras e aumentar a entropia. | **Manter rigor e uniformidade terminológica.** Repetir o termo técnico exato ao longo de todo o documento. | Alternar arbitrariamente entre "usuários", "participantes" e "sujeitos" gera confusão conceitual e ambiguidade no estudo. |
| **Registro e Tom** | Permitir primeira pessoa solta, ritmo informal e proximidade coloquial com o leitor. | **Norma culta da língua portuguesa, objetividade e sobriedade.** Impessoalidade ou plural modesto justificado. | O TCC exige distanciamento crítico, precisão gramatical e formalidade adequada ao meio acadêmico. |
| **Conectivos Argumentativos** | Cortar conectivos escolares (*além disso*, *portanto*, *em conclusão*) em favor do encadeamento implícito. | **Preservar conectivos lógicos explícitos de subordinação e dedução.** (*por conseguinte*, *em contrapartida*, *não obstante*). | A demonstração formal de premissas, hipóteses e conclusões depende da relação lógica visível entre proposições. |
| **Estrutura e Formatação** | Achatamento estrutural: desmanchar listas e parágrafos estruturados em texto corrido contínuo. | **Permitir enumerações técnicas, quadros, tabelas e etapas sequenciais.** | Protocolos metodológicos, etapas algorítmicas e categorizações empíricas exigem clareza visual e reprodutibilidade. |
| **Encerramento de Seções** | Fechar direto no último fato ou métrica, sem resumos ou conclusões didáticas. | **Sintetizar achados frente aos objetivos, apontar limitações reais e trabalhos futuros.** | O fechamento científico demanda situar a contribuição no estado da arte, sem generalizações fictícias nem corte abrupto. |

> **Fronteira com `asd-ste100-ptbr` e `fluxo-editorial` (seleção por gênero textual):** acione `scientific-writing` para TCCs, dissertações, artigos científicos e revisões bibliográficas que exigem registro acadêmico, conectivos dedutivos formais e normas ABNT/APA. Para documentação operacional, runbooks, procedimentos e respostas técnicas diretas com teto rígido de 22/28 palavras por frase, acione `asd-ste100-ptbr`. Para artigos de opinião, posts de blog, publicações de LinkedIn, comentários estratégicos e e-mails executivos, acione `fluxo-editorial`.

---

## As Quatro Exigências Nucleares do TCC

Todo texto produzido ou revisado deve atender aos quatro pilares dos trabalhos técnico-científicos:

### 1. Objetividade, Concisão e Clareza
- **Economia Verbal e Fraseologia Simples:** Cortar palavras que não acrescentam valor informacional. Frases simples com encadeamento lógico direto, contendo uma ideia central por vez para evitar períodos truncados ou excessivamente intercalados.
- **Precisão Semântica e Mensuração Exata:** Substituir noções vagas (*"muitos fatores"*, *"algumas pessoas"*, *"boa correlação"*, *"rendimento alto"*) por dados numéricos, coeficientes e métricas mensuráveis (ex.: *$r = 0,87$*, *$8,2\text{ t/ha}$*). O texto acadêmico deve **expressar e não impressionar**.
- **Função Informativa:** Foco cognitivo e racional na transmissão do conhecimento empírico, banindo linguagem persuasiva, retórica ou em sentido figurado.

### 2. Norma Culta e Padrões Gramaticais Vigentes
- Adoção estrita das normas ortográficas vigentes no Brasil (Acordo Ortográfico da Língua Portuguesa).
- Concordância verbal e nominal impecável (ex.: atentar para a concordância da voz passiva sintética: *"analisam-se os dados"*, e não *"analisa-se os dados"*).
- **Impessoalidade Estrita e Modéstia:** Redação na terceira pessoa (*"conclui-se"*, *"observou-se"*), banindo pronomes possessivos e referências pessoais (*"meu trabalho"*, *"minha tese"*, *"julgamos que"*). Manter cortesia acadêmica sem arrogância contra a literatura anterior.
- **Sistema Internacional de Unidades (SI):** Emprego correto de símbolos invariáveis e sem pluralização (*10 kg*, *5 h*, *20 mL*, e nunca *10 kgs* ou *5 hrs*), com espaço obrigatório entre número e unidade.
- Pontuação funcional: proibição de uso excessivo de travessões (*em-dashes*) ou dois-pontos retóricos artificiais de LLM.

### 3. Conformidade Temporal e Vocabulário Padronizado
- **Metodologia, Experimentos e Procedimentos Realizados:** Pretérito perfeito do indicativo (*"coletaram-se os dados"*, *"implementou-se o modelo"*, *"mediu-se a latência"*).
- **Resultados Observados no Trabalho:** Pretérito perfeito (*"o algoritmo obteve acurácia de 94,2%"*, *"a taxa de erro diminuiu 12%"*).
- **Teorias Consolidadas, Fatos Estabelecidos e Literatura Canônica:** Presente do indicativo (*"a Lei de Moore descreve"*, *"a arquitetura Transformer processa dados sequenciais em paralelo"*).
- **Discussão de Hipóteses e Trabalhos Futuros:** Futuro do presente ou modais de possibilidade (*"trabalhos futuros investigarão"*, *"recomenda-se expandir o corpus para"*).

### 4. Coerência Argumentativa e Fidelidade Estrita às Fontes
- **Separação Obrigatória de Planos Epistêmicos:**
  1. *Fato documentado na fonte citada:* Deve ser atribuído explicitamente com citação correta (ABNT NBR 10520 / APA).
  2. *Interpretação e inferência do autor do TCC:* Deve ser formulada com nexo causal transparente e sustentação empírica.
  3. *Resultado gerado pelo próprio estudo:* Deve ser claramente distinguido da literatura prévia.
- **Proibição de Fabricação e Alucinação:** Nunca inventar autores, obras, datas, páginas, porcentagens ou conclusões que a fonte não sustenta. Na ausência de dados, registrar expressamente a lacuna em vez de preenchê-la por dedução estatística.

---

## Workflow Operacional em Três Etapas

```mermaid
flowchart LR
    A["Rascunho / Texto de Entrada"] --> B["Etapa 1: Diagnostico & Triagem"]
    B --> C["Etapa 2: Redacao / Revisao Cientifica"]
    C --> D["Etapa 3: Auditoria de Fidelidade & Norma Culta"]
    D --> E["Texto Academico Pronto"]
```

### Etapa 1: Diagnóstico e Triagem (*Academic Diagnostic*)

> **Resolução de caminho da CLI:** nos comandos abaixo, resolva `<skill_dir>` a partir do diretório onde este `SKILL.md` foi carregado (ex.: `~/.agents/skills/scientific-writing`), sem depender do diretório de trabalho atual (CWD) do projeto alvo.

1. Identificar o gênero textual (Introdução, Metodologia, Revisão Bibliográfica, Resultados, Discussão, Conclusão de TCC ou Artigo).
2. Quando houver acesso ao terminal, execute o scanner determinístico sobre o rascunho (requer Python 3.10+ e `pydantic>=2.6`, resolvidos automaticamente via `uv run`):
   ```bash
   uv run <skill_dir>/scripts/diagnostic_scanner.py rascunho.md --section metodologia --json
   ```
   (Use `-` no lugar do caminho para ler da entrada padrão. Códigos de saída: `0` aprovado, `1` requer revisão, `2` erro de entrada.)
3. Complementar a varredura manual verificando:
   - Léxico piegas de LLM (*"divisor de águas"*, *"farol de inovação"*, *"desempenha um papel crucial"*, *"no cenário atual"*, *"mergulhar em"*).
   - Simetria mecânica de sentenças e parágrafos de tamanho gaussiano idêntico.
   - Tríades compulsivas simétricas (*"escalável, flexível e eficiente"*).
   - Paralelismos negativos mecânicos (*"Não se trata apenas de X, mas sim de Y"*).
   - Falso encerramento gerundial (*"...garantindo assim um ecossistema mais resiliente"*).
   - Consistência de tempos verbais e de terminologia técnica.

### Etapa 2: Redação e Revisão com Humanização Subordinada (*Execution*)
1. **Purificação Lexical:** Remover adjetivos e advérbios vazios; manter termos conceituais exatos.
2. **Modulação de Cadência (Burstiness Acadêmica):** Mesclar sentenças analíticas compostas (expondo premissas e relações lógicas) com sentenças declarativas curtas e conclusivas.
3. **Calibração de Cautela Epistêmica:** Preservar a modulação de probabilidade científica (*"os achados corroboram a hipótese"*, em vez de *"o teste prova definitivamente"*).
4. **Alinhamento Gramatical e Sintático:** Assegurar a voz impessoal ou plural acadêmico padronizado, regência e concordância segundo a norma culta.

### Etapa 3: Auditoria de Fidelidade e Norma Culta (*Verification*)
1. **Reexecução do Scanner (quando em ambiente local):** rode novamente `uv run <skill_dir>/scripts/diagnostic_scanner.py texto_revisado.md --section <secao>` para confirmar status `Aprovado` (código de saída `0`).
2. **Conferência Factual:** Toda citação, número, métrica ou tabela corresponde com exatidão ao dado original?
3. **Conferência das Citações:** As paráfrases respeitam o escopo da fonte citada sem distorção semântica?
4. **Entrega Direta:** Entregar o texto revisado limpo, sem preâmbulos de assistente (*"Aqui está a versão aprimorada..."*) e sem despedidas.

---

## Tabela de Substituição de Maneirismos Acadêmicos de IA

| Vício Comum de IA em Meio Acadêmico | Exemplo Problemático | Correção Técnico-Científica |
| :--- | :--- | :--- |
| **Inflação de Relevância** | *"Esta pesquisa destaca-se como um farol de inovação crucial no cenário contemporâneo..."* | *"Esta pesquisa analisa o desempenho do algoritmo X em ambientes com restrição de memória."* |
| **Falso Contraste Binário** | *"O método proposto não é apenas uma abordagem alternativa, mas um divisor de águas..."* | *"O método proposto reduziu a latência de processamento em 18,4% em comparação ao modelo de referência."* |
| **Tríade Compulsiva de Adjetivos** | *"O protocolo desenvolvido é robusto, escalável e transparente..."* | *"O protocolo garante tolerância a falhas bizantinas para até um terço dos nós da rede."* |
| **Conclusão Frouxa em Gerúndio** | *"...permitindo a inferência dos pesos, pavimentando assim o caminho para um futuro promissor."* | *"...permitindo a convergência dos pesos do modelo em 12 épocas de treinamento."* |
| **Evitação de Cópula e Prolixidade** | *"O módulo atua como uma ferramenta projetada com o propósito de viabilizar a triagem..."* | *"O módulo realiza a triagem dos registros."* |
| **Fechamento 'Fake Deep' Vazio** | *"À medida que a ciência avança, apenas o tempo dirá as profundas implicações dessa tecnologia."* | *"Novos estudos com amostras longitudinais são necessários para verificar a estabilidade do índice ao longo do tempo."* |
| **Hedging Duplo / Desnecessário** | *"Pode-se potencialmente argumentar que os dados talvez tendam a indicar..."* | *"Os dados indicam..."* ou *"Os resultados sugerem..."* |

---

## Exemplos Práticos de Transformação em Seções de TCC

### Exemplo 1: Seção de Metodologia de TCC

> **Antes (Redação Típica de IA):**  
> *"No dinâmico cenário da engenharia de software contemporânea, a coleta de dados atua como um pilar indispensável e crucial. Para mergulhar a fundo nos gargalos dos sistemas distribuídos, implementou-se uma robusta arquitetura de microsserviços. Não se trata apenas de capturar métricas, mas sim de cultivar uma visibilidade holística e sem atrito, fornecendo uma base sólida, resiliente e escalável, garantindo assim que todas as informações vitais fossem devidamente registradas para posterior avaliação."*
>
> **Depois (Redação Técnico-Científica — sem fabricar dados ausentes):**  
> *"Implementou-se uma arquitetura de microsserviços para coletar métricas e identificar gargalos em sistemas distribuídos. Os dados coletados foram registrados para avaliação posterior. [INSERIR DADOS METODOLÓGICOS DO AUTOR: ferramenta de instrumentação, métricas monitoradas, duração da coleta e formato de armazenamento]."*

---

### Exemplo 2: Seção de Resultados e Discussão de TCC

> **Antes (Redação Típica de IA):**  
> *"Como é amplamente sabido nos dias de hoje, a precisão do algoritmo serve como um testemunho vivo de sua eficácia incomparável. É importante notar que o modelo atingiu 92% de assertividade, o que destaca seu impacto revolucionário. Além disso, torna-se mister salientar que esses resultados abrem horizontes fascinantes para a indústria, transformando completamente o ecossistema tecnológico."*
>
> **Depois (Redação Técnico-Científica — fidelidade estrita à métrica informada):**  
> *"O modelo atingiu 92% na métrica reportada [CONFIRMAR SE É PRECISÃO OU ACURÁCIA] na avaliação conduzida. Esse resultado indica desempenho favorável no experimento descrito; contudo, a comparação frente a classificadores de referência e a generalização para ambientes industriais dependem de evidências adicionais [INSERIR CONJUNTO DE TESTE, LINHA DE BASE E CITAÇÃO NECESSÁRIA]."*

---

## Documentação e Recursos de Apoio

Para diretrizes detalhadas de aplicação, consulte os manuais na pasta `references/`:
- [Matriz de Resolução de Conflitos: Ciência vs. Humanizer](references/scientific_vs_humanizer_conflicts.md)
- [Diretrizes de Estilo, Norma Culta e Tempos Verbais para TCC](references/academic_style_tcc_guidelines.md)
- [Fidelidade a Fontes, Citações e Integridade Epistêmica](references/source_fidelity_and_citations.md)
- [Catálogo de Clichês e Vícios de IA no Meio Acadêmico](references/ai_academic_cliches_catalog.md)

Script executável (rode via CLI; não carregue `scripts/models.py` no contexto):
- [`scripts/diagnostic_scanner.py`](scripts/diagnostic_scanner.py): scanner CLI determinístico (regras `SCI-001` a `SCI-010`, requer `pydantic>=2.6`, resolvido via `uv run`).