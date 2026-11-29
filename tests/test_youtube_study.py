"""Testes unitarios e de conformidade para a skill youtube-study."""

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

import pytest

from agent_skills.security_auditor import LocalSecurityAuditor, Severity
from agent_skills.validator import validate_skill_directory


def _load_youtube_study_scripts() -> tuple[Any, Any, Any]:
    """Carrega dinamicamente os modulos models, ranker e report_generator da skill.

    Returns:
        Tupla `(models_mod, ranker_mod, report_generator_mod)`.
    """
    skill_scripts_dir = (
        Path(__file__).resolve().parent.parent
        / "skills"
        / "youtube-study"
        / "scripts"
    )
    if str(skill_scripts_dir) not in sys.path:
        sys.path.insert(0, str(skill_scripts_dir))

    loaded: list[Any] = []
    for mod_name, filename in [
        ("youtube_study_models", "models.py"),
        ("youtube_study_ranker", "ranker.py"),
        ("youtube_study_report_generator", "report_generator.py"),
    ]:
        mod_path = skill_scripts_dir / filename
        spec = importlib.util.spec_from_file_location(mod_name, mod_path)
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        if mod_name == "youtube_study_models":
            sys.modules["models"] = mod
        spec.loader.exec_module(mod)
        loaded.append(mod)

    return loaded[0], loaded[1], loaded[2]


def _make_candidate(
    models: Any,
    video_id: str,
    title: str = "Aula Completa de Algebra Linear",
    channel_name: str = "UNIVESP",
    authority_tier: Any = None,
    language: Any = None,
    manual_subs: list[str] | None = None,
    auto_subs: list[str] | None = None,
    validation_method: Any = None,
    depth_score: float = 0.90,
    structure_score: float = 0.88,
    recency_score: float = 0.90,
    duration_seconds: int = 2400,
    is_short: bool = False,
    is_promotional_funnel: bool = False,
    highlights: list[Any] | None = None,
) -> Any:
    """Cria um candidato de teste com defaults coerentes.

    Args:
        models: Modulo `models` carregado da skill.
        video_id: ID sintetico do video.
        title: Titulo da aula.
        channel_name: Nome do canal.
        authority_tier: Tier de autoridade do canal.
        language: Idioma principal do audio.
        manual_subs: Legendas manuais disponiveis.
        auto_subs: Legendas automaticas disponiveis.
        validation_method: Metodo de validacao do conteudo.
        depth_score: Nota bruta de profundidade.
        structure_score: Nota de estrutura didatica.
        recency_score: Nota de atualidade.
        duration_seconds: Duracao em segundos.
        is_short: Marca se o video e Short.
        is_promotional_funnel: Marca se o video e funil promocional.
        highlights: Lista opcional de trechos destacados.

    Returns:
        Instancia validada de `StudyVideoCandidate`.
    """
    return models.StudyVideoCandidate(
        video_id=video_id,
        title=title,
        url=f"https://www.youtube.com/watch?v={video_id}",
        channel_name=channel_name,
        channel_id=f"UC_{video_id}",
        authority_tier=authority_tier or models.AuthorityTier.TIER_1,
        authority_evidence="Canal listado na pagina institucional oficial.",
        language=language or models.ContentLanguage.PT,
        duration_seconds=duration_seconds,
        subtitles=models.SubtitleTrackInfo(
            manual_langs=manual_subs or [],
            auto_langs=auto_subs or [],
        ),
        validation_method=(
            validation_method or models.ValidationMethod.CHAPTERS_AND_TRANSCRIPT
        ),
        depth_score=depth_score,
        structure_score=structure_score,
        recency_score=recency_score,
        is_short=is_short,
        is_promotional_funnel=is_promotional_funnel,
        highlights=highlights or [],
    )


def test_youtube_study_skill_metadata_and_topology() -> None:
    """Valida a topologia canonica e o frontmatter YAML da skill youtube-study."""
    skill_dir = Path(__file__).resolve().parent.parent / "skills" / "youtube-study"
    assert skill_dir.is_dir()
    assert (skill_dir / "SKILL.md").is_file()
    assert (skill_dir / "README.md").is_file()
    assert (skill_dir / "references" / "yt-dlp-study.md").is_file()
    assert (skill_dir / "references" / "authority_and_ranking.md").is_file()
    assert (skill_dir / "references" / "manifest_schema.md").is_file()
    assert (skill_dir / "scripts" / "models.py").is_file()
    assert (skill_dir / "scripts" / "ranker.py").is_file()
    assert (skill_dir / "scripts" / "report_generator.py").is_file()

    metadata = validate_skill_directory(skill_dir)
    assert metadata.name == "youtube-study"
    assert "youtube" in metadata.description.lower()


