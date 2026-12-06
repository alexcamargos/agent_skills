#!/usr/bin/env python3
"""CLI deterministica para varredura estatica, profiling e comparacao de desempenho.

Utiliza exclusivamente a biblioteca padrao do Python 3.10+.

Subcomandos:
    scan <target_path> [--json]
    profile <file.py:callable> [--warmup N] [--runs N] [--top N] [--json]
        [--output FILE]
    compare <baseline.json> <candidate.json> [--min-speedup X]
        [--max-memory-growth R] [--json]

Codigos de saida:
    0: Sucesso (sem achados bloqueantes em `scan`, perfil coletado em `profile`,
       ou comparacao aprovada sem regressao em `compare`).
    1: Achado bloqueante ('critical' ou 'high') em `scan`, ou regressao / ganho
       insuficiente em `compare`.
    2: Erro de uso, argumentos invalidos, arquivo inexistente ou JSON malformado.
"""

from __future__ import annotations

import argparse
import ast
import cProfile
import importlib.util
import json
import pstats
import statistics
import sys
import time
import tracemalloc
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

IGNORED_DIRS = frozenset(
    {
        ".git",
        ".hg",
        ".mypy_cache",
        ".pytest_cache",
        ".ruff_cache",
        ".venv",
        "__pycache__",
        "build",
        "dist",
        "node_modules",
        "scratch",
        "venv",
    }
)
SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}
BLOCKING_REQUEST_METHODS = frozenset(
    {"delete", "get", "head", "options", "patch", "post", "put", "request"}
)


@dataclass(frozen=True)
class PerfFinding:
    """Apontamento individual de antipadrao de desempenho detectado via AST.

    Attributes:
        rule_id: Codigo identificador da regra (ex.: 'PERF-001').
        severity: Nivel do achado ('critical', 'high', 'medium' ou 'low').
        message: Descricao objetiva do gargalo potencial.
        path: Caminho relativo POSIX do arquivo analisado.
        line: Numero da linha onde o padrao foi encontrado, se aplicavel.
    """

    rule_id: str
    severity: str
    message: str
    path: str = "."
    line: int | None = None


@dataclass
class StaticScanReport:
    """Relatorio consolidado da varredura estatica de desempenho.

    Attributes:
        target: Caminho absoluto do arquivo ou diretorio analisado.
        approved: True quando nao ha achados 'critical' ou 'high'.
        critical_count: Quantidade de achados criticos.
        high_count: Quantidade de achados altos.
        medium_count: Quantidade de achados medios.
        low_count: Quantidade de achados baixos.
        scanned_files: Quantidade de arquivos Python analisados.
        findings: Lista ordenada de apontamentos detectados.
    """

    target: str
    approved: bool
    critical_count: int
    high_count: int
    medium_count: int
    low_count: int
    scanned_files: int
    findings: list[PerfFinding] = field(default_factory=list)


@dataclass(frozen=True)
class HotFunction:
    """Resumo de funcao quente capturada pelo cProfile.

    Attributes:
        function: Nome da funcao capturada.
        location: Arquivo e linha no formato 'arquivo:linha'.
        ncalls: Numero total de chamadas executadas.
        tottime_ms: Tempo exclusivo na funcao em milissegundos.
        cumtime_ms: Tempo cumulativo incluindo subchamadas em milissegundos.
    """

    function: str
    location: str
    ncalls: int
    tottime_ms: float
    cumtime_ms: float


@dataclass(frozen=True)
class MemoryHotspot:
    """Ponto quente de alocacao de memoria capturado pelo tracemalloc.

    Attributes:
        location: Arquivo e linha de alocacao.
        size_kib: Memoria acumulada no ponto em KiB.
        count: Quantidade de blocos alocados.
    """

    location: str
    size_kib: float
    count: int


@dataclass
class ProfileReport:
    """Relatorio de perfil de tempo, CPU e memoria de um callable Python.

    Attributes:
        target: Especificacao do alvo no formato 'caminho:callable'.
        python_version: Versao do interpretador Python utilizada na medicao.
        warmup: Numero de execucoes de aquecimento descartadas.
        runs: Numero de execucoes cronometradas.
        min_ms: Menor latencia observada em milissegundos.
        median_ms: Latencia mediana em milissegundos.
        mean_ms: Latencia media em milissegundos.
        p95_ms: Percentil 95 de latencia em milissegundos.
        max_ms: Maior latencia observada em milissegundos.
        current_memory_kib: Memoria ativa ao fim da execucao rastreada em KiB.
        peak_memory_kib: Pico de memoria alocada na execucao rastreada em KiB.
        hot_functions: Top funcoes ordenadas por tempo cumulativo.
        memory_hotspots: Top pontos de alocacao ordenados por tamanho.
    """

    target: str
    python_version: str
    warmup: int
    runs: int
    min_ms: float
    median_ms: float
    mean_ms: float
    p95_ms: float
    max_ms: float
    current_memory_kib: float
    peak_memory_kib: float
    hot_functions: list[HotFunction] = field(default_factory=list)
    memory_hotspots: list[MemoryHotspot] = field(default_factory=list)


