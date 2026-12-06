# Guia de Profiling e Benchmarking em Python 3.10+

Referência prática para escolher a ferramenta de medição correta, executar profilers via `uv` sem poluir o ambiente do projeto e evitar armadilhas estatísticas ou de instrumentação.

## Sumário

- [Matriz de Escolha de Ferramentas](#matriz-de-escolha-de-ferramentas)
- [CPU Profiling Determinístico com cProfile e pstats](#cpu-profiling-determinístico-com-cprofile-e-pstats)
- [Profiling Linha a Linha com line_profiler](#profiling-linha-a-linha-com-line_profiler)
- [Profiling em Produção e Flamegraphs com py-spy](#profiling-em-produção-e-flamegraphs-com-py-spy)
- [Memória e Detecção de Vazamentos com tracemalloc e memray](#memória-e-detecção-de-vazamentos-com-tracemalloc-e-memray)
- [Microbenchmarks e Regressão com timeit e pytest-benchmark](#microbenchmarks-e-regressão-com-timeit-e-pytest-benchmark)
- [Armadilhas Comuns de Medição](#armadilhas-comuns-de-medição)

---

## Matriz de Escolha de Ferramentas

| Necessidade | Ferramenta Recomendada | Execução via `uv` | Observação |
| :--- | :--- | :--- | :--- |
| Visão geral de chamadas CPU | `cProfile` + `pstats` (stdlib) | `uv run python -m cProfile -o scratch/out.prof script.py` | Zero dependência externa; overhead moderado |
| Gargalo dentro de 1–2 funções | `line_profiler` | `uv run --with line-profiler kernprof -l -v script.py` | Alto detalhe linha a linha; usar apenas na função quente |
| Produção ao vivo / baixo overhead | `py-spy` | `uv run --with py-spy py-spy record -o scratch/flame.svg -- python script.py` | Sampling profiler fora do processo; gera flamegraph SVG |
| Alocações Python e leaks | `tracemalloc` (stdlib) | Nativo via Python / `perf_profile_cli.py profile` | Mede alocações reais do interpretador Python por `arquivo:linha` |
| Memória nativa (C/NumPy/Pandas) | `memray` | `uv run --with memray memray run -o scratch/mem.bin script.py` | Rastreia alocações em extensões C/C++ (Linux/macOS); substitui `memory_profiler` |
| CPU + Memória + Python vs. C | `scalene` | `uv run --with scalene scalene script.py` | Separa tempo em código Python puro vs. código nativo |
| Regressão contínua em testes | `pytest-benchmark` | `uv run --with pytest-benchmark pytest tests/test_perf.py --benchmark-compare` | Integra estatísticas de execução ao `pytest` |

> Evite `memory_profiler` em projetos novos: o pacote está sem manutenção ativa e impõe overhead elevado por linha. Prefira `tracemalloc` (stdlib) para objetos Python e `memray` ou `scalene` quando extensões nativas dominam o consumo.

---

## CPU Profiling Determinístico com cProfile e pstats

### Via linha de comando

```bash
# Salvar perfil em scratch/ (nunca versionar)
uv run python -m cProfile -o scratch/profile.prof -m meu_pacote.pipeline

# Inspecionar top 15 funcoes por tempo cumulativo
uv run python -c "import pstats; pstats.Stats('scratch/profile.prof').strip_dirs().sort_stats('cumtime').print_stats(15)"
```

### Programático com isolamento de trecho

```python
import cProfile
import pstats
from pathlib import Path
from pstats import SortKey


def profile_callable(target, output_path: Path | None = None) -> None:
    """Executa cProfile sobre um callable sem argumentos e exibe top 10.

    Args:
        target: Callable alvo a ser medido.
        output_path: Caminho opcional para salvar o arquivo .prof em scratch/.
    """
    profiler = cProfile.Profile()
    profiler.enable()
    try:
        target()
    finally:
        profiler.disable()

    stats = pstats.Stats(profiler).strip_dirs()
    stats.sort_stats(SortKey.CUMULATIVE)
    stats.print_stats(10)

    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        stats.dump_stats(str(output_path))
```

**Como interpretar as colunas do `pstats`:**
- `tottime`: tempo gasto **exclusivamente dentro** da função (exclui subchamadas) — indica onde o trabalho pesado acontece.
- `cumtime`: tempo acumulado incluindo todas as subchamadas — indica qual fluxo de alto nível domina o orçamento.
- `ncalls`: chamadas totais (`primitivas/recursivas`) — valores anômalos revelam loops `O(n^2)` ou recomputação sem cache.

---

## Profiling Linha a Linha com line_profiler

Use apenas depois de identificar a função quente via `cProfile` ou `py-spy`:

```python
from line_profiler import LineProfiler


def transformar_lote(valores: list[int]) -> list[int]:
    """Aplica transformacao simples sobre uma lista de inteiros.

    Args:
        valores: Sequencia de inteiros de entrada.

    Returns:
        Lista com valores transformados.
    """
    saida: list[int] = []
    for item in valores:
        saida.append(item * 2 + 1)
    return saida


if __name__ == "__main__":
    lp = LineProfiler()
    lp.add_function(transformar_lote)
    wrapper = lp(transformar_lote)
    wrapper(list(range(100_000)))
    lp.print_stats()
```

Execução isolada via `uv`:

```bash
uv run --with line-profiler python scratch/check_lines.py
```

---

## Profiling em Produção e Flamegraphs com py-spy

`py-spy` faz amostragem externa com overhead mínimo, sem modificar o código nem exigir reinício do processo:

```bash
# Monitorar processo em execucao (top interativo)
uv run --with py-spy py-spy top --pid 12345

# Gerar flamegraph SVG de um processo ativo
uv run --with py-spy py-spy record -o scratch/prod_flame.svg --pid 12345

# Gerar flamegraph de um comando completo
uv run --with py-spy py-spy record -o scratch/run_flame.svg -- uv run python -m meu_pacote.worker

# Inspecionar stack trace atual de processo travado
uv run --with py-spy py-spy dump --pid 12345
```

---

## Memória e Detecção de Vazamentos com tracemalloc e memray

### Detectando retenção real de memória com `tracemalloc`

Um erro clássico ao testar vazamentos é alocar dados em uma variável local que já é liberada ao fim da função antes do segundo snapshot. Para detectar vazamentos reais, compare snapshots entre ciclos sucessivos de um estado persistente (cache global, registro, sessão ou fila):

```python
import gc
import tracemalloc

_EVENT_CACHE: list[list[int]] = []


def processar_ciclo(ciclo_id: int) -> None:
    """Simula retencao indevida em cache persistente entre ciclos.

    Args:
        ciclo_id: Identificador do ciclo de execucao.
    """
    _EVENT_CACHE.append([ciclo_id] * 10_000)


def diagnosticar_retencao() -> None:
    """Compara snapshots tracemalloc apos aquecimento e GC explicito."""
    tracemalloc.start(10)
    try:
        # Aquecimento para eliminar alocacoes unicas de import/caches internos
        processar_ciclo(0)
        gc.collect()
        snap_antes = tracemalloc.take_snapshot()

        for ciclo in range(1, 20):
            processar_ciclo(ciclo)

        gc.collect()
        snap_depois = tracemalloc.take_snapshot()

        diferencas = snap_depois.compare_to(snap_antes, "lineno")
        for stat in diferencas[:10]:
            print(stat)
    finally:
        tracemalloc.stop()
```

### Memória nativa e relatórios visuais com `memray`

Quando o consumo vem de buffers C/C++ (NumPy, Pandas, PyArrow, Pillow, drivers SQL), `tracemalloc` não enxerga alocações fora do alocador Python. Use `memray` em Linux/macOS:

```bash
uv run --with memray memray run -o scratch/mem.bin -m meu_pacote.pipeline
uv run --with memray memray flamegraph scratch/mem.bin -o scratch/mem_flame.html
uv run --with memray memray summary scratch/mem.bin
```

---

## Microbenchmarks e Regressão com timeit e pytest-benchmark

### Medição pontual com `time.perf_counter()` e `timeit`

```python
import statistics
import time


def medir_latencia(func, repeticoes: int = 7, aquecimento: int = 1) -> dict[str, float]:
    """Mede latencia em milissegundos usando relogio monotonico de alta resolucao.

    Args:
        func: Callable sem argumentos a ser medido.
        repeticoes: Numero de execucoes cronometradas.
        aquecimento: Numero de execucoes descartadas antes da medicao.

    Returns:
        Dicionario com minimo, mediana e media em milissegundos.
    """
    for _ in range(aquecimento):
        func()

    amostras_ms: list[float] = []
    for _ in range(repeticoes):
        inicio = time.perf_counter()
        func()
        amostras_ms.append((time.perf_counter() - inicio) * 1000.0)

    return {
        "min_ms": min(amostras_ms),
        "median_ms": statistics.median(amostras_ms),
        "mean_ms": statistics.fmean(amostras_ms),
    }
```

### Suíte de regressão de desempenho em `pytest`

Mantenha testes de benchmark isolados (ex.: `tests/test_performance.py`) usando exclusivamente `pytest` e `pytest-benchmark`:

```python
def test_deduplicacao_em_escala(benchmark) -> None:
    """Garante desempenho consistente da deduplicacao preservando ordem."""
    entrada = [f"chave-{i % 500}" for i in range(20_000)]

    resultado = benchmark(lambda: list(dict.fromkeys(entrada)))

    assert len(resultado) == 500
```

Execução comparativa via `uv`:

```bash
# Salvar baseline antes da refatoracao
uv run --with pytest-benchmark pytest tests/test_performance.py --benchmark-save=baseline

# Comparar apos a otimizacao
uv run --with pytest-benchmark pytest tests/test_performance.py --benchmark-compare=0001_baseline
```

---

## Armadilhas Comuns de Medição

1. **Usar `time.time()` para cronometrar:** `time.time()` usa o relógio de parede do sistema operacional, sujeito a saltos de NTP e menor resolução. Use sempre `time.perf_counter()`.
2. **Usar `sys.getsizeof()` para medir contêineres:** `sys.getsizeof(lista)` mede apenas o array de ponteiros da lista, ignorando todos os objetos referenciados (inclusive `__dict__` de instâncias). Use `tracemalloc` ou `memray`.
3. **Medir uma única execução a frio:** a primeira rodada inclui importações, preenchimento de caches do SO e especialização do bytecode do CPython 3.11+. Faça warm-up e reporte mediana + p95 sobre múltiplas rodadas.
4. **Otimizar antes de travar os testes:** sem teste de equivalência em `pytest`, uma "otimização" rápida que altera arredondamento, ordenação ou casos de borda introduz defeitos silenciosos.
5. **Comparar cargas diferentes:** baseline e candidato devem rodar sobre a mesma entrada, mesma versão do Python e mesma máquina, evitando processos pesados concorrentes.
