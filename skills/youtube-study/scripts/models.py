"""Modelos Pydantic, rubrica deterministica e utilitarios da skill youtube-study."""

import re
import unicodedata
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, field_validator, model_validator

MIN_QUALIFYING_SCORE = 0.60
MIN_QUALIFYING_DEPTH = 0.45
DEFAULT_MAX_RANKED = 5


def normalize_text(text: str) -> str:
    """Remove acentos, reduz para minusculas e normaliza espacos em branco.

    Args:
        text: Texto de entrada a ser normalizado.

    Returns:
        Texto em ASCII minusculo com espacos simples.
    """
    decomposed = unicodedata.normalize("NFKD", text)
    ascii_only = decomposed.encode("ascii", "ignore").decode("ascii")
    return re.sub(r"\s+", " ", ascii_only).strip().lower()


def slugify_topic(topic: str, max_length: int = 80) -> str:
    """Converte o assunto de estudo em nome de pasta seguro para Windows e POSIX.

    Args:
        topic: Nome do assunto ou titulo do video.
        max_length: Comprimento maximo permitido para o slug.

    Returns:
        Identificador estavel em minusculas separado por hifens.

    Raises:
        ValueError: Se o texto nao produzir caracteres alfanumericos validos.
    """
    cleaned = normalize_text(topic)
    slug = re.sub(r"[^a-z0-9]+", "-", cleaned).strip("-")
    if max_length > 0:
        slug = slug[:max_length].rstrip("-")
    if not slug:
        raise ValueError(
            "Nao foi possivel gerar um slug valido a partir do texto informado."
        )
    return slug


def format_seconds(seconds: int, always_hours: bool = False) -> str:
    """Formata segundos inteiros em representacao legivel MM:SS ou HH:MM:SS.

    Args:
        seconds: Quantidade nao negativa de segundos.
        always_hours: Se True, sempre inclui o componente de horas (HH:MM:SS).

    Returns:
        Timestamp formatado.

    Raises:
        ValueError: Se o valor de segundos for negativo.
    """
    if seconds < 0:
        raise ValueError("Segundos nao podem ser negativos.")

    hours, remainder = divmod(seconds, 3600)
    minutes, secs = divmod(remainder, 60)
    if always_hours or hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def parse_timestamp_to_seconds(timestamp: str) -> int:
    """Converte timestamps nos formatos SS, MM:SS ou HH:MM:SS[.ms|,ms] em segundos.

    Args:
        timestamp: Cadeia representando um ponto temporal.

    Returns:
        Numero inteiro de segundos arredondado para baixo.

    Raises:
        ValueError: Se o formato do timestamp for invalido.
    """
    cleaned = timestamp.strip().replace(",", ".")
    parts = cleaned.split(":")
    if len(parts) not in (1, 2, 3):
        raise ValueError(f"Formato de timestamp invalido: '{timestamp}'.")

    try:
        numeric_parts = [float(p) for p in parts]
    except ValueError as err:
        raise ValueError(
            f"Timestamp contem valores nao numericos: '{timestamp}'."
        ) from err

    if any(value < 0 for value in numeric_parts):
        raise ValueError(f"Timestamp nao pode conter valores negativos: '{timestamp}'.")

    if len(numeric_parts) == 1:
        total = numeric_parts[0]
    elif len(numeric_parts) == 2:
        total = numeric_parts[0] * 60 + numeric_parts[1]
    else:
        total = numeric_parts[0] * 3600 + numeric_parts[1] * 60 + numeric_parts[2]

    return int(total)


class AuthorityTier(str, Enum):
    """Niveis de autoridade aceitos para fontes de estudo no YouTube."""

    TIER_1 = "Tier 1: Institucional e Academico"
    TIER_2 = "Tier 2: Docentes e Pesquisadores Verificaveis"
    TIER_3 = "Tier 3: Educadores Independentes Renomados"
    DISQUALIFIED = "Desqualificado"

    @property
    def base_weight(self) -> float:
        """Retorna o peso base de autoridade atribuido ao nivel da fonte.

        Returns:
            Peso normalizado entre 0.0 e 1.0.
        """
        weights = {
            AuthorityTier.TIER_1: 1.00,
            AuthorityTier.TIER_2: 0.88,
            AuthorityTier.TIER_3: 0.75,
            AuthorityTier.DISQUALIFIED: 0.00,
        }
        return weights[self]


