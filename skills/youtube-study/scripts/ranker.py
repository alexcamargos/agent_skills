"""Parser de metadados yt-dlp, transcricoes VTT/SRT e motor de ranking."""

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

try:
    from .models import (
        DEFAULT_MAX_RANKED,
        MIN_QUALIFYING_DEPTH,
        MIN_QUALIFYING_SCORE,
        RejectedCandidate,
        StudyVideoCandidate,
        SubtitleTrackInfo,
        TimestampHighlight,
        normalize_text,
        parse_timestamp_to_seconds,
    )
except ImportError:
    from models import (  # type: ignore[no-redef]
        DEFAULT_MAX_RANKED,
        MIN_QUALIFYING_DEPTH,
        MIN_QUALIFYING_SCORE,
        RejectedCandidate,
        StudyVideoCandidate,
        SubtitleTrackInfo,
        TimestampHighlight,
        normalize_text,
        parse_timestamp_to_seconds,
    )

_TIMECODE_LINE_RE = re.compile(
    r"^(?P<start>\d{1,2}:\d{2}(?::\d{2})?(?:[.,]\d{1,3})?)\s*-->\s*"
    r"(?P<end>\d{1,2}:\d{2}(?::\d{2})?(?:[.,]\d{1,3})?)"
)
_TAG_RE = re.compile(r"<[^>]+>")


@dataclass(frozen=True)
class TranscriptCue:
    """Unidade individual de legenda com inicio, fim e texto limpo.

    Attributes:
        start_seconds: Segundo inicial da legenda.
        end_seconds: Segundo final da legenda.
        text: Texto limpo sem marcacoes de formato VTT/SRT.
    """

    start_seconds: int
    end_seconds: int
    text: str


def _format_upload_date(raw_date: Any) -> str | None:
    """Normaliza a data AAAAMMDD retornada pelo yt-dlp para AAAA-MM-DD.

    Args:
        raw_date: Valor bruto do campo `upload_date`.

    Returns:
        Data em formato ISO AAAA-MM-DD ou None quando ausente.
    """
    if not isinstance(raw_date, str):
        return None
    digits = raw_date.strip()
    if len(digits) == 8 and digits.isdigit():
        return f"{digits[:4]}-{digits[4:6]}-{digits[6:8]}"
    return digits or None


def parse_ytdlp_metadata(payload: dict[str, Any]) -> dict[str, Any]:
    """Extrai metadados estaveis do JSON de `yt-dlp --dump-single-json`.

    Descarta URLs temporarias de stream e dados volateis para armazenamento
    seguro no manifesto.

    Args:
        payload: Dicionario carregado a partir do JSON do yt-dlp.

    Returns:
        Dicionario limpo com campos de identificacao, capitulos, legendas e licenca.

    Raises:
        ValueError: Se o payload nao contiver um identificador de video (`id`).
    """
    video_id = payload.get("id")
    if not isinstance(video_id, str) or not video_id.strip():
        raise ValueError("Payload do yt-dlp nao contem campo obrigatorio 'id'.")

    raw_chapters = payload.get("chapters") or []
    chapters: list[dict[str, Any]] = []
    for chap in raw_chapters:
        if not isinstance(chap, dict):
            continue
        start = chap.get("start_time")
        end = chap.get("end_time")
        title = str(chap.get("title") or "").strip()
        if start is None or not title:
            continue
        chapters.append(
            {
                "start_seconds": max(0, int(start)),
                "end_seconds": max(0, int(end)) if end is not None else None,
                "title": title,
            }
        )

    raw_subs = payload.get("subtitles")
    manual_langs = sorted(raw_subs.keys()) if isinstance(raw_subs, dict) else []
    raw_auto = payload.get("automatic_captions")
    auto_langs = sorted(raw_auto.keys()) if isinstance(raw_auto, dict) else []

    duration_raw = payload.get("duration")
    duration_seconds = (
        max(0, int(duration_raw)) if isinstance(duration_raw, (int, float)) else 0
    )

    webpage_url = payload.get("webpage_url")
    url = (
        str(webpage_url)
        if isinstance(webpage_url, str) and webpage_url.strip()
        else f"https://www.youtube.com/watch?v={video_id}"
    )

    return {
        "video_id": video_id,
        "title": str(payload.get("title") or "").strip(),
        "url": url,
        "channel_name": str(
            payload.get("channel") or payload.get("uploader") or ""
        ).strip(),
        "channel_id": payload.get("channel_id"),
        "channel_url": payload.get("channel_url") or payload.get("uploader_url"),
        "duration_seconds": duration_seconds,
        "upload_date": _format_upload_date(payload.get("upload_date")),
        "language": payload.get("language"),
        "license": payload.get("license"),
        "playlist_id": payload.get("playlist_id"),
        "playlist_title": payload.get("playlist_title"),
        "chapters": chapters,
        "subtitles": SubtitleTrackInfo(
            manual_langs=manual_langs,
            auto_langs=auto_langs,
        ),
        "description": str(payload.get("description") or "").strip(),
    }


