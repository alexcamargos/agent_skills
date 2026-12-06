---
name: data-project-architecture
description: >-
  Defines the canonical Medallion data architecture (raw, interim, processed),
  context partitioning, Cookiecutter Data Science (CCDS v2) directory topology
  with src/ layout, uv/pyproject.toml packaging, scratch hygiene, and
  reproducible reporting. Use when creating, scaffolding, refactoring,
  migrating, or reviewing analytics projects, data pipelines, ingestion
  routines, or ML repositories (criar projeto de dados, estruturar pipeline
  Medallion, auditar repositorio CCDS v2, migrar notebooks para pacote Python).
---

# Data Project Architecture (Medallion & CCDS v2)

Aplique esta arquitetura ao criar, estruturar, migrar ou revisar projetos analíticos, pipelines de ingestão, engenharia de dados e repositórios de machine learning.

## Hierarquia de Precedência em Caso de Conflito

Quando houver conflito entre convenções externas e este padrão, siga estritamente esta ordem:

1. **Nível 1 (Prevalência máxima):** Regras nucleares desta skill — camadas Medallion (`raw -> interim -> processed`), particionamento por contexto, pacote em `src/<package_name>/`, pipelines como comandos CLI no pacote, `pyproject.toml` com Astral `uv`, `scratch/` ignorado no Git e integridade empírica dos dados.
2. **Nível 2:** Princípios e convenções do Cookiecutter Data Science v2 (DAG reproduzível, `references/`, `config.py` como fonte única de caminhos, `.env` fora do Git, migração gradual com `git mv`, `Makefile` opcional sobre `uv run`).
3. **Nível 3:** Diretrizes de reprodutibilidade, rastreabilidade experimental, relatórios/figuras em `reports/` e verificação de fontes adaptadas da literatura científica de ML.

Conflitos resolvidos explicitamente estão mapeados em [`references/ccds-v2-e-precedencia.md`](references/ccds-v2-e-precedencia.md).

---

## 1. Topologia Canônica de Diretórios

```text
<project_root>/
├── pyproject.toml                  # Fonte unica de metadados, dependencias e scripts CLI (uv)
├── uv.lock                         # Lockfile reproduzivel gerado pelo uv
├── README.md                       # Visao geral, como executar e resumo de resultados
├── EXPERIMENTS.md                  # (Opcional) Registro rastreavel de experimentos e metricas
├── Makefile                        # (Opcional) Atalhos de execucao delegando para `uv run`
├── .env.example                    # Chaves de ambiente esperadas (sem segredos reais)
├── .gitignore                      # Ignora data/, scratch/, .env, modelos pesados e caches
├── data/                           # Ciclo de vida segregado (gitignored)
│   ├── raw/                        # Bronze: imutavel, append-only, hashes SHA-256 e metadados
│   ├── interim/                    # Silver (ou norm/): staging limpo, validado e tipado
│   ├── processed/                  # Gold (ou final/): Parquet, DuckDB ou marts analiticos
│   └── external/                   # Bases auxiliares e tabelas de lookup externas
├── src/<package_name>/             # Pacote Python modular (toda logica reutilizavel)
│   ├── __init__.py
│   ├── config.py                   # Caminhos relativos a raiz e constantes globais
│   ├── cli.py                      # Ponto de entrada fino de CLI (delega para modulos)
│   ├── ingestion/                  # Download, coleta, validacao e manifestos SHA-256
│   ├── features/                   # Engenharia e selecao de atributos
│   ├── models/                     # Treino, avaliacao, inferencia e calibracao
│   └── plots.py                    # Geracao padronizada de graficos para reports/figures/
├── models/                         # Parametros calibrados, serializacoes e metadados de treino
├── notebooks/                      # Exploracao pontual: <num>-<desc>.ipynb (ou <num>-<iniciais>-<desc>.ipynb)
├── references/                     # Dicionarios de dados, schemas, manuais e datasheets
├── reports/                        # Relatorios analiticos e executivos gerados
│   └── figures/                    # Graficos estaticos (PDF/SVG vetorial ou PNG de alta resolucao)
├── docs/                           # Documentacao tecnica de arquitetura e ADRs (Living Docs)
├── tests/                          # Suite exclusiva em pytest espelhando src/<package_name>/
└── scratch/                        # Ambiente volatil descartavel (obrigatoriamente no .gitignore)
```

---

## 2. Onde Colocar Cada Arquivo

