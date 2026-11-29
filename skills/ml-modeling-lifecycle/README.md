# ML Modeling Lifecycle

<!-- AGENT_TRUST_HUB_BADGE_START -->
[![Agent Trust Hub: SAFE](https://img.shields.io/badge/Agent_Trust_Hub-SAFE-brightgreen?logo=shield)](https://ai.gendigital.com/skill-scanner)
<!-- AGENT_TRUST_HUB_BADGE_END -->

Skill agnóstica de plataforma para conduzir o ciclo de modelagem de machine learning sobre dados reais com contrato explícito, prevenção estrutural de vazamento, validação rigorosa, rastreabilidade experimental e análise de erros antes da promoção.

## Escopo e Complementaridade

`ml-modeling-lifecycle` opera em complemento direto à `data-project-architecture`, sem duplicar regras de diretórios Medallion (`raw -> interim -> processed`), particionamento por contexto ou empacotamento CCDS v2:

- **Integridade empírica e contrato de dados:** validação explícita de schema, tipos, nulos, faixas e duplicatas (Pandera ou validação explícita) apenas sobre dados reais; dados sintéticos ou mockados ficam restritos a `tests/` (salvo exceção expressa registrada nos metadados).
- **EDA direcionada a hipótese:** diagnóstico do alvo, desbalanceamento, outliers, cardinalidade, correlações e auditoria prévia de *target leakage*.
- **Validação sem vazamento:** divisão antes de qualquer pré-processamento (`TimeSeriesSplit` / corte temporal, `StratifiedKFold`, `GroupKFold`/`StratifiedGroupKFold`), com transformações encapsuladas em `Pipeline`/`ColumnTransformer` (`scikit-learn`) ou fluxo equivalente em `PyTorch`.
- **Baseline primeiro e avaliação rigorosa:** comparação progressiva a partir de baselines simples usando métricas e calibração aderentes ao problema (`PR-AUC`, `F1`, `Brier`, `MAE`/`RMSE`/`MAPE`, `MASE`) com dispersão entre folds ou intervalos de confiança.
- **Rastreabilidade e promoção:** seeds fixas, registro em `EXPERIMENTS.md` ou tracker (ex.: MLflow) vinculado a commit e hash SHA-256 do dataset, análise de erros por fatia e explicabilidade (importância por permutação / SHAP) antes de promover o modelo.

## Estrutura da Skill

- [`SKILL.md`](SKILL.md): metodologia passo a passo, mapa de complementaridade com `data-project-architecture`, regras obrigatórias e formato de saída.
- [`references/contratos-eda-e-validacao.md`](references/contratos-eda-e-validacao.md): contratos com Pandera, roteiro de EDA, catálogo de *target leakage*, matriz de splits e padrões de pipeline em `scikit-learn` e `PyTorch`.
- [`references/metricas-rastreabilidade-e-promocao.md`](references/metricas-rastreabilidade-e-promocao.md): escada de baselines, matriz problema-métrica, calibração probabilística, rastreabilidade (`EXPERIMENTS.md`/MLflow), análise de erros e portão de promoção.
- [`evals.json`](evals.json): casos positivos e negativos de ativação e comportamento esperado.
