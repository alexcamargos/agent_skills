---
name: python-performance-optimization
description: >-
  Profiles and optimizes Python 3.10+ code for CPU latency, memory footprint,
  I/O throughput, and database batching using evidence-driven baselines
  (cProfile, tracemalloc, py-spy, pytest-benchmark) under uv. Use when
  debugging slow Python code, diagnosing memory leaks or spikes, eliminating
  algorithmic bottlenecks, or proving performance gains with reproducible
  before/after benchmarks.
---

# Otimização e Profiling de Desempenho em Python

Este roteiro executável padroniza o diagnóstico de gargalos e a otimização de desempenho em bases Python 3.10+ com foco em evidência mensurável. Toda mudança parte de uma linha de base reproduzível em carga representativa, ataca o gargalo dominante sem sacrificar a legibilidade e comprova ganho real antes/depois sem introduzir regressões funcionais.

---

## Quando Usar

- Investigar lentidão, alta latência ou uso excessivo de CPU em scripts, APIs ou pipelines Python.
- Diagnosticar consumo elevado de memória, picos de alocação ou vazamentos de memória em processos de longa duração.
- Eliminar gargalos algorítmicos, loops ineficientes, bloqueios de event loop em `asyncio` ou escritas unitárias em banco de dados.
- Estruturar benchmarks reproduzíveis com `time.perf_counter()`, `timeit`, `cProfile`, `tracemalloc`, `py-spy` ou `pytest-benchmark` via `uv`.
- Comparar implementações candidatas com métricas objetivas de speedup e delta de memória antes de promover a alteração.

**Quando não usar:** auditoria estática de qualidade, linting Ruff, migração de `unittest` ou tratamento de exceções (use `python-quality-audit`), definição de camadas Medallion/CCDS v2 (use `data-project-architecture`), validação estatística ou calibração de modelos preditivos (use `ml-modeling-lifecycle`), ou dúvidas puramente teóricas sem código/alvo para medir. Combine esta skill com `python-quality-audit` ao final da otimização para preservar tipagem 3.10+, docstrings Google e tratamento específico de exceções; em entregas guiadas por especificação (`docs/spec.md` e `docs/tasks.md`), componha com `sdd-pipeline` nas fases `IMPLEMENT`, `REVIEW` e `VERIFY`.

---

## Metodologia Passo a Passo

> **Resolução de caminho da CLI:** nos comandos abaixo, resolva `<skill_dir>` a partir do diretório onde este `SKILL.md` foi carregado (ex.: `skills/python-performance-optimization` ou `~/.agents/skills/python-performance-optimization`), sem depender do diretório de trabalho atual (CWD) do projeto alvo.

### 1. Definir alvo, carga representativa e trava funcional

1. Estabeleça a métrica-alvo concreta (latência p50/p95, tempo total de lote, throughput ou pico de memória em MiB) e o cenário de carga representativo sobre dados reais ou amostra fiel documentada.
2. Antes de alterar qualquer código de produção, execute a suíte de testes existente via `uv run pytest` para travar o comportamento esperado. Se o trecho crítico não tiver teste automatizado, crie um teste de regressão em `tests/` antes de otimizar.

### 2. Executar varredura estática e coletar linha de base (baseline)

Execute a varredura AST complementar e registre o perfil inicial via `uv run` (nunca `pip` ou executáveis globais sem isolamento):

```bash
# 1. Varredura AST de antipadroes de desempenho (PERF-001..PERF-007)
uv run python <skill_dir>/scripts/perf_profile_cli.py scan . --json

# 2. Perfil deterministico de tempo + cProfile + tracemalloc para o alvo
uv run python <skill_dir>/scripts/perf_profile_cli.py profile caminho/modulo.py:funcao_alvo \
  --warmup 1 --runs 5 --top 10 --output scratch/baseline_perf.json
```

Para investigação mais profunda (linha a linha, produção ao vivo ou alocadores nativos C/NumPy), use as ferramentas especializadas via `uv run --with` documentadas em [`references/profiling-and-benchmarking.md`](references/profiling-and-benchmarking.md):

- **CPU por linha:** `uv run --with line-profiler kernprof -l -v script.py`
- **Processo em produção / flamegraph:** `uv run --with py-spy py-spy record -o scratch/flame.svg -- python script.py`
- **Memória nativa / C extensions:** `uv run --with memray memray run -o scratch/mem.bin script.py`
- **Regressão contínua em CI:** `uv run --with pytest-benchmark pytest tests/test_perf.py --benchmark-save=baseline`

### 3. Classificar o gargalo dominante

Com os dados do profiler em mãos, classifique onde está a maior fração do tempo ou da memória (regra de Amdahl — atacar código que consome < 5% do tempo raramente compensa):

| Categoria | Evidência no Profiler | Estratégia Primária |
| :--- | :--- | :--- |
| **Algorítmico / Python puro** | Alto `tottime`/`cumtime` em loops, buscas `in list`, `+=` em `str`, `pop(0)` | Trocar estrutura (`set`/`dict`/`deque`), reduzir complexidade, `"".join`, built-ins em C |
| **Numérico / Tabular** | Loops Python sobre arrays ou grandes tabelas numéricas | Vetorização com NumPy / Polars / PyArrow |
| **CPU-bound paralelo** | Núcleo único saturado em tarefas independentes pesadas | `concurrent.futures.ProcessPoolExecutor` (avaliando custo de serialização `pickle`) |
| **I/O-bound (rede/disco)** | Alto wall-time com baixo uso de CPU, espera em sockets ou arquivos | `asyncio` + cliente assíncrono (`httpx`/`aiohttp`) com `asyncio.Semaphore` e timeout; streaming em disco |
| **Memória / Vazamento** | Pico alto em `tracemalloc`/`memray` ou crescimento monotônico entre snapshots | Geradores/streaming (`for line in f`), `@dataclass(slots=True)`, `WeakValueDictionary`, liberar referências retidas |
| **Banco de dados** | Tempo concentrado em `execute`/`commit` repetidos ou full table scans | Loteamento (`executemany` + commit por lote), índices verificados com `EXPLAIN QUERY PLAN`, projeção de colunas |