def test_youtube_study_security_audit_verdict() -> None:
    """Garante veredito SAFE e zero achados na auditoria de seguranca local."""
    skill_dir = Path(__file__).resolve().parent.parent / "skills" / "youtube-study"
    result = LocalSecurityAuditor.audit_skill(skill_dir)

    assert result.is_safe is True
    assert result.severity == Severity.SAFE
    assert len(result.findings) == 0


def test_slugify_and_timestamp_utilities() -> None:
    """Valida geracao de slug de pasta e conversoes de timestamp."""
    models, _, _ = _load_youtube_study_scripts()

    assert (
        models.slugify_topic("Álgebra Linear: Autovalores e Autovetores!")
        == "algebra-linear-autovalores-e-autovetores"
    )
    with pytest.raises(ValueError, match="slug valido"):
        models.slugify_topic("!!!")

    assert models.format_seconds(860) == "14:20"
    assert models.format_seconds(860, always_hours=True) == "00:14:20"
    assert models.format_seconds(3665) == "01:01:05"
    assert models.parse_timestamp_to_seconds("00:14:20,750") == 860
    assert models.parse_timestamp_to_seconds("14:20.100") == 860
    assert models.parse_timestamp_to_seconds("45") == 45

    with pytest.raises(ValueError):
        models.parse_timestamp_to_seconds("invalido")

    hl = models.TimestampHighlight(
        start_seconds=860,
        end_seconds=1725,
        title="Polinomio caracteristico",
        summary="Deducao passo a passo de det(A - lambda I) = 0.",
    )
    assert hl.formatted_range() == "14:20-28:45"
    assert hl.section_spec() == "*00:14:20-00:28:45"
    assert hl.youtube_url("abc12345") == "https://www.youtube.com/watch?v=abc12345&t=860s"


def test_language_preference_and_english_reference_ranking() -> None:
    """Confirma prioridade para PT em empate e espaco para referencia forte em EN."""
    models, ranker, _ = _load_youtube_study_scripts()

    pt_tier1 = _make_candidate(
        models,
        video_id="vid_pt_uni",
        title="Autovalores e Autovetores - USP",
        channel_name="UNIVESP",
        authority_tier=models.AuthorityTier.TIER_1,
        language=models.ContentLanguage.PT,
        manual_subs=["pt-BR"],
        depth_score=0.90,
        structure_score=0.90,
    )
    en_tier1_same = _make_candidate(
        models,
        video_id="vid_en_mit",
        title="Eigenvalues and Eigenvectors - MIT 18.06",
        channel_name="MIT OpenCourseWare",
        authority_tier=models.AuthorityTier.TIER_1,
        language=models.ContentLanguage.EN,
        manual_subs=["en", "pt"],
        depth_score=0.90,
        structure_score=0.90,
    )
    pt_tier3_shallower = _make_candidate(
        models,
        video_id="vid_pt_ind",
        title="Resumo rapido de autovalores",
        channel_name="Educador Independente",
        authority_tier=models.AuthorityTier.TIER_3,
        language=models.ContentLanguage.PT,
        auto_subs=["pt"],
        depth_score=0.68,
        structure_score=0.72,
    )

    ranked, rejected = ranker.rank_candidates(
        [pt_tier3_shallower, en_tier1_same, pt_tier1]
    )
    assert len(rejected) == 0
    assert [c.video_id for c in ranked] == ["vid_pt_uni", "vid_en_mit", "vid_pt_ind"]
    assert pt_tier1.compute_score().total > en_tier1_same.compute_score().total
    en_total = en_tier1_same.compute_score().total
    pt3_total = pt_tier3_shallower.compute_score().total
    assert en_total > pt3_total


def test_validation_depth_cap_and_disqualifications() -> None:
    """Valida teto de profundidade sem transcricao e filtros eliminatorios."""
    models, ranker, _ = _load_youtube_study_scripts()

    unvalidated = _make_candidate(
        models,
        video_id="vid_meta_only",
        validation_method=models.ValidationMethod.METADATA_ONLY,
        depth_score=0.98,
    )
    assert unvalidated.compute_score().effective_depth == 0.55

    short_video = _make_candidate(
        models,
        video_id="vid_short",
        duration_seconds=55,
        is_short=True,
    )
    funnel_video = _make_candidate(
        models,
        video_id="vid_funnel",
        is_promotional_funnel=True,
    )
    unverified_video = _make_candidate(
        models,
        video_id="vid_unverified",
        authority_tier=models.AuthorityTier.DISQUALIFIED,
    )

    ranked, rejected = ranker.rank_candidates(
        [short_video, funnel_video, unverified_video, unvalidated]
    )
    assert [c.video_id for c in ranked] == ["vid_meta_only"]
    assert len(rejected) == 3


