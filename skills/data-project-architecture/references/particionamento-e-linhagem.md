# Particionamento, Linhagem Medallion e Migração de Projetos

## Sumário

- [Contratos das Camadas Medallion](#contratos-das-camadas-medallion)
- [Particionamento por Contexto](#particionamento-por-contexto)
- [Imutabilidade e Manifestos SHA-256](#imutabilidade-e-manifestos-sha-256)
- [Regras de Fluxo Unidirecional e Proteção de Produção](#regras-de-fluxo-unidirecional-e-proteção-de-produção)
- [Convenção de Notebooks e Migração para o Pacote](#convenção-de-notebooks-e-migração-para-o-pacote)
- [Playbook de Migração Gradual de Projetos Legados](#playbook-de-migração-gradual-de-projetos-legados)

---

## Contratos das Camadas Medallion

Cada subdiretório de `data/` cumpre um contrato estrito de entrada, transformação e consumo:

| Camada | Diretório Canônico | Mutabilidade | Formatos Típicos | Quem Escreve | Quem Lê |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Bronze (Raw)** | `data/raw/` | Somente leitura após gravação (*append-only*) | CSV/JSON/XML brutos, PDFs, dumps de API, arquivos compactados originais | `src/<pkg>/ingestion/` | Apenas jobs de normalização (`raw -> interim`) e auditoria de linhagem |
| **External** | `data/external/` | Imutável por versão de referência | Tabelas IBGE, códigos CNAE, feriados, malhas geográficas, lookups externos | `src/<pkg>/ingestion/` (ou coleta documentada com versão/licença) | Jobs de normalização e enriquecimento (`interim`/`processed`) |
| **Silver (Interim)** | `data/interim/` (ou `data/norm/`) | Recriável do zero via código | Parquet tipado, Arrow IPC, staging limpo e deduplicado | `src/<pkg>/ingestion/` ou `src/<pkg>/features/` | Validação de contrato, EDA diagnóstica e engenharia de atributos (`interim -> processed`) |
| **Gold (Processed)** | `data/processed/` (ou `data/final/`) | Recriável do zero via código | Apache Parquet particionado, DuckDB, feature stores e data marts | `src/<pkg>/features/` ou `src/<pkg>/models/` | Treino, avaliação e inferência de modelos, notebooks analíticos, relatórios (`reports/`), dashboards e APIs |

### Critérios de passagem entre camadas

- **`raw -> interim`:** decodificação explícita (`utf-8` ou encoding de origem documentado), padronização de nomes de colunas (`snake_case`), conversão rigorosa de tipos (datas ISO-8601, decimais, categorias), deduplicação determinística e registro de descartes ou anomalias.
- **`interim -> processed`:** junções com `data/external/`, cálculo de métricas de negócio, construção de variáveis explicativas sem vazamento temporal (*data leakage*), particionamento colunar otimizado e geração de sumários de qualidade.

---

## Particionamento por Contexto

Arquivos genéricos sem qualificador (`dados.csv`, `base_final.parquet`, `output.parquet`) escondem a safra, misturam domínios e causam sobrescrita silenciosa. Estruture os caminhos por eixos estáveis do domínio:

### Padrões recomendados

```text
data/
├── raw/
│   ├── tse/
│   │   ├── 2022/1t/votacao_secao_2022_1t.zip
│   │   ├── 2022/2t/votacao_secao_2022_2t.zip
│   │   └── 2026/1t/manifest.sha256.json
│   └── bcb/
│       └── 2026/selic_diaria_2026-11-29.json
├── interim/
│   └── eleicoes/
│       ├── votacao_2022_1t_norm.parquet
│       └── votacao_2022_2t_norm.parquet
└── processed/
    └── eleicoes/
        ├── catalog_2026_1t.parquet
        ├── catalog_2026_2t.parquet
        └── marts/uf=SP/ano=2026/part-000.parquet
```

### Regras práticas de nomenclatura

1. **Qualificadores explícitos:** inclua fonte, ano/safra e recorte (ex.: turno `1t`/`2t`, trimestre `2026q3`, UF `sp`, ambiente).
2. **Datas em ISO-8601:** use sempre `YYYY-MM-DD` (nunca `DD-MM-YYYY` ou `MM-DD-YYYY`).
3. **Particionamento Hive quando houver volume:** em bases grandes em Parquet/DuckDB, prefira chaves explícitas (`ano=2026/mes=11/`) para habilitar *partition pruning*.
4. **Zero mistura de contextos heterogêneos:** nunca concatene safras com schemas ou regras de negócio incompatíveis sem coluna explícita de origem e contrato de versão documentado em `references/`.

---

## Imutabilidade e Manifestos SHA-256

Toda coleta gravada em `data/raw/` deve permanecer intacta. Se a fonte primária publicar uma retificação, grave uma nova versão em subpasta datada (ex.: `data/raw/ibge/2026-11-29/` e `data/raw/ibge/2026-12-05/`) em vez de sobrescrever a captura anterior.

Use a CLI da skill (resolvendo `<skill_dir>` para o diretório onde a skill foi carregada, ex.: `~/.agents/skills/data-project-architecture`) para criar e verificar manifestos de integridade:

```bash
# Criar manifesto SHA-256 de todos os arquivos brutos
uv run python <skill_dir>/scripts/data_arch_cli.py manifest create \
  data/raw --output data/raw/manifest.sha256.json

# Verificar antes de rodar uma reprocessamento critico
uv run python <skill_dir>/scripts/data_arch_cli.py manifest verify \
  data/raw --manifest data/raw/manifest.sha256.json
```

O manifesto registra para cada arquivo: caminho relativo com barras normais (`/`), tamanho em bytes, hash `sha256` e timestamp UTC da geração do manifesto.

---

## Regras de Fluxo Unidirecional e Proteção de Produção

1. **Proibição de escrita destrutiva em `data/raw/`:** módulos fora de `src/<package_name>/ingestion/` nunca abrem arquivos em `data/raw/` em modo escrita (`"w"`, `"a"`, `write_text`, `write_bytes`, `to_csv`, `to_parquet`).
2. **Proibição de leitura direta de `data/raw/` no caminho crítico:** APIs (`api/`, `serving/`), dashboards (`app/`, `dashboard/`) e rotinas de inferência em produção devem ler exclusivamente de `data/processed/` (Gold) ou de `models/`.
3. **Reprodutibilidade completa:** apagar `data/interim/` e `data/processed/` e reexecutar o pipeline a partir de `data/raw/` e `data/external/` deve reconstruir integralmente os artefatos analíticos.
4. **Integridade empírica:** nunca gere dados sintéticos ou mockados dentro dos pipelines de `raw`, `interim` ou `processed`. Fixtures reduzidas pertencem a `tests/`. Se o projeto exigir simulação autorizada explicitamente pelo usuário, segregue o domínio em subpasta clara (ex.: `data/processed/simulacao_monte_carlo/`) e marque o caráter simulado nos metadados e relatórios.

---

## Convenção de Notebooks e Migração para o Pacote

Notebooks em `notebooks/` servem para exploração, diagnóstico visual e narrativa técnica, nunca como orquestrador de produção.

- **Nomenclatura sequencial:** `<fase>.<etapa>-<descricao>.ipynb` ou `<fase>.<etapa>-<iniciais>-<descricao>.ipynb` (ex.: `1.0-eda-inicial.ipynb`, `2.1-ac-qualidade-features.ipynb`).
- **Regra da segunda utilização:** se uma função de limpeza, gráfico ou métrica aparecer em dois notebooks ou precisar rodar em lote, mova a função para `src/<package_name>/`, cubra com teste em `tests/` e importe no notebook.
- **Execução limpa:** antes de versionar um notebook de referência, execute "Restart & Run All" (ou limpe saídas pesadas/imagens embutidas para não inflar o Git).
- **Sem `sys.path.append`:** com o ambiente instalado via `uv sync`, o notebook importa diretamente `from <package_name>.config import PROCESSED_DATA_DIR`.

---

## Playbook de Migração Gradual de Projetos Legados

Ao receber um repositório desorganizado (notebooks misturados com scripts soltos na raiz e CSVs versionados):

1. **Inventário sem alterar nada:** rode `data_arch_cli.py audit <repo>` e liste todos os arquivos rastreados (`git ls-files`) e tamanhos de dados.
2. **Congelamento de impacto:** confirme que nenhum job agendado ou processo ativo depende dos caminhos antigos antes de movê-los.
3. **Plano de movimentação aprovado:** apresente uma tabela `origem -> destino` para o usuário antes de aplicar mudanças estruturais amplas.
4. **Preservação de histórico:** use `git mv` ao realocar código, notebooks e docs para manter `git blame` e histórico intactos.
5. **Centralização de caminhos:** crie `src/<package_name>/config.py` derivando `PROJ_ROOT` a partir de `Path(__file__).resolve().parents[2]` e substitua caminhos absolutos e relativos quebrados.
6. **Extração para o pacote:** mova scripts soltos da raiz para módulos em `src/<package_name>/` e exponha os pontos de entrada em `[project.scripts]` no `pyproject.toml`.
7. **Saneamento de artefatos no Git:** adicione `data/`, `scratch/`, `.env` e binários pesados ao `.gitignore`, remova arquivos de dados do índice quando apropriado (`git rm --cached`) e confira com `git check-ignore -v <caminho>`.
8. **Verificação final:** rode `uv sync`, execute smoke-test dos comandos CLI, rode `uv run pytest` e reexecute `data_arch_cli.py audit .` até zerar erros bloqueantes.