def _clean_cue_text(lines: list[str]) -> str:
    """Remove marcacoes HTML/VTT e compacta espacos de um bloco de legenda.

    Args:
        lines: Linhas brutas pertencentes a uma unica cue.

    Returns:
        Texto limpo em linha unica.
    """
    joined = " ".join(line.strip() for line in lines if line.strip())
    without_tags = _TAG_RE.sub("", joined)
    without_entities = (
        without_tags.replace("&nbsp;", " ")
        .replace("&amp;", "&")
        .replace("&lt;", "<")
        .replace("&gt;", ">")
    )
    return re.sub(r"\s+", " ", without_entities).strip()


def parse_subtitle_content(content: str) -> list[TranscriptCue]:
    """Faz o parse de texto WebVTT (`.vtt`) ou SubRip (`.srt`) em cues limpas.

    Elimina cabecalhos VTT, tags inline de timing e duplicacoes consecutivas
    comuns em legendas automaticas rolantes do YouTube.

    Args:
        content: Conteudo textual completo do arquivo de legenda.

    Returns:
        Lista ordenada de TranscriptCue nao vazias.
    """
    cues: list[TranscriptCue] = []
    lines = content.splitlines()
    idx = 0
    total_lines = len(lines)

    while idx < total_lines:
        line = lines[idx].strip()
        match = _TIMECODE_LINE_RE.match(line)
        if not match:
            idx += 1
            continue

        start_s = parse_timestamp_to_seconds(match.group("start"))
        end_s = max(start_s, parse_timestamp_to_seconds(match.group("end")))
        idx += 1

        text_lines: list[str] = []
        while idx < total_lines and lines[idx].strip() != "":
            candidate_line = lines[idx].strip()
            if _TIMECODE_LINE_RE.match(candidate_line):
                break
            text_lines.append(candidate_line)
            idx += 1

        cleaned = _clean_cue_text(text_lines)
        if not cleaned:
            continue

        if cues:
            prev = cues[-1]
            if cleaned == prev.text:
                continue
            if cleaned.startswith(prev.text) and len(cleaned) > len(prev.text):
                delta = cleaned[len(prev.text) :].strip()
                if not delta:
                    continue
                cleaned = delta

        cues.append(
            TranscriptCue(start_seconds=start_s, end_seconds=end_s, text=cleaned)
        )

    return cues


def parse_subtitle_file(file_path: Path) -> list[TranscriptCue]:
    """Le um arquivo `.vtt` ou `.srt` em disco e retorna suas cues limpas.

    Args:
        file_path: Caminho do arquivo de legenda baixado pelo yt-dlp.

    Returns:
        Lista de TranscriptCue extraidas do arquivo.

    Raises:
        FileNotFoundError: Se o arquivo informado nao existir.
    """
    if not file_path.is_file():
        raise FileNotFoundError(f"Arquivo de legenda nao encontrado: {file_path}")
    content = file_path.read_text(encoding="utf-8", errors="replace")
    return parse_subtitle_content(content)


