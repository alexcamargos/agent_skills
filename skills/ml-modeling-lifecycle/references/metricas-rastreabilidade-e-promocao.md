# Métricas, Calibração, Rastreabilidade e Portão de Promoção

## Sumário

- [1. Escada de Baselines](#1-escada-de-baselines)
- [2. Matriz de Métricas por Tipo de Problema](#2-matriz-de-métricas-por-tipo-de-problema)
- [3. Calibração Probabilística e Ajuste de Limiar](#3-calibração-probabilística-e-ajuste-de-limiar)
- [4. Rastreabilidade e Reprodutibilidade Experimental](#4-rastreabilidade-e-reprodutibilidade-experimental)
- [5. Análise de Erros, Explicabilidade e Portão de Promoção](#5-análise-de-erros-explicabilidade-e-portão-de-promoção)

---

## 1. Escada de Baselines

Avance em degraus verificáveis usando exatamente o mesmo split, o mesmo hash de dataset e as mesmas métricas em todos os degraus:

1. **Degrau 0 — Piso trivial ou de domínio:**
   - Classificação: `DummyClassifier(strategy="prior")` (ou regra operacional atual de negócio).
   - Regressão: `DummyRegressor(strategy="median")` ou média do treino.
   - Séries temporais: persistência ($y_t = y_{t-1}$) ou média sazonal ($y_t = y_{t-s}$).
2. **Degrau 1 — Baseline interpretável rápido:**
   - `LogisticRegression`, `Ridge` / `Lasso` ou árvore de decisão rasa dentro do `Pipeline` completo.
   - Serve para validar ponta a ponta o código de treino, a sanidade do pré-processamento e a ausência de vazamento grosseiro.
3. **Degrau 2 — Modelos não lineares fortes:**
   - Gradient boosting (`LightGBM`, `XGBoost`, `CatBoost`, `HistGradientBoosting`) ou arquitetura neural (`PyTorch`) justificada pela modalidade dos dados (texto, imagem, sequência, grande volume).
4. **Degrau 3 — Ajuste fino, calibração e engenharia incremental:**
   - Só justifica entrar se cada adição (nova feature, tuning ou ensemble) demonstrar ganho real acima da variabilidade entre folds do degrau anterior.

---

## 2. Matriz de Métricas por Tipo de Problema

| Tipo de problema | Métrica primária recomendada | Métricas complementares | Armadilha a evitar |
| :--- | :--- | :--- | :--- |
| Classificação binária desbalanceada (fraude, inadimplência, churn) | `PR-AUC` (Average Precision) | `F1`/`Fbeta` no limiar calibrado, `ROC-AUC`, `Brier Score`, `Log-Loss`, Recall@K | Usar acurácia isolada ou limiar fixo `0.5` sem considerar prevalência e custo |
| Classificação binária balanceada | `ROC-AUC` ou `F1` | `Log-Loss`, `Brier Score`, matriz de confusão | Ignorar qualidade probabilística quando scores alimentam decisões |
| Classificação multiclasse | `Macro-F1` (classes raras relevantes) ou `Log-Loss` | `Weighted-F1`, matriz de confusão normalizada por classe | Ocultar colapso de classes minoritárias atrás de `Micro-F1` ou acurácia global |
| Regressão com outliers relevantes | `MAE` ou `Huber Loss` | `RMSE`, `MedAE`, `R2` | Otimizar apenas `RMSE` quando erros extremos distorcem a média |
| Regressão penalizando grandes desvios | `RMSE` | `MAE`, `MAPE`/`sMAPE` (apenas se alvo > 0), análise de resíduos | Usar `MAPE` com valores reais iguais ou próximos de zero |
| Previsão de intervalos / quantis | `Pinball Loss` | Cobertura empírica do intervalo e largura média | Avaliar apenas erro pontual quando o risco assimétrico importa |
| Séries temporais | `MASE` (escala relativa ao baseline sazonal) | `MAE`/`RMSE` por horizonte (`h=1..H`), viés médio (*bias*) | Agregar horizontes curtos e longos sem desdobramento |

### Dispersão e significância

- Reporte sempre **média ± desvio padrão** entre folds (ex.: `PR-AUC 0,642 ± 0,019` em 5 folds) ou **intervalo de confiança de 95% via bootstrap** no holdout.
- Em validação temporal, reporte também o **pior corte/safra** (mínimo ou P10) para evidenciar estabilidade sob mudança de regime.

---

## 3. Calibração Probabilística e Ajuste de Limiar

Quando a saída do modelo representa risco ou probabilidade de evento, discriminação alta (`ROC-AUC`/`PR-AUC`) não garante probabilidades confiáveis.

1. **Diagnostique a calibração antes de operar:**
   - Calcule `Brier Score`, `Log-Loss` e plote a curva de calibração (`calibration_curve` em `src/<package_name>/plots.py` -> `reports/figures/`).
   - Compare probabilidade média prevista versus taxa empírica observada em cada bin (ECE — *Expected Calibration Error*).
2. **Calibre sem vazar o treino:**
   - Aplique `CalibratedClassifierCV` com método `sigmoid` (Platt scaling, preferível em amostras menores ou curvas sigmoides) ou `isotonic` (preferível com amostras maiores para evitar sobreajuste), ajustado em folds distintos ou split de calibração dedicado.
3. **Escolha o limiar na validação, nunca no teste:**
   - Defina o limiar maximizando o critério de negócio (custo explícito $C_{\text{FP}} \cdot \text{FP} + C_{\text{FN}} \cdot \text{FN}$, restrição de precisão mínima, capacidade operacional Top-K ou `Fbeta`) sobre previsões *out-of-fold* da validação.
   - Congele o limiar escolhido e aplique-o uma única vez no conjunto de teste holdout.

---

## 4. Rastreabilidade e Reprodutibilidade Experimental

### Controle mínimo de aleatoriedade

Centralize `DEFAULT_RANDOM_SEED` em `src/<package_name>/config.py` (alinhado ao scaffold de `data-project-architecture`) e propague explicitamente para:

- `random.seed(seed)` e `numpy.random.default_rng(seed)` / `numpy.random.seed(seed)`;
- `random_state=seed` em divisores e estimadores `scikit-learn`/boosting;
- `torch.manual_seed(seed)`, `torch.cuda.manual_seed_all(seed)` e `torch.use_deterministic_algorithms(True)` quando a arquitetura permitir.

### Campos obrigatórios de registro (`EXPERIMENTS.md` ou MLflow)

Cada execução relevante (incluindo tentativas descartadas) deve seguir o schema unificado de 10 colunas de `EXPERIMENTS.md` (compartilhado com `data-project-architecture`):

```markdown
| ID | Data | Commit | Dataset / SHA-256 | Split | Modelo e Parâmetros | Seed | Comando | Métricas (Val / Holdout + Incerteza) | Decisão |
```

| Campo | Descrição | Exemplo |
| :--- | :--- | :--- |
| `ID` (`experiment_id`) | Identificador único sequencial ou Run ID do MLflow | `EXP-04` / `mlflow:8c1f2a` |
| `Data` (`date`) | Data ISO-8601 da execução | `2026-11-29` |
| `Commit` (`git_commit`) | Hash curto do commit que produziu o resultado | `b7a4c12` |
| `Dataset / SHA-256` (`dataset_ref`) | Caminho lógico e hash SHA-256 do dataset em `data/processed/` | `processed/credito/2026_1t (sha256:9f8e...)` |
| `Split` (`split_scheme`) | Estratégia de validação, número de folds e embargo/grupo | `TimeSeriesSplit(5, gap=90d) + OOT 2026-04` |
| `Modelo e Parâmetros` (`model_and_params`) | Família do modelo, pré-processamento e hiperparâmetros | `LightGBM(lr=0.05, max_depth=5, n_estimators=400)` |
| `Seed` (`seed`) | Valor de `DEFAULT_RANDOM_SEED` usado na execução | `42` |
| `Comando` (`command`) | Comando CLI reproduzível que gerou o resultado | `uv run credito train --model lgbm --seed 42` |
| `Métricas (Val / Holdout + Incerteza)` | Métrica primária + auxiliares + dispersão (holdout apenas no candidato congelado) | `Val PR-AUC 0,684 +- 0,014; Holdout 0,671 (IC95% 0,649-0,692)` |
| `Decisão` (`decision`) | Status canônico (`Baseline`, `Promovido`, `Iterar`, `Descartado`) e justificativa | `Promovido: +0,072 PR-AUC vs. LogReg, calibrado` |

Ao usar MLflow (ou tracker equivalente), logue `params`, `metrics`, tags de linhagem (`git_commit`, `dataset_sha256`, `split_scheme`) e artefatos diagnósticos (curva PR, curva de calibração, matriz de confusão e tabela de erros) na mesma execução, espelhando o resumo decisório em `EXPERIMENTS.md` ou `reports/`.

---

## 5. Análise de Erros, Explicabilidade e Portão de Promoção

### Análise de erros obrigatória

Antes de aprovar qualquer candidato, audite onde o modelo falha:

1. **Desempenho fatiado (*slice analysis*):** calcule a métrica primária por safra temporal, segmento de negócio, faixa de valor do alvo e grupos relevantes para detectar degradação localizada mascarada pela média global.
2. **Inspeção qualitativa dos piores erros:** liste os top-20 falsos positivos de maior confiança, top-20 falsos negativos ou maiores resíduos absolutos. Classifique a causa (ruído de rótulo, falta de feature de domínio, categoria rara, mudança de regime ou erro de contrato).
3. **Verificação de resíduos (regressão):** cheque viés sistemático (resíduo médio diferente de zero), heterocedasticidade e autocorrelação temporal dos erros.

### Explicabilidade e checagem de sanidade

- Prefira **importância por permutação** (`permutation_importance`) calculada no conjunto de validação em vez de importância por impureza de árvore (que favorece variáveis contínuas ou de alta cardinalidade).
- Complemente com **SHAP** (ou coeficientes padronizados em modelos lineares) para checar direção do efeito e coerência com o domínio.
- Se uma variável inesperada ou administrativa dominar o topo de importância, interrompa a promoção e reexecute a auditoria de *target leakage*.

### Checklist do Portão de Promoção

Só serialize o artefato final em `models/` e recomende promoção quando todos os critérios abaixo passarem:

- [ ] Contrato de dados validado sobre dados reais com hash SHA-256 registrado (sem dados sintéticos não autorizados).
- [ ] Pipeline encapsulado sem vazamento e testado em `pytest` (incluindo verificação de split e formato de inferência).
- [ ] Superação consistente do baseline (Degrau 0 e Degrau 1) acima da banda de variação entre folds e no holdout final.
- [ ] Calibração probabilística (quando aplicável) verificada via Brier/Log-Loss e diagrama de confiabilidade; limiar congelado na validação.
- [ ] Análise de erros por fatia sem degradação crítica em safras recentes ou segmentos prioritários.
- [ ] Importância por permutação / SHAP revisada contra vazamento residual e plausibilidade de domínio.
- [ ] Experimento reproduzível registrado em `EXPERIMENTS.md` ou tracker (seed, commit, hiperparâmetros, comando CLI e limitações conhecidas).