@dataclass(frozen=True)
class ComparisonReport:
    """Resultado da comparacao entre baseline e candidato otimizado.

    Attributes:
        baseline_target: Identificador do alvo na linha de base.
        candidate_target: Identificador do alvo no candidato.
        baseline_median_ms: Mediana de latencia da linha de base em ms.
        candidate_median_ms: Mediana de latencia do candidato em ms.
        speedup: Razao baseline_median_ms / candidate_median_ms.
        latency_delta_pct: Variacao percentual da mediana (negativo = mais rapido).
        baseline_peak_memory_kib: Pico de memoria da linha de base em KiB.
        candidate_peak_memory_kib: Pico de memoria do candidato em KiB.
        memory_delta_pct: Variacao percentual do pico de memoria.
        verdict: Classificacao final ('IMPROVED', 'NEUTRAL' ou 'REGRESSED').
        approved: True se atende aos limiares de speedup e crescimento de memoria.
    """

    baseline_target: str
    candidate_target: str
    baseline_median_ms: float
    candidate_median_ms: float
    speedup: float
    latency_delta_pct: float
    baseline_peak_memory_kib: float
    candidate_peak_memory_kib: float
    memory_delta_pct: float
    verdict: str
    approved: bool


def _iter_python_files(target: Path) -> list[Path]:
    """Lista arquivos `.py` sob um arquivo ou diretorio ignorando caches.

    Args:
        target: Arquivo Python unico ou diretorio raiz a inspecionar.

    Returns:
        Lista ordenada de caminhos `.py`.
    """
    if target.is_file():
        return [target] if target.suffix == ".py" else []

    files: list[Path] = []
    for path in sorted(target.rglob("*.py")):
        rel_parts = path.relative_to(target).parts
        if any(part in IGNORED_DIRS for part in rel_parts):
            continue
        files.append(path)
    return files


def _resolve_call_name(node: ast.AST) -> str | None:
    """Extrai o nome qualificado de uma expressao de chamada na AST.

    Args:
        node: No AST correspondente ao atributo `func` de `ast.Call`.

    Returns:
        Nome qualificado (ex.: 'time.time' ou 'requests.get') ou None.
    """
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        base = _resolve_call_name(node.value)
        return f"{base}.{node.attr}" if base else node.attr
    return None


def _is_string_expression(node: ast.AST) -> bool:
    """Indica se um no AST produz explicitamente uma string.

    Args:
        node: Expressao AST a avaliar.

    Returns:
        True para literal `str`, f-string (`JoinedStr`) ou chamada `str(...)`.
    """
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return True
    if isinstance(node, ast.JoinedStr):
        return True
    if isinstance(node, ast.Call) and _resolve_call_name(node.func) == "str":
        return True
    return False


def _is_zero_literal(node: ast.AST) -> bool:
    """Verifica se o no AST representa exatamente o inteiro literal `0`.

    Args:
        node: Argumento AST a inspecionar.

    Returns:
        True quando o argumento e o inteiro `0` (nao booleano).
    """
    return (
        isinstance(node, ast.Constant)
        and isinstance(node.value, int)
        and not isinstance(node.value, bool)
        and node.value == 0
    )