| Artefato ou código novo | Destino canônico |
| :--- | :--- |
| Coleta, download, validação de entrada e manifesto SHA-256 | `src/<package_name>/ingestion/` |
| Limpeza, tipagem e engenharia de atributos | `src/<package_name>/features/` |
| Treino, validação cruzada, inferência e avaliação de modelos | `src/<package_name>/models/` |
| Caminhos, seeds, datas de corte e constantes globais | `src/<package_name>/config.py` |
| Ponto de entrada CLI (parsing de argumentos) | `src/<package_name>/cli.py` exposto em `[project.scripts]` |
| Gráficos reutilizáveis para relatórios | `src/<package_name>/plots.py` gravando em `reports/figures/` |
| Exploração interativa com narrativa visual | `notebooks/` (`1.0-eda-inicial.ipynb`) |
| Dicionário de dados, datasheet, licença ou manual de fonte | `references/` |
| Decisões de arquitetura, contrato de dados e guias técnicos | `docs/` |
| Relatório analítico, tabela de resultados e resumo executivo | `reports/` e `reports/figures/` |
| Dados brutos coletados de fontes primárias | `data/raw/<fonte>/<recorte>/` (somente leitura) |
| Tabelas intermediárias limpas e tipadas | `data/interim/<dominio>/<recorte>/` |
| Artefatos analíticos finais (Parquet, DuckDB, marts) | `data/processed/<dominio>/<recorte>/` |
| Checkpoints, pesos treinados e metadados de execução | `models/` (binários pesados no `.gitignore`) |
| Testes unitários, de contrato e de integração | `tests/` (exclusivamente `pytest`) |
| Experimento descartável, dump exploratório ou screenshot | `scratch/` (estritamente no `.gitignore`) |

---

## 3. Regras Inegociáveis de Fluxo, Particionamento e Engenharia

1. **Fluxo estritamente unidirecional (DAG):** Os dados trafegam apenas em `raw -> interim -> processed`. Nunca sobrescreva nem edite manualmente arquivos em `data/raw/`. Nunca leia diretamente de `data/raw/` no caminho crítico de dashboards, APIs ou modelos em produção.
2. **Imutabilidade e rastreabilidade em Bronze (`data/raw/`):** Trate `data/raw/` como *append-only*. Preserve metadados originais de coleta e gere um manifesto SHA-256 por safra/fonte para detectar alterações acidentais.
3. **Particionamento por contexto:** Segregue pastas e arquivos por domínio, fonte, safra/ano, turno ou recorte geográfico (ex.: `data/raw/ibge/2026/`, `data/processed/vendas/catalog_2026_1t.parquet`). Não misture contextos heterogêneos em arquivos genéricos como `dados.csv` ou `final.parquet`.
4. **Pipelines como módulos CLI dentro de `src/<package_name>/`:** Implemente download, ingestão, transformação, treino e geração de relatórios como módulos importáveis e exponha comandos finos em `[project.scripts]` no `pyproject.toml`. Não mantenha scripts de lógica de negócio soltos na raiz do repositório nem crie pasta paralela `scripts/` para regras de negócio.
5. **Configuração unificada via `pyproject.toml` e Astral `uv`:** Centralize metadados, dependências, Ruff, pytest e scripts em `pyproject.toml`. Execute o pipeline com `uv run <comando>` (nunca dependa de `pip install` avulso ou `sys.path.append`).
6. **Caminhos definidos uma única vez:** Derive todos os diretórios a partir da raiz do projeto em `src/<package_name>/config.py`. Proibido incluir caminhos absolutos de máquina local no código versionado.
7. **Notebooks exploram, o pacote entrega:** Mantenha `notebooks/` restrito a exploração e comunicação visual. Toda função reutilizada por mais de um notebook ou etapa vai imediatamente para `src/<package_name>/` e é importada.
8. **Higiene de versionamento e segredos:** Nunca versione `data/`, `scratch/`, `.env`, credenciais, binários pesados (`.parquet`, `.duckdb`, `.npy`, `.pt`, `.ckpt`, `.zip`) ou caches (`.venv/`, `.pytest_cache/`, `.ruff_cache/`). Confirme novos caminhos de artefato com `git check-ignore`.
9. **Integridade empírica:** Camadas Bronze, Silver e Gold devem conter exclusivamente dados reais e verificáveis. Mocks, stubs e fixtures sintéticas são restritos a `tests/`, salvo exceção explícita e documentada pelo usuário (ex.: simulação de Monte Carlo).
10. **Rastreabilidade entre código, experimentos e relatórios:** Todo número reportado em `README.md`, `EXPERIMENTS.md` ou `reports/` deve indicar o comando, a versão dos dados (recorte/manifesto) e o commit Git que o gerou, acompanhado de incerteza estatística quando aplicável.