def test_rank_candidates_caps_at_five_and_never_pads() -> None:
    """Garante limite maximo de 5 aprovados e nao preenchimento com itens fracos."""
    models, ranker, _ = _load_youtube_study_scripts()

    strong_candidates = [
        _make_candidate(
            models,
            video_id=f"vid_strong_{idx}",
            depth_score=round(0.95 - (idx * 0.03), 2),
        )
        for idx in range(7)
    ]
    ranked, rejected = ranker.rank_candidates(strong_candidates, max_results=5)
    assert len(ranked) == 5
    assert len(rejected) == 2
    assert "fora do limite dos 5 melhores" in rejected[0].reason


def test_parse_ytdlp_metadata_strips_volatile_urls() -> None:
    """Confirma limpeza de campos volateis e extracao de capitulos e legendas."""
    _, ranker, _ = _load_youtube_study_scripts()

    raw_payload = {
        "id": "mit1806_21",
        "title": "21. Eigenvalues and Eigenvectors",
        "webpage_url": "https://www.youtube.com/watch?v=mit1806_21",
        "channel": "MIT OpenCourseWare",
        "channel_id": "UCEBb1b_L6zDS3xTUrIALZOw",
        "channel_url": "https://www.youtube.com/channel/UCEBb1b_L6zDS3xTUrIALZOw",
        "duration": 3085,
        "upload_date": "20080716",
        "language": "en",
        "license": "Creative Commons Attribution license (reuse allowed)",
        "playlist_id": "PLE7DDD91010BC51F8",
        "playlist_title": "MIT 18.06 Linear Algebra, Spring 2005",
        "formats": [{"url": "https://rr1---sn.googlevideo.com/temp-secret-url"}],
        "chapters": [
            {"start_time": 0.0, "end_time": 620.0, "title": "Introducao"},
            {"start_time": 620.0, "end_time": 1800.0, "title": "det(A - lambda I) = 0"},
        ],
        "subtitles": {"en": [{"ext": "vtt"}], "pt": [{"ext": "vtt"}]},
        "automatic_captions": {"pt-BR": [{"ext": "vtt"}]},
        "description": "Aula completa do professor Gilbert Strang.",
    }

    parsed = ranker.parse_ytdlp_metadata(raw_payload)
    assert parsed["video_id"] == "mit1806_21"
    assert parsed["upload_date"] == "2008-07-16"
    assert "formats" not in parsed
    assert len(parsed["chapters"]) == 2
    assert parsed["chapters"][1]["start_seconds"] == 620
    assert parsed["subtitles"].has_pt is True
    assert parsed["subtitles"].has_en is True

    with pytest.raises(ValueError, match="campo obrigatorio 'id'"):
        ranker.parse_ytdlp_metadata({"title": "Sem ID"})


def test_parse_subtitles_and_find_important_segments(tmp_path: Path) -> None:
    """Testa parse de VTT com tags rolantes, SRT e deteccao de trechos densos."""
    _, ranker, _ = _load_youtube_study_scripts()

    vtt_sample = (
        "WEBVTT\n"
        "Kind: captions\n"
        "Language: pt\n\n"
        "00:00:10.000 --> 00:00:25.000\n"
        "Boas vindas a disciplina e avisos da semana.\n\n"
        "00:04:05.000 --> 00:04:20.000\n"
        "<c>Agora vamos definir autovalores</c> <00:04:10.000><c>e autovetores</c>\n\n"
        "00:04:20.000 --> 00:04:40.000\n"
        "Agora vamos definir autovalores e autovetores "
        "usando o polinomio caracteristico\n\n"
        "00:04:45.000 --> 00:05:10.000\n"
        "O polinomio caracteristico de A permite calcular todos os autovalores.\n"
    )
    vtt_file = tmp_path / "aula.pt.vtt"
    vtt_file.write_text(vtt_sample, encoding="utf-8")

    cues = ranker.parse_subtitle_file(vtt_file)
    assert len(cues) == 4
    assert "<c>" not in cues[1].text
    assert cues[2].text == "usando o polinomio caracteristico"

    highlights = ranker.find_important_segments(
        cues=cues,
        keywords=["autovalores", "autovetores", "polinomio caracteristico"],
        window_seconds=120,
        max_segments=2,
    )
    assert len(highlights) == 1
    assert highlights[0].start_seconds == 245
    assert highlights[0].end_seconds == 310
    assert highlights[0].relevance_score > 0.7

    srt_sample = (
        "1\n"
        "00:01:00,000 --> 00:01:15,000\n"
        "Conceito de indice B-Tree no PostgreSQL.\n"
    )
    srt_cues = ranker.parse_subtitle_content(srt_sample)
    assert len(srt_cues) == 1
    assert srt_cues[0].start_seconds == 60


