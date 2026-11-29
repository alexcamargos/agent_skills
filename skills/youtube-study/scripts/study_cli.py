# /// script
# requires-python = ">=3.10"
# dependencies = ["pydantic>=2.6.0"]
# ///
"""Interface CLI unificada para curadoria, ranking e geracao de guias YouTube."""

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from pydantic import ValidationError

try:
    from .models import (
        DEFAULT_MAX_RANKED,
        MIN_QUALIFYING_DEPTH,
        MIN_QUALIFYING_SCORE,
        StudySessionReport,
        StudyVideoCandidate,
        SubtitleTrackInfo,
    )
    from .ranker import (
        find_important_segments,
        parse_subtitle_file,
        parse_ytdlp_metadata,
        rank_candidates,
    )
    from .report_generator import write_study_artifacts
except ImportError:
    from models import (  # type: ignore[no-redef]
        DEFAULT_MAX_RANKED,
        MIN_QUALIFYING_DEPTH,
        MIN_QUALIFYING_SCORE,
        StudySessionReport,
        StudyVideoCandidate,
        SubtitleTrackInfo,
    )
    from ranker import (  # type: ignore[no-redef]
        find_important_segments,
        parse_subtitle_file,
        parse_ytdlp_metadata,
        rank_candidates,
    )
    from report_generator import write_study_artifacts  # type: ignore[no-redef]


def _load_json_input(source: str) -> Any:
    """Carrega um payload JSON de arquivo em disco ou da entrada padrao.

    Args:
        source: Caminho do arquivo JSON ou '-' para stdin.

    Returns:
        Objeto Python desserializado do JSON.

    Raises:
        OSError: Se nao for possivel ler o arquivo informado.
        json.JSONDecodeError: Se o conteudo nao for JSON valido.
    """
    raw_text = (
        sys.stdin.read()
        if source == "-"
        else Path(source).read_text(encoding="utf-8")
    )
    return json.loads(raw_text)


def _format_validation_error(err: ValidationError) -> str:
    """Resume erros do Pydantic com caminho exato de cada campo invalido.

    Args:
        err: Excecao ValidationError lancada pelo Pydantic.

    Returns:
        Mensagem legivel listando campos e motivos da falha.
    """
    details = []
    for item in err.errors():
        loc = ".".join(str(part) for part in item.get("loc", ())) or "raiz"
        details.append(f"- Campo '{loc}': {item.get('msg', 'valor invalido')}")
    return "Erro de validacao de contrato:\n" + "\n".join(details)


def _cmd_parse_meta(args: argparse.Namespace) -> int:
    """Executa o subcomando `parse-meta` sobre JSON do yt-dlp.

    Args:
        args: Argumentos parseados da CLI.

    Returns:
        Codigo de saida (0 sucesso, 2 erro de entrada).
    """
    payload = _load_json_input(args.input_file)
    if not isinstance(payload, dict):
        raise ValueError("O JSON de metadados do yt-dlp deve ser um objeto.")

    parsed = parse_ytdlp_metadata(payload)
    subtitles = parsed.get("subtitles")
    if isinstance(subtitles, SubtitleTrackInfo):
        parsed["subtitles"] = subtitles.model_dump()

    print(json.dumps(parsed, indent=2, ensure_ascii=False))
    return 0


def _cmd_segments(args: argparse.Namespace) -> int:
    """Executa o subcomando `segments` sobre um arquivo de legenda `.vtt`/`.srt`.

    Args:
        args: Argumentos parseados da CLI.

    Returns:
        Codigo de saida (0 sucesso, 2 erro de entrada).
    """
    keywords = [term.strip() for term in args.topics.split(",") if term.strip()]
    if not keywords:
        raise ValueError("Informe ao menos um termo em --topics separado por virgula.")

    cues = parse_subtitle_file(Path(args.subtitle_file))
    highlights = find_important_segments(
        cues=cues,
        keywords=keywords,
        window_seconds=args.window_seconds,
        max_segments=args.max_segments,
    )
    payload = [hl.model_dump() for hl in highlights]
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0


def _cmd_rank(args: argparse.Namespace) -> int:
    """Executa o subcomando `rank` validando e ordenando candidatos.

    Args:
        args: Argumentos parseados da CLI.

    Returns:
        Codigo de saida (0 sucesso, 2 erro de validacao ou entrada).
    """
    raw_data = _load_json_input(args.candidates_file)
    items = raw_data.get("candidates") if isinstance(raw_data, dict) else raw_data
    if not isinstance(items, list):
        raise ValueError(
            "O arquivo de candidatos deve ser uma lista JSON ou um objeto "
            "contendo a chave 'candidates'."
        )

    candidates = [StudyVideoCandidate.model_validate(item) for item in items]
    approved, rejected = rank_candidates(
        candidates=candidates,
        max_results=args.max_results,
        min_score=args.min_score,
        min_depth=args.min_depth,
    )
    output = {
        "approved": [
            {
                **cand.model_dump(),
                "score_breakdown": cand.compute_score().model_dump(),
            }
            for cand in approved
        ],
        "rejected": [rej.model_dump() for rej in rejected],
    }
    print(json.dumps(output, indent=2, ensure_ascii=False))
    return 0