class _PerfAstVisitor(ast.NodeVisitor):
    """Visitor AST para detectar antipadroes de desempenho em arquivos Python."""

    def __init__(self, rel_path: str) -> None:
        """Inicializa o visitor para um arquivo especifico.

        Args:
            rel_path: Caminho relativo POSIX do arquivo inspecionado.
        """
        self.rel_path = rel_path
        self.findings: list[PerfFinding] = []
        self._loop_depth = 0
        self._async_depth = 0
        self._str_vars_stack: list[set[str]] = [set()]

    def _current_str_vars(self) -> set[str]:
        """Retorna o conjunto de variaveis sabidamente string no escopo atual.

        Returns:
            Conjunto mutavel de nomes de variaveis string do escopo ativo.
        """
        return self._str_vars_stack[-1]

    def _scan_function_time_calls(
        self, node: ast.FunctionDef | ast.AsyncFunctionDef
    ) -> None:
        """Detecta uso de `time.time()` para medicao de tempo decorrido.

        Args:
            node: Definicao de funcao sincrona ou assincrona.
        """
        time_call_lines: list[int] = []
        for subnode in ast.walk(node):
            if (
                isinstance(subnode, ast.Call)
                and _resolve_call_name(subnode.func) == "time.time"
            ):
                time_call_lines.append(subnode.lineno)

        if len(time_call_lines) >= 2:
            self.findings.append(
                PerfFinding(
                    rule_id="PERF-002",
                    severity="medium",
                    message=(
                        "Multiplas chamadas a time.time() na mesma funcao indicam "
                        "medicao de duracao; prefira time.perf_counter()."
                    ),
                    path=self.rel_path,
                    line=time_call_lines[0],
                )
            )

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        """Visita funcao sincrona com novo escopo de variaveis string.

        Args:
            node: No AST da definicao de funcao.
        """
        self._scan_function_time_calls(node)
        self._str_vars_stack.append(set())
        prev_loop = self._loop_depth
        prev_async = self._async_depth
        self._loop_depth = 0
        self._async_depth = 0
        try:
            self.generic_visit(node)
        finally:
            self._loop_depth = prev_loop
            self._async_depth = prev_async
            self._str_vars_stack.pop()

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        """Visita corrotina assincrona marcando contexto async ativo.

        Args:
            node: No AST da definicao de funcao `async def`.
        """
        self._scan_function_time_calls(node)
        self._str_vars_stack.append(set())
        prev_loop = self._loop_depth
        prev_async = self._async_depth
        self._loop_depth = 0
        self._async_depth = prev_async + 1
        try:
            self.generic_visit(node)
        finally:
            self._loop_depth = prev_loop
            self._async_depth = prev_async
            self._str_vars_stack.pop()

    def visit_Assign(self, node: ast.Assign) -> None:
        """Registra variaveis inicializadas explicitamente como string.

        Args:
            node: No AST de atribuicao simples.
        """
        if _is_string_expression(node.value):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    self._current_str_vars().add(target.id)
        self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        """Registra variaveis anotadas ou inicializadas como `str`.

        Args:
            node: No AST de atribuicao anotada.
        """
        if isinstance(node.target, ast.Name):
            is_str_ann = (
                isinstance(node.annotation, ast.Name) and node.annotation.id == "str"
            )
            is_str_val = node.value is not None and _is_string_expression(node.value)
            if is_str_ann or is_str_val:
                self._current_str_vars().add(node.target.id)
        self.generic_visit(node)

    def visit_For(self, node: ast.For) -> None:
        """Incrementa profundidade de loop ao visitar `for`.

        Args:
            node: No AST do loop `for`.
        """
        self._loop_depth += 1
        try:
            self.generic_visit(node)
        finally:
            self._loop_depth -= 1

    def visit_AsyncFor(self, node: ast.AsyncFor) -> None:
        """Incrementa profundidade de loop ao visitar `async for`.

        Args:
            node: No AST do loop `async for`.
        """
        self._loop_depth += 1
        try:
            self.generic_visit(node)
        finally:
            self._loop_depth -= 1

    def visit_While(self, node: ast.While) -> None:
        """Incrementa profundidade de loop ao visitar `while`.

        Args:
            node: No AST do loop `while`.
        """
        self._loop_depth += 1
        try:
            self.generic_visit(node)
        finally:
            self._loop_depth -= 1

    def visit_AugAssign(self, node: ast.AugAssign) -> None:
        """Detecta concatenacao de string (`+=`) dentro de loop (`PERF-001`).

        Args:
            node: No AST de atribuicao aumentada.
        """
        if self._loop_depth > 0 and isinstance(node.op, ast.Add):
            target_is_str = (
                isinstance(node.target, ast.Name)
                and node.target.id in self._current_str_vars()
            )
            if target_is_str or _is_string_expression(node.value):
                self.findings.append(
                    PerfFinding(
                        rule_id="PERF-001",
                        severity="high",
                        message=(
                            "Concatenacao de string com '+=' dentro de loop; "
                            "acumule em lista e use ''.join(...)."
                        ),
                        path=self.rel_path,
                        line=node.lineno,
                    )
                )
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        """Detecta readlines(), commit em loop, pop(0)/insert(0) e bloqueios async.

        Args:
            node: No AST de chamada de funcao ou metodo.
        """
        call_name = _resolve_call_name(node.func)

        if isinstance(node.func, ast.Attribute):
            method = node.func.attr

            if method == "readlines":
                self.findings.append(
                    PerfFinding(
                        rule_id="PERF-003",
                        severity="medium",
                        message=(
                            "Chamada a .readlines() carrega o arquivo inteiro em "
                            "memoria; itere diretamente sobre o descritor de arquivo."
                        ),
                        path=self.rel_path,
                        line=node.lineno,
                    )
                )

            if self._loop_depth > 0 and method == "commit":
                self.findings.append(
                    PerfFinding(
                        rule_id="PERF-004",
                        severity="high",
                        message=(
                            "Chamada a .commit() dentro de loop causa sobrecarga de "
                            "transacao por item; agrupe em lotes com executemany()."
                        ),
                        path=self.rel_path,
                        line=node.lineno,
                    )
                )

            if self._loop_depth > 0 and method in {"pop", "insert"}:
                if node.args and _is_zero_literal(node.args[0]):
                    self.findings.append(
                        PerfFinding(
                            rule_id="PERF-005",
                            severity="high",
                            message=(
                                f"Chamada a .{method}(0, ...) dentro de loop tem custo "
                                "O(n) por iteracao; prefira collections.deque."
                            ),
                            path=self.rel_path,
                            line=node.lineno,
                        )
                    )

        if self._async_depth > 0 and call_name is not None:
            is_blocking_sleep = call_name == "time.sleep"
            is_blocking_requests = (
                call_name.startswith("requests.")
                and call_name.split(".", maxsplit=1)[1] in BLOCKING_REQUEST_METHODS
            )
            if is_blocking_sleep or is_blocking_requests:
                self.findings.append(
                    PerfFinding(
                        rule_id="PERF-006",
                        severity="high",
                        message=(
                            f"Chamada bloqueante '{call_name}()' dentro de corrotina "
                            "async def trava o event loop; use equivalente assincrono."
                        ),
                        path=self.rel_path,
                        line=node.lineno,
                    )
                )

        self.generic_visit(node)


