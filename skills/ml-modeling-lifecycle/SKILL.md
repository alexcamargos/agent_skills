---
name: ml-modeling-lifecycle
description: >-
  Conduz o ciclo rigoroso de modelagem de machine learning sobre dados reais:
  contratos de dados (Pandera ou validação explícita), EDA direcionada a
  hipótese com detecção de target leakage, splits sem vazamento encapsulados
  em pipelines (scikit-learn ou PyTorch), baseline primeiro, métricas e
  calibração aderentes ao problema, rastreabilidade de experimentos e análise
  de erros antes da promoção. Complementa data-project-architecture sem
  duplicar regras Medallion ou CCDS v2. Use ao projetar, implementar ou
  revisar EDA, engenharia de atributos, validação cruzada, treino, avaliação,
  calibração ou promoção de modelos preditivos.
---

# ML Modeling Lifecycle

Guia operacional agnóstico de plataforma para conduzir modelagem supervisionada e séries temporais com rigor empírico, prevenção estrutural de vazamento de dados (*data leakage*) e rastreabilidade completa de experimentos.

Esta skill é estritamente complementar à `data-project-architecture`. Regras de diretórios Medallion (`raw -> interim -> processed`), particionamento por contexto, `pyproject.toml`/`uv`, `.gitignore` e manifestos de coleta permanecem sob `data-project-architecture`; aqui estão apenas as decisões de validação de dados, exploração, divisão, treino, avaliação, explicabilidade e promoção de modelos.

---

## Quando Usar

- Validar contratos de dados antes de iniciar EDA, seleção de atributos ou treino de modelos.
- Conduzir EDA orientada a hipótese para diagnosticar alvo, desbalanceamento, outliers, cardinalidade, correlações e risco de *target leakage*.
- Definir estratégia de divisão treino/validação/teste e encapsular pré-processamento em `Pipeline`/`ColumnTransformer` (`scikit-learn`) ou fluxo equivalente em `PyTorch`.
- Estabelecer baseline simples, escolher métricas e calibração probabilística compatíveis com o problema e comparar candidatos com dispersão entre folds.
- Registrar experimentos de forma reproduzível (`EXPERIMENTS.md` ou tracker como MLflow) e executar análise de erros e explicabilidade antes de promover um modelo.

**Quando não ativar:**

- Criar scaffolding de pastas Medallion, reorganizar repositório CCDS v2, configurar `pyproject.toml`/`uv` ou gerar manifestos de `data/raw/` (usar `data-project-architecture`).
- Auditar lint, tipagem estática ou migrar `unittest` para `pytest` fora de um fluxo de modelagem (usar `python-quality-audit`).
- Diagnosticar gargalos de CPU, vazamentos de memória, bloqueios de I/O ou estruturar benchmarks de runtime em Python fora da decisão estatística (usar `python-performance-optimization`, combinando com esta skill quando o treino ou inferência exigir otimização sem alterar métricas nem contratos).
- Escrever ou revisar artigos acadêmicos, dissertações ou normas ABNT (usar `scientific-writing`).

---

## Mapa de Complementaridade com `data-project-architecture`

Respeite os destinos definidos em `data-project-architecture` sem recriar pastas paralelas:

| Etapa do ciclo de modelagem | Onde o artefato vive no repositório |
| :--- | :--- |
| Validação de contrato, EDA diagnóstica e engenharia de atributos | Leitura de `data/interim/` (Silver), nunca `data/raw/` direto na modelagem |
| Treino, validação, avaliação final e inferência de modelos | Leitura obrigatória de `data/processed/` (Gold) com manifesto SHA-256 |
| Schemas Pandera / validadores de contrato | `src/<package_name>/ingestion/` e dicionários em `references/` |
| EDA exploratória interativa | `notebooks/` (funções reutilizáveis promovidas para `src/<package_name>/features/`) |
| Pré-processamento, encoding e `ColumnTransformer` | `src/<package_name>/features/` |
| Splits, treino, calibração, avaliação e análise de erros | `src/<package_name>/models/` |
| Seeds (`DEFAULT_RANDOM_SEED`), datas de corte e hiperparâmetros fixos | `src/<package_name>/config.py` |
| Curvas diagnósticas (PR, calibração, resíduos, SHAP) | `src/<package_name>/plots.py` gravando em `reports/figures/` |
| Modelos serializados e metadados do candidato | `models/` (pesos e binários pesados fora do Git) |
| Comparativo de execuções e decisão de promoção | `EXPERIMENTS.md` (schema unificado de 10 colunas) ou MLflow e `reports/` |
| Fixtures sintéticas e stubs de teste | Exclusivamente em `tests/` (`pytest` e `pytest-mock`) |

