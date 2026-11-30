# Reprodutibilidade, Rastreabilidade Experimental e Relatórios

## Sumário

- [Rastreabilidade entre Código, Dados e Resultados](#rastreabilidade-entre-código-dados-e-resultados)
- [Estrutura Recomendada de EXPERIMENTS.md](#estrutura-recomendada-de-experimentsmd)
- [Checklist de Reprodutibilidade de Projetos Analíticos e de ML](#checklist-de-reprodutibilidade-de-projetos-analíticos-e-de-ml)
- [Padrão de Relatórios em reports/ e Figuras em reports/figures/](#padrão-de-relatórios-em-reports-e-figuras-em-reportsfigures)
- [Governança de Fontes, Licenças e Documentação de Ativos](#governança-de-fontes-licenças-e-documentação-de-ativos)

---

## Rastreabilidade entre Código, Dados e Resultados

Um repositório de dados só é confiável quando qualquer número apresentado em `README.md`, `reports/` ou `EXPERIMENTS.md` pode ser recalculado sem adivinhação. Adote quatro invariantes:

1. **Código corresponde ao texto:** antes de publicar um relatório ou resumo executivo, confira cada métrica principal diretamente nas saídas geradas pelo código atual. Nunca atualize uma tabela manualmente deixando o resumo executivo com números antigos.
2. **Cada resultado cita sua origem:** associe toda métrica relevante ao comando CLI executado (`uv run ...`), ao hash de commit Git, à versão ou manifesto SHA-256 dos dados e às seeds utilizadas.
3. **Separação entre medida e interpretação:** apresente primeiro o valor observado (com intervalo de confiança ou desvio padrão) e, em seguida, a interpretação de negócio ou hipótese explicativa.
4. **Calibração honesta de afirmações:** restrinja generalizações ao que os dados realmente suportam. Troque afirmações absolutas ("supera em todos os cenários") por escopo verificável ("superou o baseline em 11 de 12 meses de backtest"). Nunca trate resultado de simulação ou backtest histórico como garantia em produção.

---

## Estrutura Recomendada de `EXPERIMENTS.md`

Quando o projeto envolve múltiplas iterações de modelagem, seleção de atributos ou ablações, mantenha `EXPERIMENTS.md` na raiz (ou em `reports/experiments.md`) como registro enxuto e cronológico:

```markdown
# Registro de Experimentos

| ID | Data | Commit | Dataset / SHA-256 | Split | Modelo e Parâmetros | Seed | Comando | Métricas (Val / Holdout + Incerteza) | Decisão |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :--- | :--- | :--- |
| EXP-01 | 2026-11-20 | `a1b2c3d` | `processed/credito/2026_1t` (`sha256:9f8e...`) | `5-fold CV` | `LogReg(C=1.0)` | `42` | `uv run credito train --model logreg --seed 42` | Val AUC `0,812 +- 0,008` | `Baseline` |
| EXP-02 | 2026-11-24 | `d4e5f6a` | `processed/credito/2026_1t` (`sha256:9f8e...`) | `5-fold CV + OOT` | `LightGBM(lr=0.05, max_depth=5)` | `42` | `uv run credito train --model lgbm --seed 42` | Val AUC `0,849 +- 0,006`; Holdout `0,841` | `Promovido` |
```

Regras para o registro:
- Use exclusivamente os status canônicos de decisão: `Baseline`, `Promovido`, `Iterar` ou `Descartado`.
- Inclua experimentos descartados e o motivo do descarte para evitar retrabalho.
- Informe explicitamente o tipo de dispersão reportado (desvio padrão, erro padrão ou intervalo de confiança de 95%) e o número de repetições ou folds.
- Mantenha nomes de modelos e baselines idênticos entre código, tabelas, legendas de gráficos e texto.

---

## Checklist de Reprodutibilidade de Projetos Analíticos e de ML

Use esta lista antes de fechar uma entrega analítica, release de modelo ou relatório em `reports/`:

### Ambiente e Execução
- [ ] Dependências fixadas em `pyproject.toml` e `uv.lock`.
- [ ] Comandos exatos de ponta a ponta documentados no `README.md` (`uv sync`, ingestão, processamento, treino, avaliação e geração de relatórios).
- [ ] Versão do Python e requisitos de hardware relevantes registrados (CPU/GPU, memória e tempo aproximado de execução quando o treino for pesado).

### Dados e Divisões
- [ ] Critério de divisão treino/validação/teste explicitado (temporal, estratificado ou por grupo) sem vazamento de dados futuros.
- [ ] Fontes primárias, data de coleta, recorte e manifesto SHA-256 de `data/raw/` registrados.
- [ ] Tratamento de valores ausentes, outliers e filtros documentado em código versionado.

### Modelagem e Avaliação
- [ ] Hiperparâmetros finais, faixas de busca e critério de seleção documentados.
- [ ] Controle de aleatoriedade (`seed`) configurado de forma explícita em `config.py` ou parâmetro de CLI.
- [ ] Comparação contra baseline claro e honestamente calibrado.
- [ ] Incerteza estatística (desvio padrão, intervalo de confiança ou teste pareado) incluída nas comparações principais.

### Limitações e Riscos
- [ ] Seção explícita de limitações: premissas fortes, condições em que o modelo ou indicador degrada, vieses conhecidos da amostra e escopo fora de cobertura.

---

## Padrão de Relatórios em `reports/` e Figuras em `reports/figures/`

### Qualidade de relatórios técnicos e executivos
- **Estrutura de valor claro:** abra explicitando a pergunta/objetivo (O quê), a evidência empírica que sustenta a conclusão (Por quê) e a implicação prática ou decisão recomendada (E daí).
- **Precisão terminológica:** substitua termos vagos ("performance melhor", "volume grande", "rápido") por grandezas mensuráveis ("redução de 18% na latência p95", "2,4 milhões de registros", "AUC de 0,849").
- **Consistência de nomes:** use exatamente o mesmo identificador para cada variável, métrica e baseline em todas as seções.
- **Unidades e datas padronizadas:** respeite o Sistema Internacional de Unidades com espaço (`10 kg`, `5 s`, `20 ms`) e datas ISO-8601 (`2026-11-29`).

### Qualidade de figuras estáticas (`reports/figures/`)
1. **Formato adequado:** prefira gráficos vetoriais (`.pdf` ou `.svg`) para relatórios e publicações; use `.png` em alta resolução (300–600 DPI) para dashboards, READMEs e apresentações.
2. **Legendas autocontidas:** a legenda deve permitir entender o gráfico sem reler o texto inteiro, explicando eixos, unidades, janela temporal, tipo de barra de erro, tamanho amostral e direção desejável ("menor é melhor" / "maior é melhor").
3. **Acessibilidade visual:** cerca de 8% dos homens têm deficiência na percepção de cores. Use paletas seguras para daltonismo (Okabe-Ito ou Paul Tol), evite combinações vermelho-verde isoladas e diferencie séries também por estilo de linha ou marcador para leitura em escala de cinza.
4. **Limpeza visual:** remova títulos técnicos com sintaxe de código (`dim=25, runs=500, lr=0.001`) dos gráficos finais; converta rótulos para linguagem legível de domínio.
5. **Reprodutibilidade gráfica:** todo gráfico em `reports/figures/` deve ser gerado por código em `src/<package_name>/plots.py` (ou comando CLI dedicado), nunca editado manualmente fora do pipeline.

---

## Governança de Fontes, Licenças e Documentação de Ativos

1. **Documentação de ativos em `references/`:** para cada base externa ou dataset criado pelo projeto, registre em `references/` um dicionário de dados e uma ficha técnica curta (*datasheet* ou *model card*) contendo origem, URL oficial, data de coleta, licença/termos de uso, granularidade, limitações e restrições de privacidade (LGPD/dados pessoais).
2. **Respeito a licenças e termos de serviço:** nunca incorpore bases externas em `data/external/` ou `data/raw/` sem registrar licença, atribuição e versão.
3. **Zero fabricação de citações ou metadados:** ao citar artigos, normas, relatórios oficiais ou documentação externa em `docs/` e `reports/`, verifique a existência real da fonte (DOI, URL oficial, API pública ou documento local em `references/`). Quando uma referência não puder ser confirmada no momento, marque explicitamente `[VERIFICAR FONTE]` e informe a pendência ao usuário em vez de inventar autores, anos ou links.
4. **Separação de escopo com escrita acadêmica:** esta skill governa a arquitetura, reprodutibilidade e relatórios técnicos do projeto de dados. Caso o objetivo seja redigir ou revisar um TCC, dissertação ou artigo científico em normas acadêmicas, utilize a skill `scientific-writing`.