---

## 4. Workflow Operacional

```mermaid
flowchart LR
    A["Entrada: Novo Projeto, Auditoria ou Migracao"] --> B["1. Classificar Cenario"]
    B --> C["2. Executar CLI Deterministica ou Plano"]
    C --> D["3. Estruturar / Refatorar Camadas e Pacote src/"]
    D --> E["4. Validar Higiene, DAG e Manifesto SHA-256"]
    E --> F["5. Confirmar Checklist e Relatorio"]
```

### Cenário A: Criar novo projeto (Scaffolding)

> **Resolução de caminho da CLI:** nos comandos abaixo, resolva `<skill_dir>` a partir do diretório onde este `SKILL.md` foi carregado (ex.: `~/.agents/skills/data-project-architecture`), sem depender do diretório de trabalho atual (CWD) do projeto alvo.

1. Colete apenas o essencial (`project_name`, `package_name`, `description` e diretório de saída). Não interrogue o usuário sobre parâmetros com padrão definido.
2. Gere a estrutura canônica diretamente via CLI determinística da skill:
   ```bash
   uv run python <skill_dir>/scripts/data_arch_cli.py scaffold \
     --name "meu-projeto-dados" \
     --output "./meu-projeto-dados"
   ```
   Use `--dry-run` antes quando quiser pré-visualizar os arquivos que serão criados.
   Caso o usuário peça explicitamente o gerador oficial `ccds`, consulte a seção de adaptação de `uvx --from cookiecutter-data-science ccds` em [`references/ccds-v2-e-precedencia.md`](references/ccds-v2-e-precedencia.md) e normalize o layout para `src/<package_name>/` e `scratch/` logo após a geração.
3. Inicialize o ambiente e os testes dentro do novo diretório:
   ```bash
   uv sync
   uv run pytest
   ```
4. Informe a árvore criada e os próximos passos (colocar entradas imutáveis em `data/raw/<fonte>/<ano>/`, registrar manifesto SHA-256 e implementar ingestão em `src/<package_name>/ingestion/`).

### Cenário B: Auditar ou revisar um repositório existente

1. Execute o auditor determinístico sobre o diretório alvo:
   ```bash
   uv run python <skill_dir>/scripts/data_arch_cli.py audit /caminho/do/repo
   uv run python <skill_dir>/scripts/data_arch_cli.py audit /caminho/do/repo --json
   ```
2. Classifique os achados por severidade:
   - **Bloqueante (`error`):** `.gitignore` sem `data/`/`scratch/`/`.env`, scripts de negócio soltos na raiz, ausência de `pyproject.toml` ou layout `src/`, caminhos absolutos locais ou `sys.path` no código, escrita/sobrescrita em `data/raw/`, leitura de `data/raw/` em módulos de dashboard/API.
   - **Recomendação (`warning`):** pastas recomendadas ausentes (`references/`, `docs/`, `reports/figures/`), notebooks fora do padrão numérico, arquivos genéricos sem particionamento de contexto em `data/`, ausência de `.env.example` ou manifesto SHA-256 em `data/raw/`.
3. Apresente um plano objetivo de correção priorizando bloqueantes antes de recomendações.

### Cenário C: Migrar projeto legado ou desorganizado

1. Rode `audit` para mapear o estado atual.
2. Proponha o plano de mapeamento origem -> destino antes de mover arquivos existentes.
3. Nunca mova arquivos usados por um job em execução. Use `git mv` para preservar o histórico.
4. Extraia funções reutilizadas de notebooks e scripts soltos para `src/<package_name>/`, centralize caminhos em `config.py`, atualize imports e execute smoke-test dos comandos CLI e da suíte `pytest`.
5. Veja o guia passo a passo em [`references/particionamento-e-linhagem.md`](references/particionamento-e-linhagem.md).

### Cenário D: Gerar ou verificar manifesto de integridade em `data/raw/`