> **Composição opcional com `sdd-pipeline`:** em repositórios conduzidos por fatias verticais SDD (`docs/spec.md` e `docs/tasks.md`), combine as fases desta skill diretamente com `PLAN`, `TEST`, `IMPLEMENT` e `VERIFY` de `sdd-pipeline`.

---

## Metodologia Passo a Passo

Execute as cinco fases na ordem abaixo. Só avance para a fase seguinte quando o portão de saída da fase atual estiver verificado.

### 1. Integridade Empírica e Contrato de Dados

1. **Verifique a origem real dos dados:** use `data/interim/` para validação de contrato, EDA e engenharia de atributos, e consuma exclusivamente `data/processed/` no treino, avaliação e inferência. Registre caminho, recorte temporal e hash SHA-256 do dataset (usando o manifesto SHA-256 de `data-project-architecture` sobre `data/processed/` ou o comando portável `python -c "import hashlib, pathlib; print(hashlib.sha256(pathlib.Path('<arquivo>').read_bytes()).hexdigest())"`).
2. **Aplique validação explícita de contrato antes da EDA ou do treino:** defina um schema (`pandera.DataFrameModel`/`DataFrameSchema` ou validação explícita com exceções específicas de domínio) cobrindo nomes de colunas, tipos, nulidade permitida, faixas/domínios, unicidade de chaves primárias, duplicatas e monotonicidade temporal quando houver data de referência.
3. **Falhe cedo com contexto:** qualquer violação de contrato deve interromper o pipeline com mensagem clara de coluna, regra e contagem de violações. Não silencie falhas com captura genérica (`except Exception: pass`).
4. **Bloqueie dados fabricados em produção:** é proibido usar dados sintéticos, aproximados ou mockados em EDA, treino, avaliação ou relatórios reais. Mocks e fixtures artificiais ficam restritos a `tests/`. Caso o usuário declare exceção legítima (simulação de Monte Carlo, *stress test*, anonimização ou *data augmentation* controlada), registre o escopo, o gerador e a seed nos metadados do experimento, em `EXPERIMENTS.md` e no relatório final.

### 2. EDA Direcionada a Hipótese e Caça a Vazamento

1. **Formule hipóteses antes de plotar:** defina unidade de observação, horizonte de previsão, instante exato de disponibilidade de cada variável (*decision time*) e hipóteses testáveis ligadas ao problema.
2. **Diagnostique alvo e atributos sobre dados reais:**
   - Distribuição do alvo: prevalência de classes, assimetria, inflação de zeros, caudas pesadas e mudanças entre safras.
   - Qualidade estrutural: taxa e padrão de nulos (verificar se a ausência carrega sinal), outliers (distinguir erro de medição de evento extremo real), alta cardinalidade em categóricas e categorias raras.
   - Dependências: correlações lineares/não lineares, colinearidade forte e estabilidade temporal das distribuições (*drift* entre períodos).
3. **Execute auditoria de *target leakage* antes de modelar:**
   - Sinalize colunas geradas após o evento-alvo (*post-outcome*), campos de liquidação/encerramento, IDs sequenciais correlacionados ao tempo ou rótulo e agregações construídas com janelas futuras.
   - Investigue imediatamente qualquer atributo com correlação extrema ou poder preditivo suspeito em modelo univariado.
   - Consulte a lista de padrões de vazamento e o contrato de EDA em [`references/contratos-eda-e-validacao.md`](references/contratos-eda-e-validacao.md).

### 3. Estratégia de Validação Sem Vazamento