def scan_path(target_path: Path) -> StaticScanReport:
    """Executa varredura estatica AST de antipadroes de desempenho.

    Args:
        target_path: Arquivo `.py` ou diretorio raiz do projeto Python.

    Returns:
        Instancia de StaticScanReport com achados ordenados por severidade.

    Raises:
        FileNotFoundError: Se o caminho informado nao existir.
    """
    resolved = target_path.resolve()
    if not resolved.exists():
        raise FileNotFoundError(f"Caminho nao encontrado: {target_path}")

    base_dir = resolved.parent if resolved.is_file() else resolved
    python_files = _iter_python_files(resolved)
    findings: list[PerfFinding] = []

    for py_file in python_files:
        rel_path = py_file.relative_to(base_dir).as_posix()
        try:
            source = py_file.read_text(encoding="utf-8")
        except UnicodeDecodeError as err:
            findings.append(
                PerfFinding(
                    rule_id="PERF-007",
                    severity="critical",
                    message=f"Arquivo fora da codificacao UTF-8: {err}",
                    path=rel_path,
                    line=None,
                )
            )
            continue

        try:
            tree = ast.parse(source, filename=rel_path)
        except SyntaxError as err:
            findings.append(
                PerfFinding(
                    rule_id="PERF-007",
                    severity="critical",
                    message=f"Erro de sintaxe Python impede analise: {err.msg}",
                    path=rel_path,
                    line=err.lineno,
                )
            )
            continue

        visitor = _PerfAstVisitor(rel_path)
        visitor.visit(tree)
        findings.extend(visitor.findings)

    findings.sort(
        key=lambda item: (
            SEVERITY_ORDER.get(item.severity, 99),
            item.path,
            item.line or 0,
            item.rule_id,
        )
    )

    critical = sum(1 for item in findings if item.severity == "critical")
    high = sum(1 for item in findings if item.severity == "high")
    medium = sum(1 for item in findings if item.severity == "medium")
    low = sum(1 for item in findings if item.severity == "low")

    return StaticScanReport(
        target=str(resolved),
        approved=(critical == 0 and high == 0),
        critical_count=critical,
        high_count=high,
        medium_count=medium,
        low_count=low,
        scanned_files=len(python_files),
        findings=findings,
    )