def _cmd_render(args: argparse.Namespace) -> int:
    """Executa o subcomando `render` gravando guia Markdown e manifesto JSON.

    Args:
        args: Argumentos parseados da CLI.

    Returns:
        Codigo de saida (0 sucesso, 2 erro de validacao ou escrita).
    """
    raw_data = _load_json_input(args.session_file)
    report = StudySessionReport.model_validate(raw_data)
    base_dir = Path(args.base_dir) if args.base_dir else None
    guide_path, manifest_path = write_study_artifacts(
        report=report,
        base_dir=base_dir,
        include_download_offer=not args.no_download_offer,
    )
    result = {
        "study_guide": guide_path.as_posix(),
        "study_manifest": manifest_path.as_posix(),
        "approved_count": len(report.candidates),
        "rejected_count": len(report.rejected),
    }
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


def _cmd_schema(args: argparse.Namespace) -> int:
    """Imprime o JSON Schema do contrato solicitado sem precisar ler models.py.

    Args:
        args: Argumentos parseados da CLI.

    Returns:
        Codigo de saida 0.
    """
    model_cls = (
        StudyVideoCandidate if args.target == "candidate" else StudySessionReport
    )
    print(json.dumps(model_cls.model_json_schema(), indent=2, ensure_ascii=False))
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Constroi o parser principal com subcomandos da skill youtube-study.

    Returns:
        Instancia configurada de ArgumentParser.
    """
    parser = argparse.ArgumentParser(
        prog="study_cli",
        description=(
            "CLI deterministica da skill youtube-study para filtrar metadados, "
            "extrair trechos de legendas, ranquear aulas e gravar artefatos."
        ),
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    p_meta = subparsers.add_parser(
        "parse-meta",
        help="Filtra campos duraveis do JSON gerado por yt-dlp --dump-single-json.",
    )
    p_meta.add_argument(
        "input_file",
        help="Caminho do JSON bruto do yt-dlp ou '-' para stdin.",
    )
    p_meta.set_defaults(handler=_cmd_parse_meta)

    p_seg = subparsers.add_parser(
        "segments",
        help="Extrai os trechos de maior densidade de uma legenda .vtt/.srt.",
    )
    p_seg.add_argument("subtitle_file", help="Caminho do arquivo .vtt ou .srt.")
    p_seg.add_argument(
        "--topics",
        required=True,
        help="Termos-chave separados por virgula (ex.: 'autovalores,diagonalizacao').",
    )
    p_seg.add_argument(
        "--window-seconds",
        type=int,
        default=120,
        help="Janela de agrupamento em segundos (padrao: 120).",
    )
    p_seg.add_argument(
        "--max-segments",
        type=int,
        default=3,
        help="Maximo de trechos retornados (padrao: 3).",
    )
    p_seg.set_defaults(handler=_cmd_segments)

    p_rank = subparsers.add_parser(
        "rank",
        help="Valida e ranqueia candidatos usando a rubrica deterministica.",
    )
    p_rank.add_argument(
        "candidates_file",
        help="Arquivo JSON com lista de candidatos ou '-' para stdin.",
    )
    p_rank.add_argument(
        "--max-results",
        type=int,
        default=DEFAULT_MAX_RANKED,
        help=f"Maximo de videos aprovados (padrao: {DEFAULT_MAX_RANKED}).",
    )
    p_rank.add_argument(
        "--min-score",
        type=float,
        default=MIN_QUALIFYING_SCORE,
        help=f"Nota composta minima (padrao: {MIN_QUALIFYING_SCORE}).",
    )
    p_rank.add_argument(
        "--min-depth",
        type=float,
        default=MIN_QUALIFYING_DEPTH,
        help=f"Profundidade efetiva minima (padrao: {MIN_QUALIFYING_DEPTH}).",
    )
    p_rank.set_defaults(handler=_cmd_rank)

    p_render = subparsers.add_parser(
        "render",
        help="Valida StudySessionReport e grava study-guide.md e study-manifest.json.",
    )
    p_render.add_argument(
        "session_file",
        help="Arquivo JSON da sessao consolidada ou '-' para stdin.",
    )
    p_render.add_argument(
        "--base-dir",
        default=None,
        help="Diretorio pai onde a subpasta <assunto-slug> sera gravada.",
    )
    p_render.add_argument(
        "--no-download-offer",
        action="store_true",
        help="Omite a secao de oferta de download local no study-guide.md.",
    )
    p_render.set_defaults(handler=_cmd_render)

    p_schema = subparsers.add_parser(
        "schema",
        help="Imprime o JSON Schema de entrada para candidate ou session.",
    )
    p_schema.add_argument(
        "target",
        choices=["candidate", "session"],
        help="Contrato cujo JSON Schema sera impresso.",
    )
    p_schema.set_defaults(handler=_cmd_schema)

    return parser


def main(argv: list[str] | None = None) -> int:
    """Ponto de entrada da CLI `study_cli`.

    Args:
        argv: Lista opcional de argumentos (usa sys.argv[1:] se omitida).

    Returns:
        Codigo de saida: 0 em sucesso, 2 em erro de entrada ou validacao.
    """
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        return int(args.handler(args))
    except ValidationError as err:
        print(_format_validation_error(err), file=sys.stderr)
        return 2
    except (OSError, json.JSONDecodeError, ValueError) as err:
        print(f"Erro ao executar '{args.command}': {err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
