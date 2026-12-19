#!/usr/bin/env python3
"""Linter deterministico de conformidade editorial e de canal.

Valida regras estruturais e estilisticas para pecas produzidas pela skill
``fluxo-editorial`` nos canais ``blog``, ``linkedin``,
``comentario`` e ``email``, utilizando apenas a biblioteca padrao do Python.

Uso:
    channel_lint.py --channel blog artigo.md
    channel_lint.py --channel linkedin --json post.md
    cat comentario.md | channel_lint.py --channel comentario -

Codigos de saida:
    0: Aprovado (nenhuma violacao bloqueante de severidade ``error``).
    1: Reprovado (uma ou mais violacoes de severidade ``error``).
    2: Erro de uso ou entrada (canal invalido, arquivo ausente ou ilegivel).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

CHANNEL_WORD_BANDS: dict[str, tuple[int, int]] = {
    "blog": (600, 1500),
    "linkedin": (150, 350),
    "comentario": (40, 140),
    "email": (100, 300),
}

SUPPORTED_CHANNELS: tuple[str, ...] = tuple(CHANNEL_WORD_BANDS.keys())

BLACKLISTED_LINKEDIN_TAGS: frozenset[str] = frozenset(
    {
        "sucesso",
        "foco",
        "inovacao",
        "transformacaodigital",
        "futurodotrabalho",
        "dicadodia",
        "gratidao",
        "mindset",
    }
)

GENERIC_BLOG_HEADINGS: frozenset[str] = frozenset(
    {
        "introducao",
        "o problema",
        "conclusao",
        "consideracoes finais",
    }
)

SYCOPHANTIC_OPENERS: tuple[str, ...] = (
    "excelente post",
    "otimo post",
    "otimo artigo",
    "excelente artigo",
    "parabens pelo post",
    "parabens pelo artigo",
    "concordo plenamente",
    "muito pertinente",
    "que reflexao",
    "adorei o texto",
    "sensacional",
)

AI_CLICHE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("divisor de águas", re.compile(r"\bdivisor\s+de\s+[aá]guas\b", re.IGNORECASE)),
    ("cenário dinâmico", re.compile(r"\bcen[aá]rio\s+din[aâ]mico\b", re.IGNORECASE)),
    (
        "não se trata apenas de",
        re.compile(r"\bn[aã]o\s+se\s+trata\s+apenas\s+de\b", re.IGNORECASE),
    ),
    ("garantindo assim", re.compile(r"\bgarantindo\s+assim\b", re.IGNORECASE)),
    ("vale ressaltar", re.compile(r"\bvale\s+ressaltar\b", re.IGNORECASE)),
    (
        "em última análise",
        re.compile(r"\bem\s+[uú]ltima\s+an[aá]lise\b", re.IGNORECASE),
    ),
    ("certamente!", re.compile(r"\bcertamente\s*!", re.IGNORECASE)),
    (
        "espero ter ajudado",
        re.compile(r"\bespero\s+ter\s+ajudado\b", re.IGNORECASE),
    ),
    ("mergulhar fundo", re.compile(r"\bmergulhar\s+fundo\b", re.IGNORECASE)),
    (
        "farol de inovação",
        re.compile(r"\bfarol\s+de\s+inova[cç][aã]o\b", re.IGNORECASE),
    ),
    (
        "no mundo acelerado de hoje",
        re.compile(r"\bno\s+mundo\s+acelerado\s+de\s+hoje\b", re.IGNORECASE),
    ),
)

ORAL_CONTRACTIONS_RE = re.compile(
    r"\b(?:pra|pro|t[aá]|n[eé]|t[oô]|vc)\b",
    re.IGNORECASE,
)
KEBAB_CASE_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
PASCAL_CASE_TAG_RE = re.compile(r"^[A-ZÀ-ÖØ-Þ][A-Za-z0-9À-ÖØ-öø-ÿ]*$")
URL_RE = re.compile(r"https?://[^\s)\]>]+", re.IGNORECASE)
HASHTAG_RE = re.compile(r"(?<![\w/#&])#([A-Za-zÀ-ÖØ-öø-ÿ0-9_-]+)")
MARKDOWN_HEADING_RE = re.compile(r"^\s{0,3}(#{1,6})\s+(.*)$")
FENCED_CODE_RE = re.compile(r"```([\w-]*)\r?\n(.*?)```", re.DOTALL)
FRONTMATTER_RE = re.compile(r"^---\r?\n(.*?)\r?\n---(?:\r?\n|$)", re.DOTALL)
MECHANICAL_BULLET_RE = re.compile(r"^\s*[-*+]\s+\*\*[^*]+\*\*\s*:")
YAML_META_KEYS_RE = re.compile(
    r"^\s*(?:slug|meta_description|tags)\s*:", re.MULTILINE
)


@dataclass(frozen=True)
class Finding:
    """Representa um achado individual de validacao editorial.

    Attributes:
        rule_id: Identificador canonico da regra (``ECO-001`` a ``ECO-014``).
        severity: Nivel de severidade (``error`` ou ``warning``).
        message: Descricao objetiva do problema encontrado.
        line: Numero da linha (base 1) quando aplicavel.
    """

    rule_id: str
    severity: str
    message: str
    line: int | None = None


@dataclass(frozen=True)
class ChannelLintReport:
    """Relatorio consolidado da verificacao de um texto para um canal.

    Attributes:
        channel: Canal avaliado (``blog``, ``linkedin``, ``comentario`` ou ``email``).
        word_count: Total de palavras de prosa consideradas na faixa do canal.
        approved: Indica ausencia de violacoes bloqueantes (``error_count == 0``).
        error_count: Quantidade de achados com severidade ``error``.
        warning_count: Quantidade de achados com severidade ``warning``.
        findings: Lista ordenada de achados encontrados.
    """

    channel: str
    word_count: int
    approved: bool
    error_count: int
    warning_count: int
    findings: list[Finding]

    def to_dict(self) -> dict[str, Any]:
        """Converte o relatorio para dicionario serializavel em JSON.

        Returns:
            Representacao em dicionario contendo todos os campos do relatorio.
        """
        return {
            "channel": self.channel,
            "word_count": self.word_count,
            "approved": self.approved,
            "error_count": self.error_count,
            "warning_count": self.warning_count,
            "findings": [asdict(item) for item in self.findings],
        }


def _normalize_text(text: str) -> str:
    """Remove acentos e converte o texto para minusculas.

    Args:
        text: Cadeia de entrada para normalizacao.

    Returns:
        Texto em minusculas sem marcas diacriticas.
    """
    decomposed = unicodedata.normalize("NFKD", text)
    stripped = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return stripped.lower().strip()


def _extract_yaml_metadata_block(text: str) -> tuple[str | None, int | None]:
    """Extrai frontmatter YAML inicial ou bloco cercado ```yaml``` com metadados.

    Args:
        text: Conteudo integral do arquivo avaliado.

    Returns:
        Tupla ``(conteudo_yaml, linha_inicial)`` ou ``(None, None)`` se ausente.
    """
    fm_match = FRONTMATTER_RE.match(text)
    if fm_match and YAML_META_KEYS_RE.search(fm_match.group(1)):
        return fm_match.group(1), 1

    for match in FENCED_CODE_RE.finditer(text):
        lang = match.group(1).strip().lower()
        body = match.group(2)
        if lang in ("yaml", "yml") and YAML_META_KEYS_RE.search(body):
            line_no = text.count("\n", 0, match.start()) + 1
            return body, line_no

    return None, None


def _parse_yaml_metadata(yaml_text: str) -> dict[str, Any]:
    """Realiza parse minimalista de ``slug``, ``meta_description`` e ``tags``.

    Args:
        yaml_text: Conteudo interno do bloco YAML de metadados.

    Returns:
        Dicionario com as chaves encontradas no bloco.
    """
    result: dict[str, Any] = {}
    lines = yaml_text.splitlines()
    idx = 0

    while idx < len(lines):
        raw_line = lines[idx]
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#") or ":" not in stripped:
            idx += 1
            continue

        key, value = stripped.split(":", 1)
        key = key.strip()
        value = value.strip()

        if key == "tags":
            if value.startswith("[") and value.endswith("]"):
                inner = value[1:-1].strip()
                items = [
                    item.strip().strip("\"'")
                    for item in inner.split(",")
                    if item.strip()
                ]
                result["tags"] = items
            elif not value:
                tags: list[str] = []
                idx += 1
                while idx < len(lines):
                    next_line = lines[idx].strip()
                    if next_line.startswith("- "):
                        tags.append(next_line[2:].strip().strip("\"'"))
                        idx += 1
                    elif not next_line or next_line.startswith("#"):
                        idx += 1
                    else:
                        break
                result["tags"] = tags
                continue
            else:
                result["tags"] = [value.strip("\"'")]
        elif key in ("slug", "meta_description"):
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
                value = value[1:-1]
            result[key] = value

        idx += 1

    return result


def _mask_non_prose_lines(text: str) -> list[tuple[int, str]]:
    """Retorna linhas de prosa com numeros originais, omitindo YAML e codigo.

    Args:
        text: Conteudo integral de entrada.

    Returns:
        Lista de tuplas ``(numero_linha, texto_linha)`` apenas fora de codigo e YAML.
    """
    masked = text
    fm_match = FRONTMATTER_RE.match(masked)
    if fm_match:
        blank_lines = "\n" * fm_match.group(0).count("\n")
        masked = blank_lines + masked[fm_match.end() :]

    result: list[tuple[int, str]] = []
    in_fence = False
    for line_no, line in enumerate(masked.splitlines(), start=1):
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        result.append((line_no, line))
    return result


def _find_hashtags(prose_lines: list[tuple[int, str]]) -> list[tuple[int, str]]:
    """Detecta hashtags reais ignorando cabecalhos Markdown e fragmentos de URL.

    Args:
        prose_lines: Linhas ja filtradas sem blocos de codigo nem frontmatter.

    Returns:
        Lista de tuplas ``(numero_linha, tag_sem_cerquilha)``.
    """
    found: list[tuple[int, str]] = []
    for line_no, line in prose_lines:
        if MARKDOWN_HEADING_RE.match(line):
            continue
        line_without_urls = URL_RE.sub("", line)
        for match in HASHTAG_RE.finditer(line_without_urls):
            found.append((line_no, match.group(1)))
    return found


def _count_prose_words(prose_lines: list[tuple[int, str]], channel: str) -> int:
    """Conta palavras de prosa excluindo linha final apenas de hashtags no LinkedIn.

    Args:
        prose_lines: Linhas de prosa sem YAML nem blocos cercados de codigo.
        channel: Canal alvo da avaliacao.

    Returns:
        Total de palavras de prosa.
    """
    lines_to_count: list[str] = []
    for _, line in prose_lines:
        if channel == "linkedin":
            tokens = line.split()
            if tokens and all(tok.startswith("#") for tok in tokens):
                continue
        lines_to_count.append(line)
    text_body = "\n".join(lines_to_count)
    return len(re.findall(r"[A-Za-zÀ-ÖØ-öø-ÿ0-9]+", text_body))


def _check_ai_cliches(
    prose_lines: list[tuple[int, str]], findings: list[Finding]
) -> None:
    """Verifica presenca de cliches de IA e residuos de RLHF (ECO-013).

    Args:
        prose_lines: Linhas de prosa ja filtradas.
        findings: Lista acumulada de achados.
    """
    for line_no, line in prose_lines:
        for label, pattern in AI_CLICHE_PATTERNS:
            if pattern.search(line):
                findings.append(
                    Finding(
                        rule_id="ECO-013",
                        severity="error",
                        message=(
                            f"Cliche de IA ou residuo de RLHF detectado: '{label}'."
                        ),
                        line=line_no,
                    )
                )


def _check_blog(
    text: str,
    prose_lines: list[tuple[int, str]],
    hashtags: list[tuple[int, str]],
    findings: list[Finding],
) -> None:
    """Aplica regras especificas do modulo Artigo/Blog (ECO-002, 004, 005, 006).

    Args:
        text: Conteudo completo do arquivo.
        prose_lines: Linhas de prosa fora de YAML e blocos de codigo.
        hashtags: Hashtags detectadas no corpo.
        findings: Lista acumulada de achados.
    """
    if hashtags:
        first_line, first_tag = hashtags[0]
        findings.append(
            Finding(
                rule_id="ECO-002",
                severity="error",
                message=(
                    f"Hashtags nao sao permitidas em blog (encontrada '#{first_tag}')."
                ),
                line=first_line,
            )
        )

    yaml_raw, yaml_line = _extract_yaml_metadata_block(text)
    if yaml_raw is None:
        findings.append(
            Finding(
                rule_id="ECO-004",
                severity="error",
                message=(
                    "Bloco YAML de metadados ausente no blog "
                    "(exige slug, meta_description e tags)."
                ),
            )
        )
    else:
        meta = _parse_yaml_metadata(yaml_raw)
        slug = meta.get("slug")
        if not isinstance(slug, str) or not KEBAB_CASE_RE.match(slug):
            findings.append(
                Finding(
                    rule_id="ECO-004",
                    severity="error",
                    message=(
                        "Campo 'slug' ausente ou fora de kebab-case no YAML do blog."
                    ),
                    line=yaml_line,
                )
            )

        desc = meta.get("meta_description")
        if not isinstance(desc, str) or not (140 <= len(desc) <= 160):
            desc_len = len(desc) if isinstance(desc, str) else 0
            findings.append(
                Finding(
                    rule_id="ECO-004",
                    severity="error",
                    message=(
                        "Campo 'meta_description' deve ter entre 140 e 160 "
                        f"caracteres (encontrado: {desc_len})."
                    ),
                    line=yaml_line,
                )
            )

        tags = meta.get("tags")
        if not isinstance(tags, list) or not (3 <= len(tags) <= 5):
            count = len(tags) if isinstance(tags, list) else 0
            findings.append(
                Finding(
                    rule_id="ECO-004",
                    severity="error",
                    message=(
                        "Campo 'tags' no YAML do blog deve conter de 3 a 5 "
                        f"itens em kebab-case (encontrado: {count})."
                    ),
                    line=yaml_line,
                )
            )
        else:
            invalid_tags = [
                tag for tag in tags if not KEBAB_CASE_RE.match(str(tag))
            ]
            if invalid_tags:
                findings.append(
                    Finding(
                        rule_id="ECO-004",
                        severity="error",
                        message=(
                            "Tags fora de kebab-case no YAML do blog: "
                            f"{', '.join(invalid_tags)}."
                        ),
                        line=yaml_line,
                    )
                )

    has_para_aprofundar = False
    section_headings_count = 0
    for line_no, line in prose_lines:
        heading_match = MARKDOWN_HEADING_RE.match(line)
        if not heading_match:
            continue
        hashes, title = heading_match.groups()
        if len(hashes) not in (2, 3):
            continue
        normalized_title = _normalize_text(title)
        if normalized_title == "para aprofundar":
            has_para_aprofundar = True
            continue
        section_headings_count += 1
        if normalized_title in GENERIC_BLOG_HEADINGS:
            findings.append(
                Finding(
                    rule_id="ECO-006",
                    severity="warning",
                    message=(
                        f"Subtitulo generico no blog: '{title.strip()}'. "
                        "Use frases afirmativas ou de tensao."
                    ),
                    line=line_no,
                )
            )

    if not has_para_aprofundar:
        findings.append(
            Finding(
                rule_id="ECO-005",
                severity="error",
                message="Secao obrigatoria 'Para Aprofundar' ausente no blog.",
            )
        )

    if not (2 <= section_headings_count <= 4):
        findings.append(
            Finding(
                rule_id="ECO-006",
                severity="warning",
                message=(
                    "Quantidade de subtitulos H2/H3 (excluindo 'Para Aprofundar') "
                    f"fora da faixa 2-4 (encontrado: {section_headings_count})."
                ),
            )
        )


def _check_linkedin(
    text: str,
    prose_lines: list[tuple[int, str]],
    hashtags: list[tuple[int, str]],
    findings: list[Finding],
) -> None:
    """Aplica regras especificas do modulo Post para LinkedIn.

    Args:
        text: Conteudo completo do arquivo.
        prose_lines: Linhas de prosa fora de YAML e blocos de codigo.
        hashtags: Hashtags detectadas no post.
        findings: Lista acumulada de achados.
    """
    yaml_raw, yaml_line = _extract_yaml_metadata_block(text)
    if yaml_raw is not None:
        findings.append(
            Finding(
                rule_id="ECO-003",
                severity="error",
                message="Bloco YAML de metadados nao e permitido em post de LinkedIn.",
                line=yaml_line,
            )
        )

    for line_no, line in prose_lines:
        if URL_RE.search(line):
            findings.append(
                Finding(
                    rule_id="ECO-007",
                    severity="error",
                    message=(
                        "Link externo nao e permitido no corpo do post "
                        "de LinkedIn."
                    ),
                    line=line_no,
                )
            )

    if not (3 <= len(hashtags) <= 5):
        findings.append(
            Finding(
                rule_id="ECO-008",
                severity="error",
                message=(
                    "LinkedIn exige entre 3 e 5 hashtags em PascalCase "
                    f"(encontrado: {len(hashtags)})."
                ),
            )
        )

    for line_no, tag in hashtags:
        if not PASCAL_CASE_TAG_RE.match(tag):
            findings.append(
                Finding(
                    rule_id="ECO-008",
                    severity="error",
                    message=f"Hashtag fora do padrao PascalCase: '#{tag}'.",
                    line=line_no,
                )
            )
        if _normalize_text(tag) in BLACKLISTED_LINKEDIN_TAGS:
            findings.append(
                Finding(
                    rule_id="ECO-008",
                    severity="error",
                    message=(
                        f"Hashtag proibida pela lista anti-cringe: '#{tag}'."
                    ),
                    line=line_no,
                )
            )

    paragraphs: list[tuple[int, list[str]]] = []
    current_lines: list[str] = []
    current_start = 1
    for line_no, line in prose_lines:
        stripped = line.strip()
        if not stripped:
            if current_lines:
                paragraphs.append((current_start, current_lines))
                current_lines = []
            continue
        tokens = stripped.split()
        if tokens and all(tok.startswith("#") for tok in tokens):
            if current_lines:
                paragraphs.append((current_start, current_lines))
                current_lines = []
            continue
        if not current_lines:
            current_start = line_no
        current_lines.append(stripped)
    if current_lines:
        paragraphs.append((current_start, current_lines))

    for start_line, p_lines in paragraphs:
        if all(re.match(r"^[-*+]\s+", ln) for ln in p_lines):
            continue
        joined = " ".join(p_lines)
        sentences = [
            seg.strip()
            for seg in re.split(r"(?<=[.!?])\s+", joined)
            if seg.strip()
        ]
        if len(sentences) > 3:
            findings.append(
                Finding(
                    rule_id="ECO-009",
                    severity="warning",
                    message=(
                        f"Paragrafo com {len(sentences)} frases no LinkedIn "
                        "(recomendado: 1 a 3 frases para leitura mobile)."
                    ),
                    line=start_line,
                )
            )

    consecutive_bold = 0
    streak_start: int | None = None
    for line_no, line in prose_lines:
        if MECHANICAL_BULLET_RE.match(line):
            if consecutive_bold == 0:
                streak_start = line_no
            consecutive_bold += 1
        elif line.strip():
            if consecutive_bold >= 3:
                findings.append(
                    Finding(
                        rule_id="ECO-014",
                        severity="warning",
                        message=(
                            "Lista consecutiva de 3 ou mais bullets usando "
                            "'**Rotulo**:' mecanico no LinkedIn."
                        ),
                        line=streak_start,
                    )
                )
            consecutive_bold = 0
            streak_start = None
    if consecutive_bold >= 3:
        findings.append(
            Finding(
                rule_id="ECO-014",
                severity="warning",
                message=(
                    "Lista consecutiva de 3 ou mais bullets usando "
                    "'**Rotulo**:' mecanico no LinkedIn."
                ),
                line=streak_start,
            )
        )


def _check_comment(
    text: str,
    prose_lines: list[tuple[int, str]],
    hashtags: list[tuple[int, str]],
    findings: list[Finding],
) -> None:
    """Aplica regras especificas do modulo Comentario Estrategico.

    Args:
        text: Conteudo completo do arquivo.
        prose_lines: Linhas de prosa fora de YAML e blocos de codigo.
        hashtags: Hashtags detectadas.
        findings: Lista acumulada de achados.
    """
    yaml_raw, yaml_line = _extract_yaml_metadata_block(text)
    if yaml_raw is not None:
        findings.append(
            Finding(
                rule_id="ECO-003",
                severity="error",
                message="Bloco YAML nao e permitido em comentario estrategico.",
                line=yaml_line,
            )
        )

    if hashtags:
        first_line, first_tag = hashtags[0]
        findings.append(
            Finding(
                rule_id="ECO-002",
                severity="error",
                message=(
                    "Hashtags nao sao permitidas em comentario estrategico "
                    f"(encontrada '#{first_tag}')."
                ),
                line=first_line,
            )
        )

    first_nonempty: tuple[int, str] | None = next(
        ((ln, content) for ln, content in prose_lines if content.strip()),
        None,
    )
    if first_nonempty is not None:
        first_line_no, first_text = first_nonempty
        normalized_start = _normalize_text(first_text[:120])
        for opener in SYCOPHANTIC_OPENERS:
            if normalized_start.startswith(opener):
                findings.append(
                    Finding(
                        rule_id="ECO-010",
                        severity="error",
                        message=(
                            "Abertura bajuladora ou robotica em comentario: "
                            f"'{opener}'."
                        ),
                        line=first_line_no,
                    )
                )
                break


def _check_email(
    text: str,
    prose_lines: list[tuple[int, str]],
    hashtags: list[tuple[int, str]],
    findings: list[Finding],
) -> None:
    """Aplica regras especificas do modulo E-mail Executivo.

    Args:
        text: Conteudo completo do arquivo.
        prose_lines: Linhas de prosa fora de YAML e blocos de codigo.
        hashtags: Hashtags detectadas.
        findings: Lista acumulada de achados.
    """
    yaml_raw, yaml_line = _extract_yaml_metadata_block(text)
    if yaml_raw is not None:
        findings.append(
            Finding(
                rule_id="ECO-003",
                severity="error",
                message="Bloco YAML nao e permitido em e-mail executivo.",
                line=yaml_line,
            )
        )

    if hashtags:
        first_line, first_tag = hashtags[0]
        findings.append(
            Finding(
                rule_id="ECO-002",
                severity="error",
                message=(
                    "Hashtags nao sao permitidas em e-mail executivo "
                    f"(encontrada '#{first_tag}')."
                ),
                line=first_line,
            )
        )

    first_nonempty = next(
        (content.strip() for _, content in prose_lines if content.strip()),
        "",
    )
    if not re.match(r"^Assunto\s*:\s*\S+", first_nonempty, re.IGNORECASE):
        findings.append(
            Finding(
                rule_id="ECO-011",
                severity="error",
                message=(
                    "Linha inicial 'Assunto:' ausente ou vazia no e-mail executivo."
                ),
                line=1,
            )
        )

    for line_no, line in prose_lines:
        match = ORAL_CONTRACTIONS_RE.search(line)
        if match:
            findings.append(
                Finding(
                    rule_id="ECO-012",
                    severity="error",
                    message=(
                        "Marca de oralidade proibida no e-mail executivo: "
                        f"'{match.group(0)}'."
                    ),
                    line=line_no,
                )
            )


def lint_content(text: str, channel: str) -> ChannelLintReport:
    """Executa todas as verificacoes aplicaveis ao texto e canal informados.

    Args:
        text: Conteudo textual ou Markdown da peca editorial.
        channel: Canal alvo (``blog``, ``linkedin``, ``comentario`` ou ``email``).

    Returns:
        Instancia consolidada de ``ChannelLintReport``.

    Raises:
        ValueError: Se o canal informado nao estiver entre os suportados.
    """
    normalized_channel = channel.strip().lower()
    if normalized_channel not in CHANNEL_WORD_BANDS:
        allowed = ", ".join(SUPPORTED_CHANNELS)
        raise ValueError(
            f"Canal invalido '{channel}'. Opcoes suportadas: {allowed}."
        )

    findings: list[Finding] = []
    prose_lines = _mask_non_prose_lines(text)
    hashtags = _find_hashtags(prose_lines)
    word_count = _count_prose_words(prose_lines, normalized_channel)

    min_words, max_words = CHANNEL_WORD_BANDS[normalized_channel]
    if not (min_words <= word_count <= max_words):
        findings.append(
            Finding(
                rule_id="ECO-001",
                severity="warning",
                message=(
                    f"Contagem de palavras ({word_count}) fora da faixa "
                    f"recomendada para '{normalized_channel}' "
                    f"({min_words}-{max_words})."
                ),
            )
        )

    if normalized_channel == "blog":
        _check_blog(text, prose_lines, hashtags, findings)
    elif normalized_channel == "linkedin":
        _check_linkedin(text, prose_lines, hashtags, findings)
    elif normalized_channel == "comentario":
        _check_comment(text, prose_lines, hashtags, findings)
    elif normalized_channel == "email":
        _check_email(text, prose_lines, hashtags, findings)

    _check_ai_cliches(prose_lines, findings)

    error_count = sum(1 for item in findings if item.severity == "error")
    warning_count = sum(1 for item in findings if item.severity == "warning")
    return ChannelLintReport(
        channel=normalized_channel,
        word_count=word_count,
        approved=error_count == 0,
        error_count=error_count,
        warning_count=warning_count,
        findings=findings,
    )


def _format_text_report(report: ChannelLintReport) -> str:
    """Formata o relatorio de validacao para leitura humana no terminal.

    Args:
        report: Relatorio consolidado produzido por ``lint_content``.

    Returns:
        Texto estruturado com status, contagem e lista de achados.
    """
    status = "APROVADO" if report.approved else "REPROVADO"
    lines = [
        (
            f"Canal: {report.channel} | Palavras: {report.word_count} | "
            f"Status: {status} | Erros: {report.error_count} | "
            f"Alertas: {report.warning_count}"
        )
    ]
    for finding in report.findings:
        loc = f"L{finding.line}" if finding.line is not None else "geral"
        lines.append(
            f"- [{finding.severity.upper()}] {finding.rule_id} ({loc}): "
            f"{finding.message}"
        )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    """Constroi o parser de argumentos da CLI ``channel_lint.py``.

    Returns:
        Instancia configurada de ``argparse.ArgumentParser``.
    """
    parser = argparse.ArgumentParser(
        prog="channel_lint.py",
        description=(
            "Valida conformidade estrutural e de canal para Blog, LinkedIn, "
            "Comentario Estrategico e E-mail Executivo."
        ),
    )
    parser.add_argument(
        "--channel",
        required=True,
        choices=SUPPORTED_CHANNELS,
        help="Canal editorial alvo.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Emite o relatorio em formato JSON estruturado.",
    )
    parser.add_argument(
        "input_path",
        help="Caminho do arquivo Markdown/texto ou '-' para ler de stdin.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Ponto de entrada da CLI de validacao editorial.

    Args:
        argv: Lista opcional de argumentos de linha de comando.

    Returns:
        Codigo de saida: 0 aprovado, 1 reprovado, 2 erro de entrada/uso.
    """
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as err:
        code = err.code
        return int(code) if isinstance(code, int) else 2

    if args.input_path == "-":
        raw_text = sys.stdin.read()
    else:
        target = Path(args.input_path)
        if not target.is_file():
            sys.stderr.write(f"Erro: arquivo nao encontrado: {target}\n")
            return 2
        try:
            raw_text = target.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as err:
            sys.stderr.write(f"Erro ao ler arquivo '{target}': {err}\n")
            return 2

    try:
        report = lint_content(raw_text, args.channel)
    except ValueError as err:
        sys.stderr.write(f"Erro: {err}\n")
        return 2

    if args.as_json:
        sys.stdout.write(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))
        sys.stdout.write("\n")
    else:
        sys.stdout.write(_format_text_report(report))
        sys.stdout.write("\n")

    return 0 if report.approved else 1


if __name__ == "__main__":
    raise SystemExit(main())
