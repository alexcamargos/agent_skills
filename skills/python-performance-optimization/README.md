# Python Performance Optimization

<!-- AGENT_TRUST_HUB_BADGE_START -->
[![Agent Trust Hub: SAFE](https://img.shields.io/badge/Agent_Trust_Hub-SAFE-brightgreen?logo=shield)](https://ai.gendigital.com/skill-scanner)
<!-- AGENT_TRUST_HUB_BADGE_END -->

A skill **Python Performance Optimization** estabelece um roteiro executável e orientado a evidência para profiling, diagnóstico de gargalos e otimização de código Python 3.10+ (CPU, memória, I/O e banco de dados), operando exclusivamente via `uv` com comprovação reproduzível antes/depois.

---

## Principais Características

- **Fluxo orientado a evidência:** exige linha de base medida e trava funcional via `uv run pytest` antes de qualquer otimização, bloqueando otimização prematura.
- **Classificação objetiva de gargalos:** distingue problemas algorítmicos, numéricos, CPU-bound paralelos, I/O-bound (`asyncio`), retenção/vazamento de memória e loteamento SQL.
- **Instrumentação moderna sob `uv`:** padroniza `time.perf_counter()`, `cProfile`/`pstats`, `tracemalloc`, `py-spy`, `line_profiler`, `memray`, `scalene` e `pytest-benchmark` via `uv run --with`, sem `pip install` nem ferramentas legadas (`memory_profiler`, `time.time()`).
- **Padrões idiomáticos Python 3.10+:** prioriza estruturas de dados `O(1)` (`set`/`dict`/`deque`), `"".join()`, streaming com iteradores, `@dataclass(slots=True)`, `lru_cache` limitado, `WeakValueDictionary`, NumPy, `ProcessPoolExecutor` e `asyncio.Semaphore`.
- **CLI determinística autocontida:** script em biblioteca padrão Python 3.10+ com subcomandos `scan` (AST `PERF-001`..`PERF-007`), `profile` (`perf_counter` + `cProfile` + `tracemalloc`) e `compare` (speedup e delta de memória antes/depois).

---

## Estrutura da Skill

```text
skills/python-performance-optimization/
├── SKILL.md                                   # Roteiro executavel de profiling e otimizacao
├── README.md                                  # Visao geral, escopo e comandos da CLI
├── evals.json                                 # Suite comportamental de avaliacao
├── references/
│   ├── profiling-and-benchmarking.md          # Matriz de profilers, tracemalloc/memray e armadilhas
│   └── optimization-patterns.md               # Receitas idiomaticas Python 3.10+ por gargalo
└── scripts/
    ├── __init__.py
    └── perf_profile_cli.py                    # CLI deterministica (scan, profile e compare)
```

---

## Como Usar

### Via agente ou LLM

Acione a skill ao investigar lentidão, picos de memória ou ao estruturar benchmarks comparativos em Python:

```text
O endpoint de consolidacao em src/billing/aggregator.py esta levando 8 segundos e consumindo
600 MiB. Faca o profiling com baseline reproduzivel, corrija o gargalo dominante e comprove
o ganho antes vs. depois mantendo uv run pytest e uv run ruff check . verdes.
```

```text
Audite src/workers/sync.py em busca de bloqueios no event loop asyncio e commits unitarios em
SQLite, otimize o fluxo e valide o speedup com perf_profile_cli.py.
```

### Ferramenta determinística via CLI

O script [`scripts/perf_profile_cli.py`](scripts/perf_profile_cli.py) utiliza apenas a biblioteca padrão do Python 3.10+ e pode ser executado diretamente via `uv run` (substitua `<skill_dir>` pelo diretório onde a skill está instalada, como `skills/python-performance-optimization` na raiz deste repositório):

```bash
# 1. Varredura estatica AST de antipadroes de desempenho (saida Markdown ou JSON)
uv run python <skill_dir>/scripts/perf_profile_cli.py scan /caminho/do/repo
uv run python <skill_dir>/scripts/perf_profile_cli.py scan /caminho/do/repo --json

# 2. Coletar linha de base (latencia, cProfile e tracemalloc)
uv run python <skill_dir>/scripts/perf_profile_cli.py profile src/app/worker.py:run_batch \
  --warmup 1 --runs 5 --top 10 --output scratch/baseline.json

# 3. Comparar baseline vs. candidato apos a otimizacao
uv run python <skill_dir>/scripts/perf_profile_cli.py compare \
  scratch/baseline.json scratch/candidate.json --min-speedup 1.1 --max-memory-growth 0.25
```

### Códigos de saída da CLI

- `0`: sucesso (sem achados críticos/altos em `scan`, perfil coletado em `profile`, ou candidato aprovado sem regressão em `compare`).
- `1`: achados bloqueantes (`critical` ou `high`) em `scan`, ou regressão / speedup abaixo do mínimo em `compare`.
- `2`: erro de uso, argumentos inválidos, caminho inexistente ou JSON malformado.