class ContentLanguage(str, Enum):
    """Idioma principal do audio da aula."""

    PT = "pt"
    EN = "en"
    OTHER = "other"

    @property
    def priority_rank(self) -> int:
        """Retorna a prioridade de desempate por idioma (maior vence).

        Returns:
            Inteiro indicando preferencia de idioma (PT > EN > OTHER).
        """
        ranks = {
            ContentLanguage.PT: 2,
            ContentLanguage.EN: 1,
            ContentLanguage.OTHER: 0,
        }
        return ranks[self]


class ValidationMethod(str, Enum):
    """Metodo efetivamente utilizado para validar o conteudo interno do video."""

    CHAPTERS_AND_TRANSCRIPT = "chapters_and_transcript"
    TRANSCRIPT_ONLY = "transcript_only"
    CHAPTERS_ONLY = "chapters_only"
    METADATA_ONLY = "metadata_only"

    @property
    def depth_cap(self) -> float:
        """Retorna o teto de pontuacao de profundidade permitido pelo metodo.

        Returns:
            Limite superior entre 0.55 e 1.00 para evitar inflacao sem evidencia.
        """
        caps = {
            ValidationMethod.CHAPTERS_AND_TRANSCRIPT: 1.00,
            ValidationMethod.TRANSCRIPT_ONLY: 1.00,
            ValidationMethod.CHAPTERS_ONLY: 0.80,
            ValidationMethod.METADATA_ONLY: 0.55,
        }
        return caps[self]

    @property
    def label(self) -> str:
        """Retorna rotulo legivel em portugues para exibicao no guia.

        Returns:
            Descricao curta do metodo de validacao.
        """
        labels = {
            ValidationMethod.CHAPTERS_AND_TRANSCRIPT: "Capitulos e transcricao",
            ValidationMethod.TRANSCRIPT_ONLY: "Transcricao",
            ValidationMethod.CHAPTERS_ONLY: "Capitulos e descricao",
            ValidationMethod.METADATA_ONLY: (
                "Apenas metadados (nao validado no conteudo)"
            ),
        }
        return labels[self]


class StudyRole(str, Enum):
    """Papel pedagogico recomendado para o video dentro do plano de estudo."""

    BASE_CONCEITUAL = "Base conceitual"
    CURSO_COMPLETO = "Curso completo"
    INTUICAO_VISUAL = "Intuicao visual"
    DEMONSTRACAO_FORMAL = "Demonstracao formal"
    APLICACAO_PRATICA = "Aplicacao pratica"
    REVISAO_RAPIDA = "Revisao rapida"


