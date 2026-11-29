"""Gerador de guia de estudo Markdown e manifesto JSON para a skill youtube-study."""

import json
from pathlib import Path

try:
    from .models import (
        DownloadStatus,
        StudySessionReport,
        format_seconds,
        slugify_topic,
    )
except ImportError:
    from models import (  # type: ignore[no-redef]
        DownloadStatus,
        StudySessionReport,
        format_seconds,
        slugify_topic,
    )


def resolve_study_directory(topic: str, base_dir: Path | None = None) -> Path:
    """Resolve o diretorio padrao `<diretorio-atual>/<assunto-slug>` para estudo.

    Args:
        topic: Nome do assunto de estudo.
        base_dir: Diretorio base opcional; quando omitido usa o diretorio atual.

    Returns:
        Caminho da pasta dedicada ao assunto.
    """
    root = base_dir if base_dir is not None else Path.cwd()
    return root / slugify_topic(topic)


def generate_study_guide_markdown(
    report: StudySessionReport,
    include_download_offer: bool = True,
) -> str:
    """Renderiza o guia de estudo ranqueado em GitHub Flavored Markdown.

    Args:
        report: Instancia consolidada da sessao de curadoria.
        include_download_offer: Se True e o ambiente for local, inclui secao
            oferecendo o download local organizado na pasta do assunto.

    Returns:
        Documento Markdown pronto para entrega ao estudante ou gravacao em disco.
    """
    summary = report.to_summary_dict()
    dest_label = report.destination_dir or f"./{report.topic_slug}/"
    env_label = "Local (com yt-dlp)" if report.is_local_env else "Remoto / Web"

    lines: list[str] = [
        f"# Guia de Estudo no YouTube: {report.topic}",
        "",
        f"- **Data da Curadoria:** {report.analysis_date}",
        f"- **Ambiente de Execucao:** {env_label}",
        f"- **Pasta Padrao do Assunto:** `{dest_label}`",
        f"- **Videos Aprovados no Ranking:** {summary['approved_count']}",
        f"- **Candidatos Descartados na Triagem:** {summary['rejected_count']}",
        "",
    ]

    if not report.candidates:
        lines.extend(
            [
                "## Resultado da Curadoria",
                "",
                "Nenhum video candidato atingiu os criterios minimos de autoridade "
                "e profundidade validada para este tema.",
                "",
            ]
        )
    else:
        lines.extend(
            [
                "## Ranking das Melhores Aulas",
                "",
                (
                    "| Rank | Video | Canal (Tier) | Idioma / Legendas "
                    "| Duracao | Papel | Nota |"
                ),
                "| :---: | :--- | :--- | :--- | :---: | :--- | :---: |",
            ]
        )

        for idx, cand in enumerate(report.candidates, start=1):
            score = cand.compute_score().total
            lang_info = (
                f"{cand.language.value.upper()} / {cand.subtitles.summary_label()}"
            )
            duration_str = format_seconds(cand.duration_seconds)
            lines.append(
                f"| #{idx} | [{cand.title}]({cand.url}) | "
                f"{cand.channel_name} (`{cand.authority_tier.name}`) | "
                f"{lang_info} | {duration_str} | {cand.study_role.value} | "
                f"`{score:.3f}` |"
            )

        lines.extend(["", "## Detalhamento e Trechos de Maior Importancia", ""])

        for idx, cand in enumerate(report.candidates, start=1):
            breakdown = cand.compute_score()
            lines.extend(
                [
                    f"### #{idx} {cand.title}",
                    "",
                    f"- **Canal:** {cand.channel_name} ({cand.authority_tier.value})",
                    f"- **Confirmacao da Fonte:** {cand.authority_evidence}",
                    f"- **Papel no Estudo:** {cand.study_role.value}",
                    f"- **Idioma e Legendas:** {cand.language.value.upper()} | "
                    f"{cand.subtitles.summary_label()}",
                    f"- **Duracao:** {format_seconds(cand.duration_seconds)}",
                    f"- **Validacao do Conteudo:** {cand.validation_method.label}",
                    f"- **Nota Composta:** `{breakdown.total:.3f}` "
                    f"(Autoridade `{breakdown.authority:.2f}`, "
                    f"Profundidade `{breakdown.effective_depth:.2f}`, "
                    f"Estrutura `{breakdown.didactic_structure:.2f}`, "
                    f"Atualidade `{breakdown.recency:.2f}`, "
                    f"Idioma/Legendas `{breakdown.language_accessibility:.2f}`)",
                ]
            )

            if cand.playlist_title:
                playlist_repr = (
                    f"[{cand.playlist_title}]({cand.playlist_url})"
                    if cand.playlist_url
                    else cand.playlist_title
                )
                lines.append(f"- **Curso / Playlist:** {playlist_repr}")

            if cand.license:
                lines.append(f"- **Licenca Informada:** {cand.license}")

            if cand.rationale:
                lines.append(f"- **Por que estudar por esta aula:** {cand.rationale}")

            lines.append("")
            if cand.highlights:
                lines.append("**Onde o assunto e abordado com mais importancia:**")
                lines.append("")
                for hl in cand.highlights:
                    link = hl.youtube_url(cand.video_id)
                    lines.append(
                        f"- [{hl.formatted_range()}]({link}) **{hl.title}** "
                        f"({hl.source}): {hl.summary}"
                    )
            else:
                lines.append(
                    "**Trechos destacados:** Pendente (nao havia capitulos nem "
                    "transcricao acessivel para localizar intervalos com seguranca)."
                )
            lines.append("")

    all_downloads = [
        (cand, dl) for cand in report.candidates for dl in cand.downloads
    ]
    if all_downloads:
        lines.extend(
            [
                "## Arquivos Baixados Localmente",
                "",
                "| Video | Modo | Status | ffprobe | Caminho Local | Observacoes |",
                "| :--- | :--- | :---: | :---: | :--- | :--- |",
            ]
        )
        for cand, dl in all_downloads:
            ffprobe_flag = "Sim" if dl.verified_with_ffprobe else "Nao"
            path_repr = f"`{dl.file_path}`" if dl.file_path else "-"
            notes_repr = dl.notes or "-"
            lines.append(
                f"| {cand.title} | `{dl.media_mode.value}` | `{dl.status.value}` | "
                f"{ffprobe_flag} | {path_repr} | {notes_repr} |"
            )
        lines.append("")

    has_completed_downloads = any(
        dl.status in (DownloadStatus.DOWNLOADED, DownloadStatus.VERIFIED)
        for _, dl in all_downloads
    )
    if (
        include_download_offer
        and report.is_local_env
        and report.candidates
        and not has_completed_downloads
    ):
        lines.extend(
            [
                "## Opcao de Download Local",
                "",
                f"Voce esta em ambiente local com `yt-dlp`. Caso queira salvar "
                f"algum dos videos para estudo offline na pasta `{dest_label}`, "
                "informe os numeros do ranking e o formato preferido:",
                "",
                "- **Video completo com audio e legendas** (padrao para estudo).",
                "- **Apenas audio** para revisao.",
            ]
        )
        if report.ffmpeg_available:
            lines.append(
                "- **Apenas o trecho principal** usando os timestamps destacados acima."
            )
        else:
            lines.append(
                "- **Aviso de ambiente:** `ffmpeg` nao foi detectado no PATH. "
                "O download usara o melhor arquivo combinado (video+audio) "
                "disponivel; recorte por trecho e mesclagem em 1080p exigem "
                "`ffmpeg`."
            )
        lines.append("")

    if report.rejected:
        lines.extend(
            [
                "## Candidatos Descartados na Triagem",
                "",
                "| Video | Canal | Motivo |",
                "| :--- | :--- | :--- |",
            ]
        )
        for rej in report.rejected:
            lines.append(
                f"| [{rej.title}]({rej.url}) | {rej.channel_name} | {rej.reason} |"
            )
        lines.append("")

    if report.notes:
        lines.extend(["## Notas da Sessao", ""])
        for note in report.notes:
            lines.append(f"- {note}")
        lines.append("")

    return "\n".join(lines)