1. **Divida antes de qualquer transformação:** separe treino, validação e teste holdout **antes** de ajustar imputadores, escaladores, encoders, seletores de atributos, redução de dimensionalidade ou reamostragem.
2. **Escolha o divisor conforme a dependência dos dados:**
   - **Séries temporais, dados financeiros ou safras datadas:** corte temporal estrito (*out-of-time* holdout) + `TimeSeriesSplit` (janela expansiva ou deslizante com *embargo*/*gap* igual ao horizonte de maturação do rótulo). Nunca faça shuffle aleatório.
   - **Entidades repetidas** (múltiplas linhas por cliente, paciente, loja ou dispositivo): `GroupKFold` ou `StratifiedGroupKFold` (combinado com corte temporal se houver eixo tempo).
   - **Dados tabulares i.i.d. com desbalanceamento:** `StratifiedKFold`.
   - **Dados tabulares i.i.d. contínuos:** `KFold` ou estratificação por quantis do alvo.
3. **Encapsule o pré-processamento dentro do pipeline:**
   - Em `scikit-learn`: use `Pipeline` + `ColumnTransformer` (ou `imblearn.pipeline.Pipeline` se houver reamostragem exclusivamente no fold de treino) para que `fit()` rode apenas no treino e `transform()` na validação/teste.
   - Em `PyTorch`: calcule médias, desvios, quantis, vocabulários e mapeamentos apenas sobre o `Dataset` de treino; passe estatísticas congeladas para validação e teste; alterne explicitamente `model.train()` e `model.eval()` com `torch.inference_mode()` na avaliação e mantenha `shuffle=False` em validação/teste e séries temporais.
4. **Preserve o conjunto de teste intocado:** ajuste hiperparâmetros, seleção de atributos e limiar de decisão apenas na validação cruzada ou split de validação. Avalie no teste holdout somente o candidato final congelado.

### 4. Baseline Primeiro e Avaliação Rigorosa

1. **Estabeleça um piso simples antes de modelos complexos:**
   - **Piso trivial / domínio:** `DummyClassifier`, `DummyRegressor`, heurística de negócio ou baseline de persistência/sazonalidade ($y_{t-1}$ / $y_{t-s}$) em séries temporais.
   - **Baseline interpretável:** modelo linear regularizado (`LogisticRegression`, `Ridge`) ou árvore rasa com parâmetros padrão dentro do mesmo pipeline e esquema de validação.
2. **Selecione métricas aderentes ao problema e ao custo de erro:**
   - **Classificação desbalanceada, fraude, risco ou churn:** `PR-AUC` (Average Precision) como métrica primária de discriminação, `F1`/`Fbeta` ou custo esperado no limiar ajustado na validação, `ROC-AUC` complementar, `Brier Score` e `Log-Loss` para qualidade probabilística. Não use acurácia isolada para decidir modelos em classes desbalanceadas.
   - **Probabilidades usadas em decisão ou risco:** verifique curva de calibração (diagrama de confiabilidade / ECE) e aplique calibração pós-treino (`CalibratedClassifierCV` com método `sigmoid` ou `isotonic` conforme volume) fora do conjunto usado para ajustar o estimador base.
   - **Regressão:** `MAE`, `RMSE` e `MAPE`/`sMAPE` (evitando `MAPE` quando o alvo admite valores nulos ou próximos de zero), ou `Pinball Loss` para previsões quantílicas.
   - **Séries temporais:** `MASE` e `MAE`/`RMSE` estratificados por horizonte de previsão.
3. **Reporte incerteza e estabilidade:** apresente média e desvio padrão entre folds, intervalo de confiança por bootstrap ou desempenho por safra temporal. Uma diferença dentro da banda de ruído entre folds não justifica aumentar complexidade.
4. Consulte a matriz completa de métricas, calibração e escolha de limiar em [`references/metricas-rastreabilidade-e-promocao.md`](references/metricas-rastreabilidade-e-promocao.md).

### 5. Rastreabilidade, Explicabilidade e Portão de Promoção

1. **Garanta reprodutibilidade integral:** fixe seeds (`random`, `numpy`, `random_state`, `torch.manual_seed` e modo determinístico quando aplicável) em `src/<package_name>/config.py` ou parâmetro de CLI, vinculando cada execução ao commit Git, comando `uv run ...` e hash SHA-256 do dataset.
2. **Registre cada iteração (incluindo descartes):** grave parâmetros, esquema de validação, métricas com dispersão, tempo de treino e decisão em `EXPERIMENTS.md` ou tracker (ex.: MLflow). Nunca promova resultados sem histórico comparável contra o baseline.
3. **Execute análise de erros antes de promover:**
   - Avalie desempenho fatiado por safras temporais, subgrupos críticos, faixas de valor do alvo e regiões de alta/baixa confiança.
   - Inspecione os piores falsos positivos, falsos negativos ou maiores resíduos para identificar falhas sistemáticas, lacunas de atributos ou erros de rotulagem.
4. **Verifique explicabilidade e sanidade de domínio:** aplique importância por permutação (*permutation importance*) no conjunto de validação, valores SHAP ou coeficientes padronizados. Confirme se os principais sinais fazem sentido no domínio e não escondem vazamento residual.
5. **Aplique o portão de promoção:** só serialize o candidato em `models/` e recomende adoção se o modelo superar o baseline de forma consistente entre folds/safras, mantiver calibração aceitável, não degradar fatias críticas e atender restrições de latência e manutenção.

---

## Regras e Boas Práticas

- **Zero vazamento estrutural:** jamais execute `fit_transform` antes do split ou use o conjunto de teste holdout para escolher hiperparâmetros ou limiar de decisão.
- **Zero dados sintéticos fora de `tests/`:** toda métrica, curva ou conclusão de modelagem deve vir de dados reais e verificáveis, salvo exceção expressa do usuário documentada nos metadados e relatórios.
- **Complexidade justificada por evidência:** nunca introduza modelos pesados, ensembles ou buscas extensas sem demonstrar ganho consistente sobre o baseline dentro do mesmo protocolo de validação.
- **Calibração antes de limiar:** em problemas de probabilidade ou risco, avalie Brier/Log-Loss e diagrama de confiabilidade antes de fixar cortes operacionais.
- **Código reproduzível no pacote:** valide o pipeline final por execução limpa em `src/<package_name>/` com testes em `pytest` cobrindo contrato de schema, invariância contra vazamento e formato de predição.

---

## Formato de Saída

Ao concluir uma etapa ou ciclo completo de modelagem, entregue um resumo estruturado contendo:

1. **Contrato e Origem dos Dados:** caminho (`data/interim/` ou `data/processed/`), hash SHA-256, tamanho amostral, regras validadas e status de integridade empírica (confirmando ausência de dados sintéticos ou registrando exceção autorizada).
2. **Achados da EDA e Auditoria de Vazamento:** distribuição/prevalência do alvo, principais anomalias tratadas e colunas removidas ou sinalizadas por risco de *target leakage*.
3. **Protocolo de Validação e Pipeline:** divisor escolhido (`TimeSeriesSplit`, `StratifiedGroupKFold`, `StratifiedKFold` etc.), horizonte/embargo (se temporal) e etapas encapsuladas em `Pipeline`/`ColumnTransformer` ou `PyTorch`.
4. **Comparativo Baseline vs. Candidatos:** tabela com identificador do experimento, seed, dataset hash, métrica primária, métricas auxiliares/calibração e dispersão entre folds/safras.
5. **Análise de Erros, Explicabilidade e Decisão:** desempenho em fatias críticas, principais sinais de importância/SHAP, limitações conhecidas e veredito do portão de promoção (`Baseline`, `Promovido`, `Iterar` ou `Descartado`), com registro atualizado em `EXPERIMENTS.md` ou tracker.

---

## Recursos de Apoio

- [`references/contratos-eda-e-validacao.md`](references/contratos-eda-e-validacao.md): validação com Pandera e verificações explícitas, roteiro de EDA orientada a hipótese, catálogo de *target leakage*, matriz de escolha de split e padrões sem vazamento em `scikit-learn` e `PyTorch`.
- [`references/metricas-rastreabilidade-e-promocao.md`](references/metricas-rastreabilidade-e-promocao.md): escada de baselines, matriz problema-métrica, calibração probabilística e escolha de limiar, modelo de registro (`EXPERIMENTS.md` e MLflow), análise de erros, explicabilidade e checklist do portão de promoção.
