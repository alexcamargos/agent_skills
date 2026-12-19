"""Testes de conformidade, seguranca e regras da fluxo-editorial."""

import importlib.util
import re
import sys
from pathlib import Path
from types import ModuleType

import pytest

from agent_skills.security_auditor import LocalSecurityAuditor, Severity
from agent_skills.validator import (
    MAX_SKILL_BODY_LINES,
    RESERVED_NAME_WORDS,
    check_skill_warnings,
    validate_skill_directory,
    validate_skill_evals,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = REPO_ROOT / "skills" / "fluxo-editorial"


def _load_channel_lint() -> ModuleType:
    """Carrega dinamicamente o modulo CLI ``channel_lint.py`` da skill.

    Returns:
        Modulo Python carregado contendo ``lint_content`` e ``main``.
    """
    module_path = SKILL_DIR / "scripts" / "channel_lint.py"
    spec = importlib.util.spec_from_file_location("eco_channel_lint", module_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["eco_channel_lint"] = module
    spec.loader.exec_module(module)
    return module


def _valid_blog_body(word_repeat: int = 90) -> str:
    """Monta corpo de blog sintetico dentro da faixa de palavras para testes.

    Args:
        word_repeat: Quantidade de repeticoes da frase-base para atingir 600+ palavras.

    Returns:
        Texto Markdown estruturado com subtitulos afirmativos e Para Aprofundar.
    """
    sentence = (
        "Separar o dado bruto da camada visual evita acoplamento e facilita "
        "auditoria cotidiana sem depender de menus fechados."
    )
    block = " ".join([sentence] * (word_repeat // 3))
    return (
        "# Autonomia em Dados Locais\n\n"
        "Como arquivos abertos reduzem manutencao em paineis analiticos.\n\n"
        "## Quando a interface fechada cobra juros\n\n"
        f"{block}\n\n"
        "## Arquitetura simples sobrevive melhor\n\n"
        f"{block}\n\n"
        "## O Como Fazer\n\n"
        f"{block}\n\n"
        "- Versione transformacoes SQL em repositorio Git.\n"
        "- Valide esquemas em Parquet antes de publicar.\n\n"
        "## Para Aprofundar\n\n"
        "- Martin Kleppmann, Designing Data-Intensive Applications (O'Reilly, 2017).\n"
    )


def test_fluxo_editorial_metadata_topology_and_evals() -> None:
    """Valida topologia plana, frontmatter, tamanho, TOC e evals.json."""
    assert SKILL_DIR.is_dir()
    assert (SKILL_DIR / "SKILL.md").is_file()
    assert (SKILL_DIR / "README.md").is_file()
    assert (SKILL_DIR / "evals.json").is_file()
    assert (SKILL_DIR / "scripts" / "channel_lint.py").is_file()

    metadata = validate_skill_directory(SKILL_DIR)
    assert metadata.name == "fluxo-editorial"
    desc_lower = metadata.description.lower()
    assert "humanizer" in desc_lower
    assert "linkedin" in desc_lower
    assert "coment" in desc_lower
    assert check_skill_warnings(SKILL_DIR) == []

    skill_text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    body = re.split(
        r"^---\r?\n.*?\r?\n---\r?\n?", skill_text, maxsplit=1, flags=re.S
    )[1]
    assert len(body.splitlines()) <= MAX_SKILL_BODY_LINES

    suite = validate_skill_evals(SKILL_DIR)
    assert suite.skill == "fluxo-editorial"
    assert sum(1 for case in suite.cases if case.should_trigger) >= 3
    assert sum(1 for case in suite.cases if not case.should_trigger) >= 1

    neg_text = " ".join(
        " ".join(case.expected_behavior).lower()
        for case in suite.cases
        if not case.should_trigger
    )
    for sibling in ("humanizer", "scientific-writing", "asd-ste100-ptbr"):
        assert sibling in neg_text


def test_fluxo_editorial_security_and_platform_agnosticism() -> None:
    """Garante auditoria local SAFE e ausencia de palavras reservadas."""
    result = LocalSecurityAuditor.audit_skill(SKILL_DIR)
    assert result.is_safe is True
    assert result.severity == Severity.SAFE
    assert result.findings == []

    for path in sorted(SKILL_DIR.rglob("*")):
        if path.is_file() and path.suffix.lower() in {".md", ".json", ".py"}:
            content_lower = path.read_text(encoding="utf-8").lower()
            for reserved in RESERVED_NAME_WORDS:
                assert reserved not in content_lower, (
                    f"Palavra reservada '{reserved}' encontrada em {path.name}."
                )


def test_fluxo_editorial_covers_stages_modules_and_references() -> None:
    """Verifica cobertura das 4 etapas, pilares, modulos e links relativos."""
    skill_text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    for expected in (
        "## Quando Usar",
        "## Escopo e Fronteiras com Outras Skills",
        "## Metodologia Passo a Passo",
        "Etapa 1: Diagnóstico, Calibragem e Roteamento de Canal",
        "Etapa 2: Arquitetura de Voz e Raciocínio Autoral",
        "Etapa 3: Adaptação Formal ao Canal",
        "Etapa 4: Passagem Obrigatória pela Skill `humanizer`",
        "Autonomia e Controle acima de Conveniência Cega",
        "Atenção e Fundamentos acima de Automação Preguiçosa",
        "Clareza de Ação e Respeito Humano",
        "Personal Voice Override",
        "Comentário Estratégico",
        "Para Aprofundar",
        "Matriz de Precedência",
        "channel_lint.py",
    ):
        assert expected in skill_text

    expected_docs = [
        SKILL_DIR / "references" / "arquitetura-voz-e-roteamento.md",
        SKILL_DIR / "references" / "modulos-de-canal.md",
        SKILL_DIR / "references" / "orquestracao-humanizer-e-precedencia.md",
        SKILL_DIR / "examples" / "orquestracao-multicanal.md",
    ]
    for doc in expected_docs:
        assert doc.is_file()
        assert doc.read_text(encoding="utf-8").strip()
        assert doc.relative_to(SKILL_DIR).as_posix() in skill_text


def test_channel_lint_blog_clean_frontmatter_and_fenced_yaml() -> None:
    """Valida blog limpo com YAML no topo e tambem com bloco ```yaml``` ao final."""
    linter = _load_channel_lint()
    meta_desc = (
        "Dashboards inchados escondem acoplamento tecnico e custo de manutencao. "
        "Veja como arquivos abertos devolvem autonomia e clareza aos seus dados."
    )
    assert 140 <= len(meta_desc) <= 160

    frontmatter_doc = (
        "---\n"
        "slug: autonomia-em-dados-locais\n"
        f"meta_description: {meta_desc}\n"
        "tags: [arquitetura-de-dados, local-first, sql-versionado]\n"
        "---\n\n"
        + _valid_blog_body()
    )
    rep_fm = linter.lint_content(frontmatter_doc, "blog")
    assert rep_fm.approved is True, f"Achados inesperados: {rep_fm.findings}"
    assert rep_fm.error_count == 0

    fenced_doc = (
        _valid_blog_body()
        + "\n```yaml\n"
        + "slug: autonomia-em-dados-locais\n"
        + f"meta_description: {meta_desc}\n"
        + "tags:\n"
        + "  - arquitetura-de-dados\n"
        + "  - local-first\n"
        + "  - engenharia-de-dados\n"
        + "```\n"
    )
    rep_fenced = linter.lint_content(fenced_doc, "blog")
    assert rep_fenced.approved is True, f"Achados inesperados: {rep_fenced.findings}"
    assert rep_fenced.error_count == 0


def test_channel_lint_blog_dirty_triggers_expected_rules() -> None:
    """Garante deteccao de hashtags, YAML invalido, secoes e cliches no blog."""
    linter = _load_channel_lint()
    dirty_blog = (
        "---\n"
        "slug: Slug Invalido\n"
        "meta_description: Curta demais.\n"
        "tags: [UmaTag, outra_tag]\n"
        "---\n\n"
        "# Titulo\n\n"
        "## Introducao\n\n"
        "No cenario dinamico atual, isso e um divisor de aguas #Dados.\n"
    )
    report = linter.lint_content(dirty_blog, "blog")
    assert report.approved is False
    rules = {item.rule_id for item in report.findings}
    assert {"ECO-002", "ECO-004", "ECO-005", "ECO-006", "ECO-013"}.issubset(rules)


def test_channel_lint_no_false_positive_hashtags_in_headings_code_or_urls() -> None:
    """Ignora cerquilhas em cabecalhos Markdown, blocos de codigo e ancoras URL."""
    linter = _load_channel_lint()
    comment_text = (
        "## Contexto tecnico\n\n"
        "A observacao sobre contratos de esquema em "
        "https://example.com/docs#secao-esquema mostra um risco pratico que vejo "
        "em pipelines locais quando cada equipe altera colunas sem aviso. "
        "Se a validacao rodar antes da publicacao, o erro para na porta de entrada "
        "e a equipe corrige a origem em minutos sem quebrar relatorios downstream.\n\n"
        "```python\n"
        "# Comentario de codigo Python com #TagIgnorada\n"
        "valor = 42\n"
        "```\n"
    )
    report = linter.lint_content(comment_text, "comentario")
    assert report.approved is True, f"Falso positivo detectado: {report.findings}"
    assert not any(item.rule_id == "ECO-002" for item in report.findings)


def test_channel_lint_linkedin_clean_and_dirty() -> None:
    """Valida regras de LinkedIn (ECO-003/007/008/009/014)."""
    linter = _load_channel_lint()
    clean_linkedin = (
        "Um unico ajuste de coluna no CSV do ERP derrubou 42 graficos na sexta.\n\n"
        "Quando abrimos os logs na segunda, 30 graficos nao tinham acesso havia "
        "90 dias. "
        "Criar tela nova parece rapido, mas cada widget esconde regra de negocio.\n\n"
        "Separamos a logica em SQL versionado sob Git e adotamos checagem local com "
        "Parquet antes da carga final. O incidente caiu de horas para minutos.\n\n"
        "Tambem criamos um filtro simples para qualquer pedido novo de indicador: "
        "qual decisao muda quando esse numero sobe ou cai?\n\n"
        "Quando o dado volta para arquivos legiveis, auditar falhas deixa de ser "
        "trabalho arqueologico em menus proprietarios.\n\n"
        "No seu time, quantos graficos sobreviveriam a um corte por uso real "
        "de 90 dias?\n\n"
        "Conte como voce organiza a governanca de metricas na pratica.\n\n"
        "Sem criterio de descarte, todo painel vira arquivo morto em seis meses.\n\n"
        "Qual regra simples ajudou sua equipe a reduzir manutencao reativa?\n\n"
        "#BusinessIntelligence #EngenhariaDeDados #ArquiteturaDeDados #SQL"
    )
    rep_clean = linter.lint_content(clean_linkedin, "linkedin")
    assert rep_clean.approved is True, f"Achados inesperados: {rep_clean.findings}"
    assert rep_clean.error_count == 0

    dirty_linkedin = (
        "---\n"
        "slug: post-invalido\n"
        "---\n\n"
        "Primeira frase. Segunda frase. Terceira frase. Quarta frase em bloco longo. "
        "Veja o link em https://example.com/artigo para mais detalhes.\n\n"
        "- **Passo um**: faca algo.\n"
        "- **Passo dois**: faca outro.\n"
        "- **Passo tres**: conclua.\n\n"
        "#Sucesso #dados_ruins"
    )
    rep_dirty = linter.lint_content(dirty_linkedin, "linkedin")
    assert rep_dirty.approved is False
    rules = {item.rule_id for item in rep_dirty.findings}
    assert {"ECO-003", "ECO-007", "ECO-008", "ECO-009", "ECO-014"}.issubset(rules)


def test_channel_lint_comment_clean_and_dirty() -> None:
    """Valida regras do modulo Comentario Estrategico (ECO-002, 003, 010, 013)."""
    linter = _load_channel_lint()
    clean_comment = (
        "Reduzir a latencia de atualizacao ajuda em operacoes criticas, mas o custo "
        "oculto aparece quando a regra de calculo continua presa na camada visual. "
        "Ja vi painel de 42 graficos travar por uma coluna renomeada no CSV, mesmo "
        "com 30 deles sem acesso em 90 dias. Antes de acelerar o refresh, vale "
        "validar o contrato de dados na origem e manter apenas metricas com decisao "
        "clara associada."
    )
    rep_clean = linter.lint_content(clean_comment, "comentario")
    assert rep_clean.approved is True
    assert rep_clean.error_count == 0

    dirty_comment = (
        "---\n"
        "slug: comentario-errado\n"
        "---\n\n"
        "Excelente post! Vale ressaltar que isso gera valor #Gestao."
    )
    rep_dirty = linter.lint_content(dirty_comment, "comentario")
    assert rep_dirty.approved is False
    rules = {item.rule_id for item in rep_dirty.findings}
    assert {"ECO-002", "ECO-003", "ECO-010", "ECO-013"}.issubset(rules)


def test_channel_lint_email_clean_and_dirty() -> None:
    """Valida regras do modulo E-mail Executivo (ECO-002, 011, 012)."""
    linter = _load_channel_lint()
    clean_email = (
        "Assunto: [Dados/ERP] Aprovacao para enxugamento do painel executivo\n\n"
        "Recomendo aprovar a quarentena dos 30 graficos sem acesso e versionar os "
        "12 indicadores ativos em arquivos SQL ate 30 de janeiro.\n\n"
        "Na sexta-feira passada, a mudanca de uma coluna no CSV do ERP interrompeu "
        "todo o painel executivo durante o fechamento mensal. Os logs dos ultimos "
        "90 dias confirmam que 30 dos 42 graficos nao foram consultados.\n\n"
        "Opcoes avaliadas:\n"
        "1. Corrigir apenas o mapeamento atual (1 dia, Engenharia de Dados). Mantem "
        "o acoplamento para os proximos fechamentos.\n"
        "2. Enxugar para 12 indicadores ativos com SQL versionado e checagem local "
        "(recomendada, 2 semanas, Engenharia de Dados e donos de negocio).\n\n"
        "Solicito confirmacao da opcao ate quinta-feira as 17h."
    )
    rep_clean = linter.lint_content(clean_email, "email")
    assert rep_clean.approved is True, f"Achados inesperados: {rep_clean.findings}"
    assert rep_clean.error_count == 0

    dirty_email = (
        "Ola pessoal, vamos ajustar isso pra sexta, ta bom? "
        "Aviso rapido pro time #Dados."
    )
    rep_dirty = linter.lint_content(dirty_email, "email")
    assert rep_dirty.approved is False
    rules = {item.rule_id for item in rep_dirty.findings}
    assert {"ECO-002", "ECO-011", "ECO-012"}.issubset(rules)


def test_channel_lint_rejects_invalid_channel() -> None:
    """Garante erro explicito quando um canal nao suportado e informado."""
    linter = _load_channel_lint()
    with pytest.raises(ValueError, match="Canal invalido"):
        linter.lint_content("Texto qualquer.", "podcast")
