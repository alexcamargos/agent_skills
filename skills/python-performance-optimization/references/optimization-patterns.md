# Padrões de Otimização em Python 3.10+

Catálogo de otimizações idiomáticas e verificáveis em Python 3.10+, organizadas por categoria de gargalo. Aplique apenas após confirmar o ponto quente com profiler.

## Sumário

- [Estruturas de Dados e Complexidade Algorítmica](#estruturas-de-dados-e-complexidade-algorítmica)
- [Strings, Compreensões e Built-ins em C](#strings-compreensões-e-built-ins-em-c)
- [Memória, Streaming e Slots](#memória-streaming-e-slots)
- [Caching e Memoização Seguros](#caching-e-memoização-seguros)
- [Vetorização Numérica e Tabular](#vetorização-numérica-e-tabular)
- [Paralelismo CPU-Bound e Concorrência Async I/O](#paralelismo-cpu-bound-e-concorrência-async-io)
- [Otimização de Banco de Dados](#otimização-de-banco-de-dados)

---

## Estruturas de Dados e Complexidade Algorítmica

Ganhos algorítmicos superam qualquer micro-otimização sintática por ordens de grandeza.

### Buscas O(1) com `set` / `dict` em vez de `list` O(n)

```python
def filtrar_permitidos_lento(itens: list[str], permitidos: list[str]) -> list[str]:
    """Complexidade O(n * m) por busca linear repetida em lista."""
    return [item for item in itens if item in permitidos]


def filtrar_permitidos_rapido(itens: list[str], permitidos: list[str]) -> list[str]:
    """Complexidade O(n + m) convertendo a lista de consulta para set."""
    permitidos_set = set(permitidos)
    return [item for item in itens if item in permitidos_set]
```

### Filas FIFO com `collections.deque` em vez de `list.pop(0)` / `list.insert(0, ...)`

Remover ou inserir no início de uma `list` desloca todos os elementos subsequentes (`O(n)` por operação, virando `O(n^2)` em loop). Use `collections.deque` (`O(1)` nas duas extremidades):

```python
from collections import deque


def drenar_fila(tarefas: list[str]) -> list[str]:
    """Processa itens em ordem FIFO com custo O(1) por retirada."""
    fila = deque(tarefas)
    processados: list[str] = []
    while fila:
        processados.append(fila.popleft())
    return processados
```

---

## Strings, Compreensões e Built-ins em C

### Construção de strings com `"".join(...)`

Em loops, `resultado += trecho` pode gerar realocações sucessivas conforme o texto cresce. Acumule partes em lista e junte uma única vez:

```python
def montar_csv_linha(campos: list[int]) -> str:
    """Concatena campos em tempo linear usando str.join."""
    return ",".join(str(campo) for campo in campos)
```

### List comprehensions vs. loops explícitos e `map`

- Em CPython, `[x * x for x in valores]` é mais rápido e conciso do que criar uma lista vazia e chamar `resultado.append(...)` em loop.
- **Atenção:** `list(map(lambda x: x * x, valores))` tende a ser **mais lento** que list comprehension em CPython devido ao overhead de invocar o `lambda` a cada elemento. `map(func_builtin, valores)` (ex.: `map(str, valores)`) sem `lambda` é que evita o bytecode por iteração.
- Prefira funções built-in implementadas em C (`sum`, `min`, `max`, `any`, `all`, `sorted`, `itertools`) antes de reescrever loops manuais.
- Evite *inlining* manual de funções bem fatoradas apenas para poupar chamadas: em Python 3.11+ o interpretador adaptativo reduziu esse custo, e a perda de legibilidade raramente compensa fora de loops internos extremamente quentes comprovados no `line_profiler`.

---

## Memória, Streaming e Slots

### Streaming de arquivos com iteradores em vez de `readlines()`

```python
from pathlib import Path


def contar_linhas_nao_vazias(caminho: Path) -> int:
    """Processa o arquivo linha a linha em memoria constante O(1)."""
    with caminho.open(encoding="utf-8") as arquivo:
        return sum(1 for linha in arquivo if linha.strip())
```

### `@dataclass(slots=True)` para grandes volumes de objetos

A partir do Python 3.10, `@dataclass(slots=True)` elimina o dicionário `__dict__` por instância sem sacrificar legibilidade nem tipagem:

```python
from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class PontoMedicao:
    """Registro compacto para milhoes de instancias em memoria."""

    timestamp_ns: int
    valor: float
    sensor_id: int
```

Meça a economia real com `tracemalloc` (nunca com `sys.getsizeof`, que ignora `__dict__`).

### Caches com coleta de lixo via `weakref.WeakValueDictionary`

Dicionários comuns usados como cache mantêm referências fortes e podem causar vazamento de memória em serviços contínuos. Quando o ciclo de vida do objeto pertence aos chamadores, use `WeakValueDictionary`:

```python
import weakref


class RecursoPesado:
    """Objeto elegivel para coleta de lixo quando nao ha referencias fortes."""

    def __init__(self, payload: bytes) -> None:
        self.payload = payload


_CACHE_FRACO: weakref.WeakValueDictionary[str, RecursoPesado] = (
    weakref.WeakValueDictionary()
)


def obter_recurso(chave: str, dados: bytes) -> RecursoPesado:
    """Retorna instancia em cache fraco ou cria nova sob demanda."""
    recurso = _CACHE_FRACO.get(chave)
    if recurso is None:
        recurso = RecursoPesado(dados)
        _CACHE_FRACO[chave] = recurso
    return recurso
```

---

## Caching e Memoização Seguros

Use `functools.lru_cache(maxsize=...)` para funções puras com argumentos *hashable* e entradas repetidas:

```python
from functools import lru_cache


@lru_cache(maxsize=4096)
def normalizar_codigo(bruto: str) -> str:
    """Normaliza codigo textual com cache limitado para evitar leak."""
    return bruto.strip().upper().replace("-", "")
```

**Boas práticas de cache:**
- Defina `maxsize` explícito em serviços de longa duração (`maxsize=None` cresce sem limite se as entradas tiverem alta cardinalidade).
- Evite decorar métodos de instância diretamente com `@lru_cache` quando a instância tem vida curta (o cache retém `self` e impede GC); prefira função pura no nível de módulo ou `cached_property` para atributos imutáveis da instância.
- Inspecione efetividade real via `normalizar_codigo.cache_info()` (hits vs. misses).

---

## Vetorização Numérica e Tabular

Quando o perfil mostrar tempo dominante em aritmética sobre milhares ou milhões de números, mova o loop do bytecode Python para operações vetorizadas em C:

```python
import numpy as np


def produto_escalar_vetorizado(pesos: np.ndarray, valores: np.ndarray) -> float:
    """Calcula soma ponderada em codigo nativo vetorizado."""
    return float(np.dot(pesos, valores))
```

Para pipelines tabulares com milhões de linhas, prefira APIs vetorizadas/lazy (`polars` ou `pyarrow`) em vez de iterar linha a linha (`iterrows` / `apply` em Python puro).

---

## Paralelismo CPU-Bound e Concorrência Async I/O

### CPU-bound: `concurrent.futures.ProcessPoolExecutor`

Threads em Python compartilham o GIL para bytecode puro; tarefas CPU-bound puras escalam em múltiplos núcleos com processos:

```python
from concurrent.futures import ProcessPoolExecutor


def calcular_bloco(limite: int) -> int:
    """Executa computacao CPU-bound independente."""
    return sum(i * i for i in range(limite))


def executar_em_paralelo(lotes: list[int], max_workers: int = 4) -> list[int]:
    """Distribui blocos CPU-bound entre processos de trabalho."""
    with ProcessPoolExecutor(max_workers=max_workers) as executor:
        return list(executor.map(calcular_bloco, lotes))
```

**Cuidados obrigatórios:**
- Proteja o ponto de entrada com `if __name__ == "__main__":` (obrigatório em Windows e macOS, que usam modo `spawn`).
- Só vale a pena quando o tempo de computação por tarefa supera com folga o custo de serializar argumentos e resultados via `pickle`.

### I/O-bound: `asyncio` com limite de concorrência (`Semaphore`)

Para chamadas HTTP ou I/O de rede, `asyncio` evita o bloqueio sequencial. **Nunca** execute `requests.*` ou `time.sleep()` dentro de `async def`, e sempre imponha limite de concorrência e timeout:

```python
import asyncio
import httpx


async def coletar_status(
    urls: list[str],
    concorrencia_max: int = 10,
    timeout_s: float = 10.0,
) -> list[int]:
    """Executa requisicoes HTTP concorrentes com limite de semaforo e timeout."""
    semaforo = asyncio.Semaphore(concorrencia_max)

    async def _buscar(client: httpx.AsyncClient, url: str) -> int:
        async with semaforo:
            resposta = await client.get(url)
            return resposta.status_code

    async with httpx.AsyncClient(timeout=timeout_s) as client:
        tarefas = [_buscar(client, url) for url in urls]
        return list(await asyncio.gather(*tarefas))
```

---

## Otimização de Banco de Dados

### Loteamento de escritas (`executemany` + transação única)

Fazer `conn.commit()` dentro de um loop força sincronização em disco (`fsync`) a cada registro. Agrupe em lotes (ex.: 1.000 a 10.000 linhas por transação):

```python
import sqlite3
from collections.abc import Iterable


def inserir_em_lote(conn: sqlite3.Connection, nomes: Iterable[str]) -> None:
    """Insere registros em lote com unico commit por transacao."""
    registros = [(nome,) for nome in nomes]
    with conn:
        conn.executemany("INSERT INTO users (name) VALUES (?)", registros)
```

### Índices, plano de consulta e projeção mínima

1. Inspecione o plano real antes de criar índices (`EXPLAIN QUERY PLAN` no SQLite ou `EXPLAIN (ANALYZE, BUFFERS)` no PostgreSQL).
2. Crie índices compostos alinhados à ordem dos filtros (`WHERE`) e ordenações (`ORDER BY`) mais frequentes.
3. Evite `SELECT *`: projete apenas as colunas necessárias para reduzir I/O de disco, tráfego de rede e desserialização em Python.
4. Em serviços web/workers, reutilize conexões via pool em vez de abrir e fechar conexão por requisição.
