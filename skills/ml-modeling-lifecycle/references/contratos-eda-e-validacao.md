# Contratos de Dados, EDA Direcionada a Hipótese e Validação Sem Vazamento

## Sumário

- [1. Contrato de Dados e Integridade Empírica](#1-contrato-de-dados-e-integridade-empírica)
- [2. Roteiro de EDA Direcionada a Hipótese](#2-roteiro-de-eda-direcionada-a-hipótese)
- [3. Catálogo de Vazamento de Alvo (Target Leakage)](#3-catálogo-de-vazamento-de-alvo-target-leakage)
- [4. Matriz de Escolha de Split](#4-matriz-de-escolha-de-split)
- [5. Encapsulamento em Pipelines (scikit-learn e PyTorch)](#5-encapsulamento-em-pipelines-scikit-learn-e-pytorch)

---

## 1. Contrato de Dados e Integridade Empírica

Antes de calcular qualquer estatística exploratória ou ajustar modelos, valide o dataset de entrada (`data/interim/` ou `data/processed/`) contra um contrato versionado em `src/<package_name>/ingestion/` (e documentado em `references/`).

### Dimensões obrigatórias do contrato

| Dimensão | O que verificar | Ação em caso de falha |
| :--- | :--- | :--- |
| Schema e tipos | Colunas obrigatórias presentes, `dtypes` esperados, sem colunas surpresa críticas | Interromper com `SchemaError` ou `ValueError` detalhado |
| Domínio e faixas | Valores numéricos dentro de limites físicos/de negócio (ex.: idade >= 0, taxa em `[0, 1]`) | Registrar contagem e bloquear treino até saneamento em `interim/` |
| Nulidade | Taxa de nulos por coluna abaixo do teto esperado; alvo sem nulos no treino | Falhar se o alvo tiver nulos ou se chave obrigatória faltar |
| Unicidade e duplicatas | Chave primária ou par `(entidade, timestamp)` único; zero linhas duplicadas exatas | Investigar junção (*join*) geradora de multiplicação antes de deduplicar |
| Integridade temporal | Datas válidas, fuso coerente, ausência de datas futuras impossíveis | Bloquear pipeline e auditar ingestão |
| Proveniência empírica | Hash SHA-256 do arquivo de entrada e origem real rastreável | Proibir execução se houver dados fabricados fora de `tests/` |

### Exemplo conciso com Pandera

```python
"""Contrato de entrada para modelagem de risco de crédito."""

import pandera.pandas as pa
from pandera.typing import Series


class CreditDatasetSchema(pa.DataFrameModel):
    """Schema validado do dataset analítico em data/processed/."""

    customer_id: Series[str] = pa.Field(nullable=False)
    reference_date: Series[pa.DateTime] = pa.Field(nullable=False)
    income_brl: Series[float] = pa.Field(ge=0.0, nullable=True)
    utilization_ratio: Series[float] = pa.Field(ge=0.0, le=5.0, nullable=True)
    default_90d: Series[int] = pa.Field(isin=[0, 1], nullable=False)

    class Config:
        strict = False
        coerce = False
```

Quando Pandera não estiver nas dependências do projeto, escreva uma função pura `validate_training_contract(df)` que valide as mesmas invariantes e lance `ValueError` com lista consolidada das violações encontradas. Nunca capture `Exception` de forma genérica para continuar o treino com dados corrompidos.

### Exceção controlada para dados sintéticos

Dados sintéticos em produção só são permitidos quando o usuário declara explicitamente o objetivo (ex.: simulação de Monte Carlo, *stress test* de cauda, anonimização ou *augmentation* controlada). Nesse caso, registre nos metadados do experimento e em `EXPERIMENTS.md`:

- Motivação e solicitação expressa do usuário.
- Fração exata de registros reais versus sintéticos.
- Gerador, parâmetros estatísticos e seed utilizados.
- Garantia de que a validação e o conjunto de teste holdout permanecem 100% sobre dados reais.

---

## 2. Roteiro de EDA Direcionada a Hipótese

Evite gerar gráficos descritivos sem pergunta. Conduza a EDA em quatro blocos objetivos:

1. **Definição operacional da tarefa:** registre qual decisão o modelo apoia, a unidade de previsão (transação, cliente-mês, série diária), o horizonte de predição e o instante exato de corte em que as features existem em produção.
2. **Anatomia do alvo:**
   - Classificação: proporção de cada classe por safra/período, prevalência da classe positiva e estabilidade da definição do rótulo ao longo do tempo.
   - Regressão: média, mediana, quartis, P99, proporção de zeros e necessidade de transformação (ex.: `log1p` com cuidado na reconversão de erro).
3. **Perfil das features:**
   - **Nulos:** calcule percentual de nulos por coluna e por safra; verifique se a taxa do alvo muda drasticamente quando a coluna é nula (indício de *missingness* informativa -> criar indicador explícito `add_indicator=True`).
   - **Outliers:** compare percentis (P01, P50, P99, P99.9); separe erro de coleta (ex.: renda negativa) de cauda real do fenômeno.
   - **Cardinalidade:** conte valores distintos em variáveis categóricas e o percentual de cobertura das top-K categorias; avalie risco de categorias inéditas em validação/teste (`handle_unknown="ignore"` ou agrupamento de raras).
   - **Correlações e redundância:** inspecione matriz de correlação (Pearson/Spearman) e informação mútua no conjunto de treino, nunca no conjunto completo após o split final.
4. **Estabilidade entre recortes:** compare distribuições das variáveis principais entre janelas temporais ou grupos para antecipar *covariate shift* e *concept drift*.

---

## 3. Catálogo de Vazamento de Alvo (Target Leakage)

Verifique sistematicamente os cinco mecanismos clássicos antes de treinar qualquer modelo:

| Tipo de vazamento | Exemplo concreto | Como detectar na EDA / revisão | Correção |
| :--- | :--- | :--- | :--- |
| Atributo pós-evento (*post-outcome*) | Coluna `data_cancelamento`, `motivo_bloqueio` ou `dias_em_atraso_apos_corte` usada para prever churn/inadimplência | Checar timestamp de criação do campo vs. momento da decisão; AUC univariada suspeita (> 0,95) | Remover o atributo ou reconstruir o estado estritamente antes do corte |
| Vazamento temporal (*look-ahead*) | Média móvel centrada, normalização com máximo do período inteiro ou join sem filtro `ts_feature <= ts_decisao` | Inspecionar queries/agregações; queda abrupta de métrica ao trocar CV aleatória por corte temporal | Usar agregações causais (*point-in-time join*, janelas estritamente passadas) |
| Vazamento de pré-processamento | `StandardScaler().fit_transform(X)`, imputação global ou seleção de features antes do split | Revisar ordem do código: qualquer `.fit()` antes do split é violação | Encapsular tudo em `Pipeline` / `ColumnTransformer` ajustado por fold |
| Vazamento de grupo / entidade | Mesmo cliente, paciente ou documento presente no treino e na validação | Conferir interseção de IDs entre folds (`set(train_ids) & set(val_ids)`) | Migrar para `GroupKFold` / `StratifiedGroupKFold` |
| Vazamento de alvo por reamostragem | Aplicar SMOTE ou undersampling antes da validação cruzada | F1/PR-AUC artificialmente alto na CV e baixo no holdout | Aplicar reamostragem somente dentro do fold de treino (`imblearn.pipeline.Pipeline`) |

---

## 4. Matriz de Escolha de Split

| Estrutura dos dados | Holdout final | Validação cruzada | Observações críticas |
| :--- | :--- | :--- | :--- |
| Série temporal ou painel financeiro com safras | Bloco temporal mais recente (*out-of-time*) | `TimeSeriesSplit` (expansiva ou deslizante) | Defina `gap` (*embargo*) igual ao horizonte de maturação do alvo; proibido `shuffle=True` |
| Entidades repetidas sem dependência temporal | Separação por `GroupShuffleSplit` | `GroupKFold` ou `StratifiedGroupKFold` | Zero sobreposição de `group_id` entre treino, validação e teste |
| Entidades repetidas + eixo temporal | *Out-of-time* (e, se aplicável, *out-of-group*) | Janelas temporais com monitoramento separado de entidades novas vs. recorrentes | Mede generalização tanto no futuro quanto para novos clientes/itens |
| Tabular i.i.d. classificação desbalanceada | `train_test_split(..., stratify=y)` | `StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)` | Preserve a prevalência real no holdout; nunca balanceie o conjunto de teste |
| Tabular i.i.d. regressão | `train_test_split` (ou estratificado por quantis de `y`) | `KFold` ou `StratifiedKFold` em quantis | Garante presença de caudas em todos os folds |

---

## 5. Encapsulamento em Pipelines (scikit-learn e PyTorch)

### Padrão sem vazamento em `scikit-learn`

```python
"""Construcao de pipeline de pre-processamento e modelo sem vazamento."""

from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


def build_baseline_pipeline(
    numeric_cols: list[str],
    categorical_cols: list[str],
    seed: int,
) -> Pipeline:
    """Cria pipeline reproduzivel com pre-processamento isolado por fold.

    Args:
        numeric_cols: Colunas numericas de entrada.
        categorical_cols: Colunas categoricas de entrada.
        seed: Semente deterministica para reproducao do estimador.

    Returns:
        Instancia de Pipeline pronta para fit exclusivo no conjunto de treino.
    """
    num_pipe = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median", add_indicator=True)),
            ("scaler", StandardScaler()),
        ]
    )
    cat_pipe = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore", min_frequency=0.01)),
        ]
    )
    preprocessor = ColumnTransformer(
        transformers=[
            ("num", num_pipe, numeric_cols),
            ("cat", cat_pipe, categorical_cols),
        ],
        remainder="drop",
    )
    return Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            ("model", LogisticRegression(max_iter=1000, random_state=seed)),
        ]
    )
```

### Equivalente sem vazamento em `PyTorch`

1. **Ajuste de estatísticas somente no treino:** extraia `mean`, `std`, vocabulário de categorias e scalers exclusivamente a partir dos tensores/índices do split de treino. Passe essas constantes congeladas no construtor do `Dataset` de validação e teste.
2. **Controle explícito de modo de avaliação:**
   - Antes do laço de treino: `model.train()`.
   - Antes de validar ou testar: `model.eval()` combinado com `with torch.inference_mode():` (desativa `Dropout`, congela estatísticas de `BatchNorm` e evita acúmulo de grafo de gradientes).
3. **Ordem e determinismo no `DataLoader`:** use `shuffle=False` na validação, no teste e em qualquer série temporal; fixe `generator = torch.Generator().manual_seed(seed)` e `worker_init_fn` quando `num_workers > 0`.
4. **Early stopping apenas pela validação:** monitore a métrica da janela de validação (nunca do teste holdout) e restaure explicitamente o melhor `state_dict` salvo em memória ou checkpoint temporário antes da avaliação final.