def _load_target_callable(target_spec: str) -> tuple[Callable[[], Any], str]:
    """Carrega um callable sem argumentos a partir de 'caminho.py:funcao'.

    Args:
        target_spec: Especificacao no formato 'arquivo.py:nome_funcao'.

    Returns:
        Tupla contendo o callable carregado e o identificador normalizado.

    Raises:
        ValueError: Se o formato da especificacao for invalido ou o atributo
            nao for invocavel.
        FileNotFoundError: Se o arquivo Python informado nao existir.
    """
    if ":" not in target_spec:
        raise ValueError(
            "Alvo invalido. Use o formato 'caminho/arquivo.py:nome_funcao'."
        )

    file_part, func_name = target_spec.rsplit(":", maxsplit=1)
    if not file_part.strip() or not func_name.strip():
        raise ValueError(
            "Alvo invalido. Informe tanto o arquivo quanto o nome da funcao."
        )

    file_path = Path(file_part).resolve()
    if not file_path.is_file():
        raise FileNotFoundError(f"Arquivo Python nao encontrado: {file_part}")

    module_name = f"_perf_target_{abs(hash(str(file_path)))}"
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec is None or spec.loader is None:
        raise ValueError(f"Nao foi possivel carregar o modulo Python: {file_path}")

    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)

    target_obj = getattr(module, func_name, None)
    if target_obj is None or not callable(target_obj):
        raise ValueError(
            f"Callable '{func_name}' nao encontrado ou nao invocavel em '{file_path}'."
        )

    return target_obj, f"{file_path.name}:{func_name}"


def _percentile(sorted_values: list[float], pct: float) -> float:
    """Calcula percentil linear sobre uma lista ja ordenada.

    Args:
        sorted_values: Valores numericos ordenados em ordem crescente.
        pct: Percentil desejado no intervalo [0, 100].

    Returns:
        Valor interpolado do percentil.
    """
    if len(sorted_values) == 1:
        return sorted_values[0]
    rank = (pct / 100.0) * (len(sorted_values) - 1)
    lower = int(rank)
    upper = min(lower + 1, len(sorted_values) - 1)
    weight = rank - lower
    return sorted_values[lower] * (1.0 - weight) + sorted_values[upper] * weight


def profile_target(
    target_spec: str,
    warmup: int = 1,
    runs: int = 5,
    top: int = 10,
) -> ProfileReport:
    """Executa profiling deterministico de latencia, cProfile e tracemalloc.

    Args:
        target_spec: Especificacao 'arquivo.py:funcao' (callable sem argumentos).
        warmup: Numero de rodadas iniciais descartadas.
        runs: Numero de rodadas cronometradas com time.perf_counter().
        top: Quantidade maxima de hotspots de CPU e memoria no relatorio.

    Returns:
        Instancia de ProfileReport com estatisticas consolidadas.

    Raises:
        ValueError: Se warmup < 0, runs < 1, top < 1 ou target_spec invalido.
        FileNotFoundError: Se o arquivo alvo nao existir.
    """
    if warmup < 0:
        raise ValueError("O parametro --warmup deve ser >= 0.")
    if runs < 1:
        raise ValueError("O parametro --runs deve ser >= 1.")
    if top < 1:
        raise ValueError("O parametro --top deve ser >= 1.")

    target_fn, normalized_name = _load_target_callable(target_spec)

    for _ in range(warmup):
        target_fn()

    samples_ms: list[float] = []
    for _ in range(runs):
        start = time.perf_counter()
        target_fn()
        samples_ms.append((time.perf_counter() - start) * 1000.0)

    samples_sorted = sorted(samples_ms)

    profiler = cProfile.Profile()
    profiler.enable()
    try:
        target_fn()
    finally:
        profiler.disable()

    stats = pstats.Stats(profiler)
    hot_entries: list[HotFunction] = []
    for (filename, lineno, func_name), (
        _cc,
        ncalls,
        tottime,
        cumtime,
        _callers,
    ) in stats.stats.items():
        short_file = Path(filename).name if filename not in {"~", ""} else filename
        hot_entries.append(
            HotFunction(
                function=func_name,
                location=f"{short_file}:{lineno}",
                ncalls=int(ncalls),
                tottime_ms=round(tottime * 1000.0, 4),
                cumtime_ms=round(cumtime * 1000.0, 4),
            )
        )
    hot_entries.sort(
        key=lambda item: (item.cumtime_ms, item.tottime_ms),
        reverse=True,
    )

    tracemalloc.start()
    try:
        target_fn()
        current_bytes, peak_bytes = tracemalloc.get_traced_memory()
        snapshot = tracemalloc.take_snapshot()
    finally:
        tracemalloc.stop()

    mem_entries: list[MemoryHotspot] = []
    for stat in snapshot.statistics("lineno")[:top]:
        frame = stat.traceback[0]
        mem_entries.append(
            MemoryHotspot(
                location=f"{Path(frame.filename).name}:{frame.lineno}",
                size_kib=round(stat.size / 1024.0, 3),
                count=int(stat.count),
            )
        )

    py_ver = (
        f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    )

    return ProfileReport(
        target=normalized_name,
        python_version=py_ver,
        warmup=warmup,
        runs=runs,
        min_ms=round(samples_sorted[0], 4),
        median_ms=round(statistics.median(samples_sorted), 4),
        mean_ms=round(statistics.fmean(samples_sorted), 4),
        p95_ms=round(_percentile(samples_sorted, 95.0), 4),
        max_ms=round(samples_sorted[-1], 4),
        current_memory_kib=round(current_bytes / 1024.0, 3),
        peak_memory_kib=round(peak_bytes / 1024.0, 3),
        hot_functions=hot_entries[:top],
        memory_hotspots=mem_entries,
    )