class TopicVolatility(str, Enum):
    """Sensibilidade temporal do assunto de estudo."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class MediaMode(str, Enum):
    """Modalidade de download local solicitada pelo usuario."""

    FULL_VIDEO = "full_video"
    SECTION_CLIP = "section_clip"
    AUDIO_ONLY = "audio_only"


class DownloadStatus(str, Enum):
    """Estado do ciclo de vida de um artefato local baixado."""

    PENDING = "pending"
    DOWNLOADED = "downloaded"
    VERIFIED = "verified"
    FAILED = "failed"


class SubtitleTrackInfo(BaseModel):
    """Resumo da disponibilidade de legendas de um video.

    Attributes:
        manual_langs: Codigos de idiomas com legendas revisadas/manuais.
        auto_langs: Codigos de idiomas com legendas geradas automaticamente.
    """

    manual_langs: list[str] = Field(default_factory=list)
    auto_langs: list[str] = Field(default_factory=list)

    def has_language(self, prefix: str) -> bool:
        """Verifica se ha legenda manual ou automatica para o prefixo de idioma.

        Args:
            prefix: Prefixo ISO do idioma (ex.: 'pt' ou 'en').

        Returns:
            True quando existir ao menos uma trilha compativel.
        """
        target = prefix.lower()
        all_langs = [*self.manual_langs, *self.auto_langs]
        return any(
            lang.lower() == target or lang.lower().startswith(f"{target}-")
            for lang in all_langs
        )

    @property
    def has_pt(self) -> bool:
        """Indica presenca de legenda em portugues.

        Returns:
            True se houver legenda em portugues.
        """
        return self.has_language("pt")

    @property
    def has_en(self) -> bool:
        """Indica presenca de legenda em ingles.

        Returns:
            True se houver legenda em ingles.
        """
        return self.has_language("en")

    @property
    def has_any(self) -> bool:
        """Indica presenca de qualquer legenda disponivel.

        Returns:
            True se existir ao menos uma trilha manual ou automatica.
        """
        return bool(self.manual_langs or self.auto_langs)

    def summary_label(self) -> str:
        """Produz texto compacto indicando legendas PT/EN disponiveis.

        Returns:
            Descricao legivel das legendas relevantes.
        """
        tags: list[str] = []
        if self.has_pt:
            pt_manual = any(
                lang.lower() == "pt" or lang.lower().startswith("pt-")
                for lang in self.manual_langs
            )
            tags.append("PT (manual)" if pt_manual else "PT (auto)")
        if self.has_en:
            en_manual = any(
                lang.lower() == "en" or lang.lower().startswith("en-")
                for lang in self.manual_langs
            )
            tags.append("EN (manual)" if en_manual else "EN (auto)")
        return ", ".join(tags) if tags else "Sem legendas PT/EN"


class TimestampHighlight(BaseModel):
    """Trecho de alta relevancia dentro de uma aula no YouTube.

    Attributes:
        start_seconds: Segundo inicial do trecho.
        end_seconds: Segundo final do trecho (opcional quando pontual).
        title: Rotulo curto do subtopico abordado no trecho.
        summary: Explicacao objetiva do que e ensinado no intervalo.
        source: Origem da evidencia ('chapter', 'transcript' ou 'description').
        relevance_score: Pontuacao opcional de densidade/relevancia (0.0 a 1.0).
    """

    start_seconds: int = Field(..., ge=0)
    end_seconds: int | None = Field(default=None, ge=0)
    title: str = Field(..., min_length=2)
    summary: str = Field(..., min_length=3)
    source: str = "transcript"
    relevance_score: float = Field(default=1.0, ge=0.0, le=1.0)

    @model_validator(mode="after")
    def _validate_range(self) -> "TimestampHighlight":
        """Garante que o tempo final nao seja anterior ao inicial.

        Returns:
            Propria instancia validada.

        Raises:
            ValueError: Se end_seconds for menor que start_seconds.
        """
        if self.end_seconds is not None and self.end_seconds < self.start_seconds:
            raise ValueError("end_seconds nao pode ser menor que start_seconds.")
        return self

    def formatted_range(self) -> str:
        """Formata o intervalo para exibicao humana (MM:SS ou HH:MM:SS).

        Returns:
            String formatada do intervalo temporal.
        """
        start_str = format_seconds(self.start_seconds)
        if self.end_seconds is None or self.end_seconds == self.start_seconds:
            return start_str
        return f"{start_str}-{format_seconds(self.end_seconds)}"

    def section_spec(self) -> str | None:
        """Retorna especificacao compativel com `--download-sections` do yt-dlp.

        Returns:
            Intervalo `*HH:MM:SS-HH:MM:SS` quando houver tempo final, ou None.
        """
        if self.end_seconds is None or self.end_seconds <= self.start_seconds:
            return None
        start_full = format_seconds(self.start_seconds, always_hours=True)
        end_full = format_seconds(self.end_seconds, always_hours=True)
        return f"*{start_full}-{end_full}"

    def youtube_url(self, video_id: str) -> str:
        """Monta link clicavel do YouTube apontando direto para o inicio do trecho.

        Args:
            video_id: Identificador do video no YouTube.

        Returns:
            URL completa com parametro `&t=<segundos>s`.
        """
        return f"https://www.youtube.com/watch?v={video_id}&t={self.start_seconds}s"


class ScoreBreakdown(BaseModel):
    """Decomposicao transparente dos componentes da nota de um candidato.

    Attributes:
        authority: Peso de autoridade do Tier (0.0 a 1.0).
        effective_depth: Profundidade validada apos teto do metodo (0.0 a 1.0).
        didactic_structure: Nota de estrutura didatica e completude (0.0 a 1.0).
        recency: Adequacao temporal ao tema (0.0 a 1.0).
        language_accessibility: Nota de idioma e legendas (0.0 a 1.0).
        total: Pontuacao ponderada final arredondada em 3 casas.
    """

    authority: float = Field(..., ge=0.0, le=1.0)
    effective_depth: float = Field(..., ge=0.0, le=1.0)
    didactic_structure: float = Field(..., ge=0.0, le=1.0)
    recency: float = Field(..., ge=0.0, le=1.0)
    language_accessibility: float = Field(..., ge=0.0, le=1.0)
    total: float = Field(..., ge=0.0, le=1.0)


class DownloadArtifact(BaseModel):
    """Registro de um arquivo local baixado para estudo offline.

    Attributes:
        video_id: Identificador do video no YouTube.
        section_range: Intervalo recortado (ou None para video completo).
        media_mode: Modalidade baixada (video completo, recorte ou audio).
        format_id: Identificador de formato reportado pelo yt-dlp.
        file_path: Caminho do arquivo salvo localmente.
        subtitle_paths: Caminhos das legendas baixadas junto ao arquivo.
        status: Estado atual do download/verificacao.
        verified_with_ffprobe: Indica se streams foram conferidos com ffprobe.
        size_bytes: Tamanho observado em bytes.
        notes: Observacoes operacionais ou motivo de falha.
    """

    video_id: str = Field(..., min_length=3)
    section_range: str | None = None
    media_mode: MediaMode = MediaMode.FULL_VIDEO
    format_id: str = "unknown"
    file_path: str | None = None
    subtitle_paths: list[str] = Field(default_factory=list)
    status: DownloadStatus = DownloadStatus.PENDING
    verified_with_ffprobe: bool = False
    size_bytes: int | None = Field(default=None, ge=0)
    notes: str | None = None

    def dedup_key(self) -> tuple[str, str | None, str, str]:
        """Retorna chave composta de deduplicacao do artefato.

        Returns:
            Tupla (video_id, section_range, media_mode, format_id).
        """
        return (
            self.video_id,
            self.section_range,
            self.media_mode.value,
            self.format_id,
        )


class StudyVideoCandidate(BaseModel):
    """Candidato a aula ou video de estudo avaliado no YouTube.

    Attributes:
        video_id: Identificador do video no YouTube.
        title: Titulo original do video.
        url: URL publica completa do video.
        channel_name: Nome do canal publicador.
        channel_id: Identificador estavel do canal no YouTube.
        channel_url: URL do canal.
        authority_tier: Nivel de autoridade (Tier 1, 2, 3 ou desqualificado).
        authority_evidence: Evidencia verificavel que confirma a identidade da fonte.
        language: Idioma principal do audio (pt, en ou other).
        duration_seconds: Duracao total em segundos.
        upload_date: Data de publicacao (AAAA-MM-DD ou AAAAMMDD).
        playlist_title: Nome da playlist/curso quando o video integra uma serie.
        playlist_url: URL da playlist de curso completo, se existir.
        license: Licenca informada nos metadados do YouTube.
        subtitles: Informacoes de legendas manuais e automaticas.
        validation_method: Como o conteudo interno foi confirmado.
        study_role: Papel recomendado no plano de estudo.
        depth_score: Nota bruta de profundidade no tema (0.0 a 1.0).
        structure_score: Nota de estrutura didatica e completude (0.0 a 1.0).
        recency_score: Nota de atualidade contextualizada pelo tema (0.0 a 1.0).
        is_short: True se o video for um YouTube Short ou corte muito curto.
        is_promotional_funnel: True se o video tiver foco promocional/funil de venda.
        highlights: Lista de trechos onde o assunto e aprofundado com mais importancia.
        rationale: Sintese do motivo pelo qual o video vale o estudo.
        downloads: Artefatos locais associados a este video.
    """

    video_id: str = Field(..., min_length=3)
    title: str = Field(..., min_length=2)
    url: str = Field(..., min_length=10)
    channel_name: str = Field(..., min_length=1)
    channel_id: str | None = None
    channel_url: str | None = None
    authority_tier: AuthorityTier
    authority_evidence: str = Field(..., min_length=5)
    language: ContentLanguage = ContentLanguage.PT
    duration_seconds: int = Field(..., ge=0)
    upload_date: str | None = None
    playlist_title: str | None = None
    playlist_url: str | None = None
    license: str | None = None
    subtitles: SubtitleTrackInfo = Field(default_factory=SubtitleTrackInfo)
    validation_method: ValidationMethod = ValidationMethod.METADATA_ONLY
    study_role: StudyRole = StudyRole.BASE_CONCEITUAL
    depth_score: float = Field(..., ge=0.0, le=1.0)
    structure_score: float = Field(..., ge=0.0, le=1.0)
    recency_score: float = Field(default=0.85, ge=0.0, le=1.0)
    is_short: bool = False
    is_promotional_funnel: bool = False
    highlights: list[TimestampHighlight] = Field(default_factory=list)
    rationale: str = ""
    downloads: list[DownloadArtifact] = Field(default_factory=list)

    @staticmethod
    def _normalize_enum_token(raw: str) -> str:
        """Normaliza texto removendo acentos e convertendo separadores para underscore.

        Args:
            raw: Valor textual bruto recebido na validacao.

        Returns:
            Token em minusculas sem acentos com palavras separadas por `_`.
        """
        decomposed = unicodedata.normalize("NFKD", raw.strip())
        ascii_only = decomposed.encode("ascii", "ignore").decode("ascii")
        return re.sub(r"[^a-z0-9]+", "_", ascii_only.lower()).strip("_")

    @field_validator("authority_tier", mode="before")
    @classmethod
    def _coerce_authority_tier(cls, value: Any) -> Any:
        """Aceita rotulos canonicos e aliases curtos/normalizados para AuthorityTier.

        Args:
            value: Valor recebido para o campo `authority_tier`.

        Returns:
            Instancia de AuthorityTier ou valor original para validacao padrao.
        """
        if isinstance(value, AuthorityTier) or not isinstance(value, str):
            return value
        token = cls._normalize_enum_token(value)
        if token in {
            "tier_1",
            "tier_1_institucional_e_academico",
            "tier_1_institucional_e_oficial",
            "institucional_e_academico",
            "institucional_e_oficial",
        }:
            return AuthorityTier.TIER_1
        if token in {
            "tier_2",
            "tier_2_docentes_e_pesquisadores",
            "tier_2_docentes_e_pesquisadores_verificaveis",
            "docentes_e_pesquisadores",
            "docentes_e_pesquisadores_verificaveis",
        }:
            return AuthorityTier.TIER_2
        if token in {
            "tier_3",
            "tier_3_educadores_independentes_renomados",
            "educadores_independentes_renomados",
        }:
            return AuthorityTier.TIER_3
        if token in {"desqualificado", "disqualified"}:
            return AuthorityTier.DISQUALIFIED
        return value

    @field_validator("study_role", mode="before")
    @classmethod
    def _coerce_study_role(cls, value: Any) -> Any:
        """Aceita rotulos canonicos e aliases snake_case para StudyRole.

        Args:
            value: Valor recebido para o campo `study_role`.

        Returns:
            Instancia de StudyRole ou valor original para validacao padrao.
        """
        if isinstance(value, StudyRole) or not isinstance(value, str):
            return value
        aliases = {
            "base_conceitual": StudyRole.BASE_CONCEITUAL,
            "curso_completo": StudyRole.CURSO_COMPLETO,
            "intuicao_visual": StudyRole.INTUICAO_VISUAL,
            "demonstracao_formal": StudyRole.DEMONSTRACAO_FORMAL,
            "aplicacao_pratica": StudyRole.APLICACAO_PRATICA,
            "revisao_rapida": StudyRole.REVISAO_RAPIDA,
        }
        return aliases.get(cls._normalize_enum_token(value), value)

    def compute_language_accessibility_score(self) -> float:
        """Calcula pontuacao de idioma e legendas priorizando PT com suporte a EN.

        Returns:
            Nota normalizada entre 0.35 e 1.00.
        """
        if self.language == ContentLanguage.PT:
            return 1.00 if self.subtitles.has_any else 0.90
        if self.language == ContentLanguage.EN:
            if self.subtitles.has_pt:
                return 0.85
            if self.subtitles.has_en:
                return 0.75
            return 0.55
        if self.subtitles.has_pt or self.subtitles.has_en:
            return 0.60
        return 0.35

    def compute_score(self) -> ScoreBreakdown:
        """Calcula o score composto deterministico com base na rubrica oficial.

        Returns:
            Instancia de ScoreBreakdown com cada fator e a nota final.
        """
        authority = self.authority_tier.base_weight
        effective_depth = min(self.depth_score, self.validation_method.depth_cap)
        language_acc = self.compute_language_accessibility_score()

        total = (
            (authority * 0.30)
            + (effective_depth * 0.30)
            + (self.structure_score * 0.20)
            + (self.recency_score * 0.10)
            + (language_acc * 0.10)
        )
        return ScoreBreakdown(
            authority=round(authority, 3),
            effective_depth=round(effective_depth, 3),
            didactic_structure=round(self.structure_score, 3),
            recency=round(self.recency_score, 3),
            language_accessibility=round(language_acc, 3),
            total=round(total, 3),
        )

    def disqualification_reason(
        self,
        min_score: float = MIN_QUALIFYING_SCORE,
        min_depth: float = MIN_QUALIFYING_DEPTH,
    ) -> str | None:
        """Verifica se o candidato falha em algum criterio eliminatorio.

        Args:
            min_score: Nota minima composta para entrar no ranking.
            min_depth: Profundidade efetiva minima exigida.

        Returns:
            Descricao objetiva do motivo de rejeicao, ou None se aprovado.
        """
        if self.authority_tier == AuthorityTier.DISQUALIFIED:
            return "Fonte sem autoridade verificavel nos tres niveis aceitos."
        if self.is_short or self.duration_seconds < 120:
            return "Video curto/Short sem extensao suficiente para estudo aprofundado."
        if self.is_promotional_funnel:
            return "Conteudo identificado como funil promocional ou isca comercial."

        breakdown = self.compute_score()
        if breakdown.effective_depth < min_depth:
            return (
                f"Profundidade efetiva insuficiente "
                f"({breakdown.effective_depth:.3f} < {min_depth:.3f})."
            )
        if breakdown.total < min_score:
            return (
                f"Pontuacao composta abaixo do corte minimo "
                f"({breakdown.total:.3f} < {min_score:.3f})."
            )
        return None


class RejectedCandidate(BaseModel):
    """Registro resumido de candidato avaliado e descartado na triagem.

    Attributes:
        video_id: Identificador do video descartado.
        title: Titulo do video.
        channel_name: Nome do canal.
        url: URL publica do video.
        reason: Motivo objetivo do descarte.
    """

    video_id: str
    title: str
    channel_name: str
    url: str
    reason: str


class StudySessionReport(BaseModel):
    """Estado consolidado de uma sessao de curadoria e estudo no YouTube.

    Attributes:
        topic: Tema original pedido pelo usuario.
        topic_slug: Slug seguro usado para a pasta de estudo.
        analysis_date: Data da curadoria no formato ISO AAAA-MM-DD.
        topic_volatility: Volatilidade temporal do assunto.
        is_local_env: Indica se o agente opera em ambiente local com yt-dlp.
        ffmpeg_available: Indica disponibilidade de ffmpeg no PATH.
        ffprobe_available: Indica disponibilidade de ffprobe no PATH.
        destination_dir: Caminho resolvido da pasta de estudo local.
        candidates: Lista dos candidatos aprovados e ranqueados (ate 5 por padrao).
        rejected: Lista de candidatos descartados com motivo.
        notes: Observacoes adicionais sobre lacunas ou pre-requisitos.
    """

    topic: str = Field(..., min_length=2)
    topic_slug: str = ""
    analysis_date: str
    topic_volatility: TopicVolatility = TopicVolatility.LOW
    is_local_env: bool = True
    ffmpeg_available: bool = False
    ffprobe_available: bool = False
    destination_dir: str | None = None
    candidates: list[StudyVideoCandidate] = Field(default_factory=list)
    rejected: list[RejectedCandidate] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _ensure_topic_slug(self) -> "StudySessionReport":
        """Preenche topic_slug automaticamente a partir de topic quando vazio.

        Returns:
            Propria instancia validada.
        """
        if not self.topic_slug:
            self.topic_slug = slugify_topic(self.topic)
        return self

    def to_summary_dict(self) -> dict[str, Any]:
        """Gera sumario quantitativo da sessao de curadoria.

        Returns:
            Dicionario com contagens por Tier, idioma e downloads.
        """
        tier_counts: dict[str, int] = {}
        lang_counts: dict[str, int] = {}
        download_counts: dict[str, int] = {}

        for cand in self.candidates:
            tier_counts[cand.authority_tier.name] = (
                tier_counts.get(cand.authority_tier.name, 0) + 1
            )
            lang_counts[cand.language.value] = (
                lang_counts.get(cand.language.value, 0) + 1
            )
            for dl in cand.downloads:
                download_counts[dl.status.value] = (
                    download_counts.get(dl.status.value, 0) + 1
                )

        return {
            "topic": self.topic,
            "topic_slug": self.topic_slug,
            "analysis_date": self.analysis_date,
            "approved_count": len(self.candidates),
            "rejected_count": len(self.rejected),
            "tier_counts": tier_counts,
            "language_counts": lang_counts,
            "download_counts": download_counts,
        }