def find_important_segments(
    cues: list[TranscriptCue],
    keywords: list[str],
    window_seconds: int = 120,
    max_segments: int = 3,
) -> list[TimestampHighlight]:
    """Localiza as janelas de tempo onde o tema aparece com maior densidade na legenda.

    Agrupa cues em blocos temporais, pontua cada bloco por frequencia e
    diversidade de palavras-chave normalizadas (sem acento) e seleciona os
    trechos mais relevantes sem sobreposicao.

    Args:
        cues: Lista de cues de `parse_subtitle_content` ou `parse_subtitle_file`.
        keywords: Termos centrais e subtopicos do tema de estudo.
        window_seconds: Duracao alvo de cada janela de agrupamento em segundos.
        max_segments: Quantidade maxima de trechos destacados a retornar.

    Returns:
        Lista de TimestampHighlight ordenada por relevancia decrescente.

    Raises:
        ValueError: Se window_seconds ou max_segments nao forem positivos.
    """
    if window_seconds <= 0:
        raise ValueError("window_seconds deve ser maior que zero.")
    if max_segments <= 0:
        raise ValueError("max_segments deve ser maior que zero.")

    normalized_keywords = [
        kw for kw in (normalize_text(k) for k in keywords) if len(kw) >= 2
    ]
    if not cues or not normalized_keywords:
        return []

    buckets: dict[int, list[TranscriptCue]] = {}
    for cue in cues:
        bucket_idx = cue.start_seconds // window_seconds
        buckets.setdefault(bucket_idx, []).append(cue)

    scored_windows: list[tuple[float, int, int, list[str], str]] = []
    for bucket_idx in sorted(buckets):
        bucket_cues = buckets[bucket_idx]
        combined_raw = " ".join(c.text for c in bucket_cues)
        combined_norm = normalize_text(combined_raw)

        total_hits = 0
        matched_terms: list[str] = []
        for kw in normalized_keywords:
            count = len(re.findall(rf"\b{re.escape(kw)}\b", combined_norm))
            if count > 0:
                total_hits += count
                matched_terms.append(kw)

        if total_hits == 0:
            continue

        coverage_ratio = len(matched_terms) / len(normalized_keywords)
        density_bonus = min(1.0, total_hits / max(3, len(normalized_keywords) * 2))
        raw_score = round((coverage_ratio * 0.65) + (density_bonus * 0.35), 3)

        start_s = bucket_cues[0].start_seconds
        end_s = max(bucket_cues[-1].end_seconds, start_s + 15)
        snippet = combined_raw[:180].strip()
        if len(combined_raw) > 180:
            snippet = snippet.rstrip(" ,;.") + "..."

        scored_windows.append((raw_score, start_s, end_s, matched_terms, snippet))

    scored_windows.sort(key=lambda item: (-item[0], item[1]))
    top_windows = scored_windows[:max_segments]

    highlights: list[TimestampHighlight] = []
    for score, start_s, end_s, terms, snippet in top_windows:
        terms_label = ", ".join(terms[:4])
        highlights.append(
            TimestampHighlight(
                start_seconds=start_s,
                end_seconds=end_s,
                title=f"Foco em: {terms_label}",
                summary=(
                    f"Trecho com alta concentracao dos termos ({terms_label}): "
                    f'"{snippet}"'
                ),
                source="transcript",
                relevance_score=min(1.0, score),
            )
        )

    return highlights


def rank_candidates(
    candidates: list[StudyVideoCandidate],
    max_results: int = DEFAULT_MAX_RANKED,
    min_score: float = MIN_QUALIFYING_SCORE,
    min_depth: float = MIN_QUALIFYING_DEPTH,
) -> tuple[list[StudyVideoCandidate], list[RejectedCandidate]]:
    """Filtra e ordena candidatos aprovados em ordem deterministica de importancia.

    Nunca preenche a cota maxima com candidatos abaixo do criterio minimo.

    Args:
        candidates: Lista de candidatos avaliados.
        max_results: Numero maximo de videos aprovados no ranking (padrao: 5).
        min_score: Nota composta minima exigida.
        min_depth: Profundidade efetiva minima exigida.

    Returns:
        Tupla `(aprovados_ordenados, descartados)`.

    Raises:
        ValueError: Se max_results nao for positivo.
    """
    if max_results <= 0:
        raise ValueError("max_results deve ser maior que zero.")

    approved: list[StudyVideoCandidate] = []
    rejected: list[RejectedCandidate] = []
    seen_ids: set[str] = set()

    for cand in candidates:
        if cand.video_id in seen_ids:
            continue
        seen_ids.add(cand.video_id)

        reason = cand.disqualification_reason(
            min_score=min_score,
            min_depth=min_depth,
        )
        if reason is not None:
            rejected.append(
                RejectedCandidate(
                    video_id=cand.video_id,
                    title=cand.title,
                    channel_name=cand.channel_name,
                    url=cand.url,
                    reason=reason,
                )
            )
            continue
        approved.append(cand)

    def _sort_key(item: StudyVideoCandidate) -> tuple[float, int, float, float, str]:
        breakdown = item.compute_score()
        return (
            -breakdown.total,
            -item.language.priority_rank,
            -breakdown.authority,
            -breakdown.effective_depth,
            item.video_id,
        )

    approved.sort(key=_sort_key)

    overflow = approved[max_results:]
    for extra in overflow:
        score = extra.compute_score().total
        rejected.append(
            RejectedCandidate(
                video_id=extra.video_id,
                title=extra.title,
                channel_name=extra.channel_name,
                url=extra.url,
                reason=(
                    f"Aprovado com nota {score:.3f}, mas fora do limite "
                    f"dos {max_results} melhores."
                ),
            )
        )

    return approved[:max_results], rejected