def generate_manifest_json(report: StudySessionReport) -> str:
    """Serializa o manifesto estruturado da sessao em JSON legivel.

    Args:
        report: Instancia consolidada da sessao de curadoria.

    Returns:
        String JSON indentada com caracteres UTF-8 preservados.
    """
    return json.dumps(report.model_dump(), indent=2, ensure_ascii=False)


def write_study_artifacts(
    report: StudySessionReport,
    base_dir: Path | None = None,
    include_download_offer: bool = True,
) -> tuple[Path, Path]:
    """Grava `study-guide.md` e `study-manifest.json` na pasta do assunto.

    Args:
        report: Instancia consolidada da sessao de curadoria.
        base_dir: Diretorio base opcional; padrao e o diretorio de trabalho atual.
        include_download_offer: Controla exibicao da oferta de download no guia.

    Returns:
        Tupla `(caminho_study_guide, caminho_study_manifest)`.
    """
    if report.destination_dir:
        dest_path = Path(report.destination_dir)
        if not dest_path.is_absolute() and base_dir is not None:
            target_dir = (base_dir / dest_path).resolve()
        else:
            target_dir = dest_path.resolve()
    else:
        root = base_dir if base_dir is not None else Path.cwd()
        slug = report.topic_slug or slugify_topic(report.topic)
        target_dir = (root / slug).resolve()

    target_dir.mkdir(parents=True, exist_ok=True)
    report.destination_dir = str(target_dir)

    guide_path = target_dir / "study-guide.md"
    manifest_path = target_dir / "study-manifest.json"

    guide_path.write_text(
        generate_study_guide_markdown(
            report, include_download_offer=include_download_offer
        ),
        encoding="utf-8",
    )
    manifest_path.write_text(generate_manifest_json(report), encoding="utf-8")

    return guide_path, manifest_path