def compare_profiles(
    baseline_path: Path,
    candidate_path: Path,
    min_speedup: float = 1.0,
    max_memory_growth: float = 0.25,
) -> ComparisonReport:
    """Compara dois relatorios JSON gerados por `profile`.

    Args:
        baseline_path: Caminho para o arquivo JSON da linha de base.
        candidate_path: Caminho para o arquivo JSON do candidato.
        min_speedup: Speedup minimo exigido para aprovacao (padrao 1.0).
        max_memory_growth: Crescimento relativo maximo tolerado de memoria (ex.: 0.25).

    Returns:
        Instancia de ComparisonReport com deltas e veredito objetivo.

    Raises:
        FileNotFoundError: Se algum dos arquivos JSON nao existir.
        ValueError: Se o JSON for invalido ou nao contiver campos obrigatorios.
    """
    if min_speedup <= 0:
        raise ValueError("O parametro --min-speedup deve ser > 0.")
    if max_memory_growth < 0:
        raise ValueError("O parametro --max-memory-growth deve ser >= 0.")

    for path in (baseline_path, candidate_path):
        if not path.is_file():
            raise FileNotFoundError(f"Arquivo de perfil nao encontrado: {path}")

    try:
        base = json.loads(baseline_path.read_text(encoding="utf-8"))
        cand = json.loads(candidate_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as err:
        raise ValueError(f"JSON invalido ao carregar perfil: {err}") from err

    required_keys = ("target", "median_ms", "peak_memory_kib")
    for label, payload in (("baseline", base), ("candidate", cand)):
        if not isinstance(payload, dict) or not all(
            key in payload for key in required_keys
        ):
            raise ValueError(
                f"Relatorio '{label}' deve ser JSON com campos {required_keys}."
            )

    base_ms = float(base["median_ms"])
    cand_ms = float(cand["median_ms"])
    base_mem = float(base["peak_memory_kib"])
    cand_mem = float(cand["peak_memory_kib"])

    if base_ms <= 0 or cand_ms <= 0:
        raise ValueError("Latencias medianas devem ser positivas para comparacao.")

    speedup = base_ms / cand_ms
    latency_delta_pct = ((cand_ms - base_ms) / base_ms) * 100.0
    if base_mem > 0:
        memory_delta_pct = ((cand_mem - base_mem) / base_mem) * 100.0
    else:
        memory_delta_pct = 0.0 if cand_mem == 0 else 100.0

    memory_ok = memory_delta_pct <= (max_memory_growth * 100.0)
    speed_ok = speedup >= min_speedup
    approved = speed_ok and memory_ok

    if not approved:
        verdict = "REGRESSED"
    elif speedup >= 1.05 or memory_delta_pct <= -10.0:
        verdict = "IMPROVED"
    else:
        verdict = "NEUTRAL"

    return ComparisonReport(
        baseline_target=str(base["target"]),
        candidate_target=str(cand["target"]),
        baseline_median_ms=round(base_ms, 4),
        candidate_median_ms=round(cand_ms, 4),
        speedup=round(speedup, 3),
        latency_delta_pct=round(latency_delta_pct, 2),
        baseline_peak_memory_kib=round(base_mem, 3),
        candidate_peak_memory_kib=round(cand_mem, 3),
        memory_delta_pct=round(memory_delta_pct, 2),
        verdict=verdict,
        approved=approved,
    )


def format_scan_markdown(report: StaticScanReport) -> str:
    """Formata o relatorio de varredura estatica em Markdown objetivo.

    Args:
        report: Relatorio consolidado produzido por `scan_path`.

    Returns:
        Documento Markdown pronto para exibicao.
    """
    status = "APROVADO" if report.approved else "REPROVADO"
    lines = [
        f"# Varredura Estatica de Desempenho Python - {status}",
        "",
        f"- **Alvo:** `{report.target}`",
        f"- **Arquivos Python analisados:** `{report.scanned_files}`",
        f"- **Criticos:** `{report.critical_count}` | **Altos:** `{report.high_count}` "
        f"| **Medios:** `{report.medium_count}` | **Baixos:** `{report.low_count}`",
        "",
    ]

    if not report.findings:
        lines.append("Nenhum antipadrao estatico de desempenho detectado.")
        return "\n".join(lines) + "\n"

    lines.extend(
        [
            "| Severidade | Regra | Local | Diagnostico |",
            "| :--- | :--- | :--- | :--- |",
        ]
    )
    for item in report.findings:
        loc = f"{item.path}:{item.line}" if item.line is not None else item.path
        lines.append(
            f"| {item.severity} | `{item.rule_id}` | `{loc}` | {item.message} |"
        )
    return "\n".join(lines) + "\n"


def format_profile_markdown(report: ProfileReport) -> str:
    """Formata o relatorio de profiling em Markdown objetivo.

    Args:
        report: Relatorio consolidado produzido por `profile_target`.

    Returns:
        Documento Markdown com estatisticas de tempo, CPU e memoria.
    """
    lines = [
        f"# Perfil de Desempenho - `{report.target}`",
        "",
        f"- **Python:** `{report.python_version}` | **Warmup:** `{report.warmup}` "
        f"| **Runs:** `{report.runs}`",
        f"- **Latencia (ms):** min `{report.min_ms}` | mediana `{report.median_ms}` "
        f"| media `{report.mean_ms}` | p95 `{report.p95_ms}` | max `{report.max_ms}`",
        f"- **Memoria (`tracemalloc`):** atual `{report.current_memory_kib} KiB` "
        f"| pico `{report.peak_memory_kib} KiB`",
        "",
        "## Top Funcoes (cProfile)",
        "",
        "| Funcao | Local | Chamadas | Tottime (ms) | Cumtime (ms) |",
        "| :--- | :--- | :---: | :---: | :---: |",
    ]
    for fn in report.hot_functions:
        lines.append(
            f"| `{fn.function}` | `{fn.location}` | {fn.ncalls} "
            f"| {fn.tottime_ms:.4f} | {fn.cumtime_ms:.4f} |"
        )

    lines.extend(
        [
            "",
            "## Top Alocacoes (tracemalloc)",
            "",
            "| Local | Tamanho (KiB) | Blocos |",
            "| :--- | :---: | :---: |",
        ]
    )
    for mem in report.memory_hotspots:
        lines.append(f"| `{mem.location}` | {mem.size_kib:.3f} | {mem.count} |")

    return "\n".join(lines) + "\n"


def format_comparison_markdown(report: ComparisonReport) -> str:
    """Formata o comparativo baseline vs. candidato em Markdown.

    Args:
        report: Relatorio produzido por `compare_profiles`.

    Returns:
        Tabela Markdown com speedup, variacoes e veredito.
    """
    lines = [
        f"# Comparativo de Desempenho - {report.verdict}",
        "",
        f"- **Baseline:** `{report.baseline_target}`",
        f"- **Candidato:** `{report.candidate_target}`",
        f"- **Aprovado:** `{'Sim' if report.approved else 'Nao'}`",
        "",
        "| Metrica | Baseline | Candidato | Delta / Speedup |",
        "| :--- | :---: | :---: | :---: |",
        (
            f"| Latencia mediana (ms) | `{report.baseline_median_ms}` "
            f"| `{report.candidate_median_ms}` "
            f"| `{report.speedup}x` (`{report.latency_delta_pct:+.2f}%`) |"
        ),
        (
            f"| Pico de memoria (KiB) | `{report.baseline_peak_memory_kib}` "
            f"| `{report.candidate_peak_memory_kib}` "
            f"| `{report.memory_delta_pct:+.2f}%` |"
        ),
    ]
    return "\n".join(lines) + "\n"


def build_parser() -> argparse.ArgumentParser:
    """Constroi o parser de argumentos da CLI.

    Returns:
        Instancia configurada de argparse.ArgumentParser.
    """
    parser = argparse.ArgumentParser(
        prog="perf_profile_cli.py",
        description=(
            "CLI deterministica para varredura estatica, profiling (cProfile + "
            "tracemalloc) e comparacao de desempenho Python 3.10+."
        ),
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    scan_parser = subparsers.add_parser(
        "scan",
        help="Executa varredura estatica AST de antipadroes de desempenho.",
    )
    scan_parser.add_argument(
        "target",
        help="Arquivo .py ou diretorio raiz do projeto Python.",
    )
    scan_parser.add_argument(
        "--json",
        action="store_true",
        help="Emite o relatorio em formato JSON estruturado.",
    )

    profile_parser = subparsers.add_parser(
        "profile",
        help="Coleta baseline de tempo, cProfile e tracemalloc para um callable.",
    )
    profile_parser.add_argument(
        "target",
        help="Especificacao no formato 'caminho/arquivo.py:funcao'.",
    )
    profile_parser.add_argument(
        "--warmup",
        type=int,
        default=1,
        help="Numero de execucoes de aquecimento descartadas (padrao: 1).",
    )
    profile_parser.add_argument(
        "--runs",
        type=int,
        default=5,
        help="Numero de execucoes cronometradas (padrao: 5).",
    )
    profile_parser.add_argument(
        "--top",
        type=int,
        default=10,
        help="Numero maximo de funcoes e alocacoes listadas (padrao: 10).",
    )
    profile_parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Caminho opcional para salvar o perfil em JSON (ex.: scratch/base.json).",
    )
    profile_parser.add_argument(
        "--json",
        action="store_true",
        help="Emite o relatorio em JSON no stdout.",
    )

    compare_parser = subparsers.add_parser(
        "compare",
        help="Compara dois perfis JSON (baseline vs. candidato).",
    )
    compare_parser.add_argument(
        "baseline",
        help="Caminho do arquivo JSON da linha de base.",
    )
    compare_parser.add_argument(
        "candidate",
        help="Caminho do arquivo JSON do candidato.",
    )
    compare_parser.add_argument(
        "--min-speedup",
        type=float,
        default=1.0,
        help="Speedup minimo exigido para aprovacao (padrao: 1.0).",
    )
    compare_parser.add_argument(
        "--max-memory-growth",
        type=float,
        default=0.25,
        help="Crescimento relativo maximo tolerado de memoria (padrao: 0.25 = 25%%).",
    )
    compare_parser.add_argument(
        "--json",
        action="store_true",
        help="Emite o comparativo em JSON estruturado.",
    )

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Ponto de entrada principal da CLI de desempenho Python.

    Args:
        argv: Lista opcional de argumentos CLI; quando None, usa sys.argv[1:].

    Returns:
        Codigo de saida POSIX (0 sucesso, 1 reprovado/regressao, 2 erro de uso).
    """
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "scan":
            report = scan_path(Path(args.target))
            if args.json:
                print(json.dumps(asdict(report), indent=2, ensure_ascii=False))
            else:
                print(format_scan_markdown(report), end="")
            return 0 if report.approved else 1

        if args.command == "profile":
            profile_report = profile_target(
                args.target,
                warmup=args.warmup,
                runs=args.runs,
                top=args.top,
            )
            payload_json = json.dumps(
                asdict(profile_report), indent=2, ensure_ascii=False
            )
            if args.output is not None:
                args.output.parent.mkdir(parents=True, exist_ok=True)
                args.output.write_text(payload_json + "\n", encoding="utf-8")
            if args.json:
                print(payload_json)
            else:
                print(format_profile_markdown(profile_report), end="")
            return 0

        if args.command == "compare":
            comp_report = compare_profiles(
                Path(args.baseline),
                Path(args.candidate),
                min_speedup=args.min_speedup,
                max_memory_growth=args.max_memory_growth,
            )
            if args.json:
                print(json.dumps(asdict(comp_report), indent=2, ensure_ascii=False))
            else:
                print(format_comparison_markdown(comp_report), end="")
            return 0 if comp_report.approved else 1

    except (FileNotFoundError, NotADirectoryError, ValueError, OSError) as err:
        print(f"Erro: {err}", file=sys.stderr)
        return 2

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