```bash
# Gerar manifesto SHA-256 da coleta bruta (e, quando aplicavel, da camada processed)
uv run python <skill_dir>/scripts/data_arch_cli.py manifest create data/raw --output data/raw/manifest.sha256.json
uv run python <skill_dir>/scripts/data_arch_cli.py manifest create data/processed --output data/processed/manifest.sha256.json

# Verificar integridade posteriormente (codigo 0 = integro, 1 = adulterado/ausente)
uv run python <skill_dir>/scripts/data_arch_cli.py manifest verify data/raw --manifest data/raw/manifest.sha256.json
```

---

## 5. Checklist de Validação

Antes de concluir o scaffolding, revisão ou migração, confirme:

- [ ] `.gitignore` ignora `data/`, `scratch/`, `.env`, caches e artefatos binários pesados.
- [ ] Não existem scripts de ingestão, transformação ou treino soltos na raiz do repositório.
- [ ] Todo código reutilizável reside em `src/<package_name>/` com caminhos centralizados em `config.py` e sem `sys.path` ou caminhos absolutos locais.
- [ ] Todo artefato em `data/raw/` é tratado como somente leitura após a coleta, particionado por contexto e rastreado por manifesto SHA-256.
- [ ] Camadas `interim` e `processed` são reproduzíveis a partir da camada anterior via comandos CLI definidos em `pyproject.toml` (`uv run ...`).
- [ ] Testes em `tests/` usam exclusivamente `pytest` e espelham `src/<package_name>/`.
- [ ] Relatórios em `reports/` e figuras em `reports/figures/` têm números reprodutíveis, legendas autocontidas, limitações explícitas e fontes verificadas.

---

## 6. Escopo e Limites

**Esta skill cobre:** scaffolding, auditoria arquitetural, migração de repositórios de dados/ML, governança das camadas Medallion, particionamento por contexto, manifestos SHA-256, empacotamento `src/` + `uv` e padrões de reprodutibilidade para relatórios e figuras do projeto.

**Integração com skills irmãs:**
- **Modelagem preditiva, EDA diagnóstica, splits, calibração e promoção (`ml-modeling-lifecycle`):** acione `ml-modeling-lifecycle` sobre o repositório estruturado por esta skill, compartilhando `DEFAULT_RANDOM_SEED` em `config.py`, o schema de 10 colunas em `EXPERIMENTS.md` e os manifestos SHA-256 de `data/processed/`.
- **Fronteiras internas `api/` vs. `impl/` (`api-impl-modularization`):** em pipelines multi-módulo com múltiplos adapters, organize contratos em `src/<package_name>/api/`, implementações em `src/<package_name>/impl/` e composição em `src/<package_name>/bootstrap.py` dentro do layout CCDS v2.
- **Qualidade de código Python (`python-quality-audit`):** delegue auditoria aprofundada de Ruff, `mypy`, exceções AST e migração de `unittest` para `python-quality-audit`.
- **Profiling e otimização de desempenho (`python-performance-optimization`):** ao diagnosticar gargalos de CPU, pico de memória, streaming de arquivos ou loteamento em pipelines de dados, acione `python-performance-optimization`, gravando perfis temporários exclusivamente em `scratch/` e preservando o contrato das camadas Medallion.
- **Redação técnico-científica (`scientific-writing`):** fora do escopo desta skill; use `scientific-writing` para TCCs, dissertações e artigos acadêmicos em ABNT/APA.

---

## 7. Recursos de Apoio

- [`references/ccds-v2-e-precedencia.md`](references/ccds-v2-e-precedencia.md): matriz completa de resolução de conflitos (Nível 1 vs. CCDS v2 vs. guias de pesquisa) e integração com `uvx ccds`.
- [`references/particionamento-e-linhagem.md`](references/particionamento-e-linhagem.md): contratos das camadas Bronze/Silver/Gold, convenções de particionamento, manifestos SHA-256 e playbook de migração.
- [`references/reprodutibilidade-e-relatorios.md`](references/reprodutibilidade-e-relatorios.md): checklist de reprodutibilidade, `EXPERIMENTS.md`, padrão de figuras acessíveis, calibração de achados e verificação de fontes.
- [`examples/projeto-referencia-e-migracao.md`](examples/projeto-referencia-e-migracao.md): exemplos práticos de `pyproject.toml`, `config.py`, `.gitignore` e plano de migração de um projeto legado.
- [`scripts/data_arch_cli.py`](scripts/data_arch_cli.py): CLI determinística autocontida (apenas biblioteca padrão do Python 3.10+) com subcomandos `scaffold`, `audit` e `manifest`.