def test_report_generation_and_workspace_artifacts(tmp_path: Path) -> None:
    """Valida geracao do guia Markdown, manifesto JSON e pasta `<assunto-slug>`."""
    models, _, rep_gen = _load_youtube_study_scripts()

    hl = models.TimestampHighlight(
        start_seconds=620,
        end_seconds=1800,
        title="Equacao caracteristica",
        summary="Derivacao e exemplo 2x2 resolvido na lousa.",
        source="chapter",
    )
    cand = _make_candidate(
        models,
        video_id="vid_main_01",
        title="Algebra Linear - Aula 12",
        channel_name="UNIVESP",
        manual_subs=["pt-BR"],
        highlights=[hl],
    )
    cand.playlist_title = "Algebra Linear - UNIVESP"
    cand.license = "Standard YouTube License"
    cand.rationale = "Explica a base geometrica e algebrica de forma completa."

    report = models.StudySessionReport(
        topic="Álgebra Linear: Autovalores",
        analysis_date="2026-11-24",
        is_local_env=True,
        ffmpeg_available=False,
        ffprobe_available=False,
        candidates=[cand],
        rejected=[
            models.RejectedCandidate(
                video_id="vid_cut",
                title="Corte 40s sobre matrizes",
                channel_name="Canal Aleatorio",
                url="https://www.youtube.com/watch?v=vid_cut",
                reason="Video curto/Short sem extensao suficiente.",
            )
        ],
    )

    guide_path, manifest_path = rep_gen.write_study_artifacts(
        report, base_dir=tmp_path
    )
    assert guide_path.parent.name == "algebra-linear-autovalores"
    assert guide_path.is_file()
    assert manifest_path.is_file()

    md_text = guide_path.read_text(encoding="utf-8")
    assert "# Guia de Estudo no YouTube: Álgebra Linear: Autovalores" in md_text
    assert "https://www.youtube.com/watch?v=vid_main_01&t=620s" in md_text
    assert "## Opcao de Download Local" in md_text
    assert "`ffmpeg` nao foi detectado no PATH" in md_text

    manifest_data = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest_data["topic_slug"] == "algebra-linear-autovalores"
    assert len(manifest_data["candidates"]) == 1

    remote_report = report.model_copy(update={"is_local_env": False})
    remote_md = rep_gen.generate_study_guide_markdown(remote_report)
    assert "## Opcao de Download Local" not in remote_md


def test_enum_aliases_and_custom_destination_dir(tmp_path: Path) -> None:
    """Valida aliases de StudyRole/AuthorityTier e destination_dir customizado."""
    models, _, rep_gen = _load_youtube_study_scripts()

    cand = models.StudyVideoCandidate(
        video_id="vid_alias_01",
        title="Sistemas Distribuidos - Aula 1",
        url="https://www.youtube.com/watch?v=vid_alias_01",
        channel_name="MIT PDOS",
        authority_tier="Tier 1 (Institucional e Oficial)",
        authority_evidence="Pagina oficial do curso MIT 6.824.",
        language="en",
        duration_seconds=3600,
        study_role="base_conceitual",
        depth_score=0.95,
        structure_score=0.90,
    )
    assert cand.authority_tier == models.AuthorityTier.TIER_1
    assert cand.study_role == models.StudyRole.BASE_CONCEITUAL

    cand_short = models.StudyVideoCandidate(
        video_id="vid_alias_02",
        title="Consenso Raft na pratica",
        url="https://www.youtube.com/watch?v=vid_alias_02",
        channel_name="Prof. Sistemas",
        authority_tier="Tier 2",
        authority_evidence="Curriculo Lattes verificado.",
        language="pt",
        duration_seconds=1800,
        study_role="aplicacao_pratica",
        depth_score=0.85,
        structure_score=0.85,
    )
    assert cand_short.authority_tier == models.AuthorityTier.TIER_2
    assert cand_short.study_role == models.StudyRole.APLICACAO_PRATICA

    report = models.StudySessionReport(
        topic="Bancos de Dados Distribuidos",
        analysis_date="2026-11-29",
        destination_dir="./bd-distribuidos",
        candidates=[cand],
    )
    guide_path, manifest_path = rep_gen.write_study_artifacts(
        report, base_dir=tmp_path
    )
    assert guide_path.parent == (tmp_path / "bd-distribuidos").resolve()
    assert manifest_path.parent == (tmp_path / "bd-distribuidos").resolve()

    slug_report = models.StudySessionReport(
        topic="Bancos de Dados Distribuidos",
        topic_slug="meu-slug-estudo",
        analysis_date="2026-11-29",
        candidates=[cand],
    )
    slug_guide, _ = rep_gen.write_study_artifacts(slug_report, base_dir=tmp_path)
    assert slug_guide.parent == (tmp_path / "meu-slug-estudo").resolve()