### 4. Aplicar otimização mínima e isolada

1. Formule uma hipótese clara ("trocar busca linear em lista por `set` reduz `buscar_ids` de O(n*m) para O(n+m)").
2. Aplique **uma família de mudança por iteração** para atribuir o ganho à causa real. Consulte receitas testadas em [`references/optimization-patterns.md`](references/optimization-patterns.md).
3. Mantenha o código legível e idiomático em Python 3.10+: preserve type hints modernos, docstrings Google e tratamento específico de exceções. Evite *inlining* manual de funções pequenas ou truques obscuros que degradem manutenção por ganho marginal.

### 5. Revalidar integridade funcional e conformidade

1. Execute `uv run pytest` para confirmar equivalência funcional exata.
2. Execute `uv run ruff check .` para assegurar que a otimização não violou PEP 8, docstrings ou regras `BLE001`/`B014`.

### 6. Comprovar o ganho antes vs. depois

Meça o candidato nas mesmas condições de carga e compare formalmente contra a linha de base:

```bash
# 1. Coletar perfil do candidato
uv run python <skill_dir>/scripts/perf_profile_cli.py profile caminho/modulo.py:funcao_alvo \
  --warmup 1 --runs 5 --top 10 --output scratch/candidate_perf.json

# 2. Comparar baseline vs. candidato (retorna exit code 1 se houver regressao)
uv run python <skill_dir>/scripts/perf_profile_cli.py compare \
  scratch/baseline_perf.json scratch/candidate_perf.json
```

Se o ganho for estatisticamente indistinguível do ruído ou se o aumento de memória/complexidade não justificar o speedup, descarte a mudança e registre o resultado negativo.

---

## Regras e Boas Praticas

- **Medir antes de editar:** proibido otimizar por intuição ou declarar ganho estimado sem número medido por profiler/benchmark.
- **Exclusividade `uv`:** nunca sugira `pip install`; use `uv run --with <pacote>` para ferramentas pontuais de profiling e `uv add --dev pytest-benchmark` quando benchmarks integrarem o repositório.
- **Instrumentação correta:** use `time.perf_counter()` ou `timeit` para latência (nunca `time.time()`) e `tracemalloc` ou `memray` para memória real (nunca `sys.getsizeof()` isolado para estimar contêineres).
- **Integridade empírica:** execute o profiling sobre dados e cargas reais (ou subconjunto real documentado); arquivos temporários de perfil (`.prof`, `.svg`, `.json`) ficam em `scratch/` e nunca são versionados.
- **Qualidade preservada:** otimizações não autorizam `except Exception`, remoção de tipagem nem quebra de contratos de testes; valide o resultado com `python-quality-audit` quando a mudança tocar módulos críticos.

---

## Formato de Saida

Entregue o relatório de diagnóstico e otimização nesta estrutura objetiva:

### 1. Contexto e Gargalo Dominante

- **Alvo:** `arquivo.py:funcao` (versão do Python e comando executado).
- **Carga de teste:** descrição objetiva da entrada real usada na medição.
- **Classificação:** CPU-bound / Numérico / Memória / I/O-bound / Banco de dados.

### 2. Comparativo Antes vs. Depois

| Métrica | Baseline | Otimizado | Delta / Speedup |
| :--- | :---: | :---: | :---: |
| Tempo mediano (ms) | `...` | `...` | `...x` (`...%`) |
| Tempo p95 (ms) | `...` | `...` | `...%` |
| Pico de memória (`tracemalloc`) | `... KiB` | `... KiB` | `...%` |
| Veredito | — | — | `IMPROVED` / `NEUTRAL` / `REGRESSED` |

### 3. Hotspots e Alterações Aplicadas

| Local (`arquivo:linha`) | Achado / Evidência do Profiler | Alteração Aplicada | Trade-off |
| :--- | :--- | :--- | :--- |
| `src/app/pipeline.py:84` | `PERF-001` / 62% do `tottime` em `+=` de `str` | Acumulação em `list` + `"".join()` | Nenhum relevante |

### 4. Revalidação

- `uv run pytest`: resultado e número de testes aprovados.
- `uv run ruff check .`: código de saída.
- Artefatos gerados em `scratch/` (lembrete de que não devem ser commitados).

---

## Recursos de Apoio

- [`references/profiling-and-benchmarking.md`](references/profiling-and-benchmarking.md): matriz de escolha de profilers (`cProfile`, `line_profiler`, `py-spy`, `tracemalloc`, `memray`, `scalene`, `pytest-benchmark`) e armadilhas de medição.
- [`references/optimization-patterns.md`](references/optimization-patterns.md): catálogo de padrões idiomáticos em Python 3.10+ (estruturas de dados, streaming, `@dataclass(slots=True)`, caching, NumPy, `ProcessPoolExecutor`, `asyncio` com semáforo e batching SQL).
- [`scripts/perf_profile_cli.py`](scripts/perf_profile_cli.py): CLI determinística em biblioteca padrão Python 3.10+ com subcomandos `scan`, `profile` e `compare`.
