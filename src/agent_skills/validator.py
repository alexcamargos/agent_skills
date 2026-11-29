"""Validador de estrutura, conformidade Anthropic e evals para skills de LLM."""

import json
import re
import warnings
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field, field_validator, model_validator

MAX_NAME_LENGTH = 64
MAX_DESCRIPTION_LENGTH = 1024
MAX_SKILL_BODY_LINES = 500
MAX_REFERENCE_LINES_WITHOUT_TOC = 100
TOC_SCAN_HEADER_LINES = 35
MIN_POSITIVE_EVALS = 3
MIN_NEGATIVE_EVALS = 1

RESERVED_NAME_WORDS = ("anthropic", "claude")
VALID_NAME_PATTERN = re.compile(r"^[a-z0-9-]+$")
XML_TAG_PATTERN = re.compile(r"<[^>]+>")
FILE_URI_PATTERN = re.compile(r"file:///[^\s)\"'>]+", re.IGNORECASE)
WINDOWS_PATH_PATTERN = re.compile(
    r"(?:[A-Za-z]:\\|(?:scripts|references|examples|docs|skills|\.work)\\[\w.\-/\\]+)"
)
TOC_HEADING_KEYWORDS = (
    "## contents",
    "## sumário",
    "## sumario",
    "## índice",
    "## indice",
    "## table of contents",
    "## conteúdo",
    "## conteudo",
)
TOC_ANCHOR_PATTERN = re.compile(r"^\s*[-*]\s+\[[^\]]+\]\(#", re.MULTILINE)


class SkillMetadata(BaseModel):
    """Metadados extraidos do frontmatter YAML de um arquivo SKILL.md.

    Attributes:
        name: Identificador unico da skill (ate 64 caracteres, [a-z0-9-]).
        description: Descricao da finalidade e gatilhos (ate 1.024 caracteres).
    """

    name: str = Field(..., min_length=2, max_length=MAX_NAME_LENGTH)
    description: str = Field(..., min_length=10, max_length=MAX_DESCRIPTION_LENGTH)

    @field_validator("name")
    @classmethod
    def validate_name_rules(cls, value: str) -> str:
        """Valida formato, ausencia de XML e palavras reservadas em `name`.

        Args:
            value: Nome declarado no frontmatter YAML.

        Returns:
            Nome validado.

        Raises:
            ValueError: Se o nome violar as regras oficiais da especificacao.
        """
        if XML_TAG_PATTERN.search(value):
            raise ValueError("O campo 'name' nao pode conter tags XML.")
        if not VALID_NAME_PATTERN.match(value):
            raise ValueError(
                "O campo 'name' deve conter apenas letras minusculas, "
                "numeros e hifens (^[a-z0-9-]+$)."
            )
        lowered = value.lower()
        for word in RESERVED_NAME_WORDS:
            if word in lowered:
                raise ValueError(
                    f"O campo 'name' nao pode conter a palavra reservada '{word}'."
                )
        return value

    @field_validator("description")
    @classmethod
    def validate_description_rules(cls, value: str) -> str:
        """Valida que `description` nao esta vazia nem contem tags XML.

        Args:
            value: Descricao declarada no frontmatter YAML.

        Returns:
            Descricao validada.

        Raises:
            ValueError: Se a descricao estiver em branco ou contiver tags XML.
        """
        if not value.strip():
            raise ValueError("O campo 'description' nao pode ser vazio.")
        if XML_TAG_PATTERN.search(value):
            raise ValueError("O campo 'description' nao pode conter tags XML.")
        return value


class SkillEvalCase(BaseModel):
    """Cenario comportamental individual para avaliacao de uma skill.

    Attributes:
        id: Identificador curto do cenario (ex.: 'pos-01', 'neg-01').
        should_trigger: Indica se o prompt deve acionar a skill.
        query: Prompt realista do usuario para testar ativacao e execucao.
        files: Lista opcional de arquivos de entrada relacionados ao cenario.
        expected_behavior: Criterios observaveis esperados na resposta/acao.
    """

    id: str = Field(..., min_length=2, max_length=64)
    should_trigger: bool
    query: str = Field(..., min_length=10)
    files: list[str] = Field(default_factory=list)
    expected_behavior: list[str] = Field(..., min_length=1)


class SkillEvalSuite(BaseModel):
    """Conjunto de avaliacoes comportamentais de uma skill (`evals.json`).

    Attributes:
        skill: Nome canonico da skill avaliada (deve coincidir com a pasta).
        version: Versao do esquema de avaliacao.
        cases: Lista de cenarios positivos e negativos de disparo.
    """

    skill: str = Field(..., min_length=2, max_length=MAX_NAME_LENGTH)
    version: str = Field(default="1.0")
    cases: list[SkillEvalCase] = Field(..., min_length=4)

    @model_validator(mode="after")
    def validate_case_balance(self) -> "SkillEvalSuite":
        """Garante ids unicos e minimo de 3 casos positivos e 1 negativo.

        Returns:
            Instancia validada da suite de avaliacoes.

        Raises:
            ValueError: Se houver ids duplicados ou cobertura insuficiente.
        """
        ids = [case.id for case in self.cases]
        if len(ids) != len(set(ids)):
            raise ValueError("Os cenarios em evals.json devem ter 'id' unico.")

        positives = sum(1 for case in self.cases if case.should_trigger)
        negatives = sum(1 for case in self.cases if not case.should_trigger)

        if positives < MIN_POSITIVE_EVALS:
            raise ValueError(
                f"evals.json deve conter ao menos {MIN_POSITIVE_EVALS} "
                f"casos positivos (encontrados: {positives})."
            )
        if negatives < MIN_NEGATIVE_EVALS:
            raise ValueError(
                f"evals.json deve conter ao menos {MIN_NEGATIVE_EVALS} "
                f"caso negativo de nao ativacao (encontrados: {negatives})."
            )
        return self


def _split_frontmatter_and_body(content: str, filename: str) -> tuple[str, str]:
    """Separa o bloco YAML frontmatter e o corpo Markdown de um SKILL.md.

    Args:
        content: Conteudo integral do arquivo SKILL.md.
        filename: Nome do arquivo para composicao de mensagens de erro.

    Returns:
        Tupla `(yaml_block, body_text)`.

    Raises:
        ValueError: Se o arquivo nao iniciar com frontmatter delimitado por `---`.
    """
    match = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?(.*)", content, re.DOTALL)
    if not match:
        raise ValueError(
            f"Arquivo {filename} nao contem bloco YAML frontmatter "
            "delimitado por '---'."
        )
    return match.group(1), match.group(2)


def extract_frontmatter(file_path: Path) -> dict[str, Any]:
    """Extrai e faz o parse do bloco YAML inicial de um arquivo markdown.

    Args:
        file_path: Caminho completo para o arquivo SKILL.md.

    Returns:
        Dicionario contendo as chaves e valores presentes no frontmatter YAML.

    Raises:
        FileNotFoundError: Se o arquivo informado nao existir.
        ValueError: Se o arquivo nao contiver um frontmatter YAML valido.
    """
    if not file_path.exists():
        raise FileNotFoundError(f"Arquivo nao encontrado: {file_path}")

    content = file_path.read_text(encoding="utf-8")
    yaml_block, _ = _split_frontmatter_and_body(content, file_path.name)

    try:
        parsed = yaml.safe_load(yaml_block)
    except yaml.YAMLError as err:
        raise ValueError(
            f"Erro de sintaxe YAML no frontmatter de {file_path.name}: {err}"
        ) from err

    if not isinstance(parsed, dict):
        raise ValueError(
            f"O frontmatter do arquivo {file_path.name} deve ser um dicionario valido."
        )

    return parsed


def _iter_skill_markdown_files(skill_dir: Path) -> list[Path]:
    """Lista `SKILL.md` e arquivos Markdown em `references/` e `examples/`.

    Args:
        skill_dir: Diretorio raiz da skill individual.

    Returns:
        Lista ordenada de caminhos Markdown pertencentes a skill.
    """
    md_files: list[Path] = []
    skill_file = skill_dir / "SKILL.md"
    if skill_file.is_file():
        md_files.append(skill_file)

    for subdir_name in ("references", "examples"):
        subdir = skill_dir / subdir_name
        if subdir.is_dir():
            md_files.extend(sorted(subdir.rglob("*.md")))

    return md_files


def _has_table_of_contents(lines: list[str]) -> bool:
    """Verifica se ha um sumario no cabecalho de um arquivo Markdown.

    Args:
        lines: Linhas do arquivo Markdown.

    Returns:
        True se houver cabecalho de sumario ou lista com ancoras no topo.
    """
    header = "\n".join(lines[:TOC_SCAN_HEADER_LINES]).lower()
    if any(keyword in header for keyword in TOC_HEADING_KEYWORDS):
        return True
    return bool(TOC_ANCHOR_PATTERN.search(header))


def check_skill_warnings(skill_dir: Path) -> list[str]:
    """Coleta alertas nao bloqueantes de boas praticas em uma skill.

    Atualmente verifica se arquivos em `references/` ou `examples/` com mais
    de 100 linhas incluem sumario (Table of Contents) no topo.

    Args:
        skill_dir: Diretorio individual da skill.

    Returns:
        Lista de mensagens de alerta encontradas.
    """
    alerts: list[str] = []
    for subdir_name in ("references", "examples"):
        subdir = skill_dir / subdir_name
        if not subdir.is_dir():
            continue
        for md_file in sorted(subdir.rglob("*.md")):
            lines = md_file.read_text(encoding="utf-8").splitlines()
            if len(lines) > MAX_REFERENCE_LINES_WITHOUT_TOC and not (
                _has_table_of_contents(lines)
            ):
                rel = md_file.relative_to(skill_dir).as_posix()
                alerts.append(
                    f"Skill '{skill_dir.name}': '{rel}' possui {len(lines)} linhas "
                    f"(>{MAX_REFERENCE_LINES_WITHOUT_TOC}) sem sumario no topo."
                )
    return alerts


def _validate_portability_and_size(skill_dir: Path, body: str) -> None:
    r"""Valida teto de 500 linhas do corpo e ausencia de paths nao portaveis.

    Args:
        skill_dir: Diretorio individual da skill.
        body: Corpo Markdown do `SKILL.md` sem o bloco frontmatter.

    Raises:
        ValueError: Se o corpo exceder 500 linhas ou contiver `file:///` ou
            caminhos no estilo Windows (`\\`).
    """
    body_lines = len(body.splitlines())
    if body_lines > MAX_SKILL_BODY_LINES:
        raise ValueError(
            f"O corpo de SKILL.md em '{skill_dir.name}' possui {body_lines} "
            f"linhas, excedendo o limite maximo de {MAX_SKILL_BODY_LINES} linhas."
        )

    for md_file in _iter_skill_markdown_files(skill_dir):
        text = md_file.read_text(encoding="utf-8")
        rel = md_file.relative_to(skill_dir).as_posix()

        file_uri = FILE_URI_PATTERN.search(text)
        if file_uri:
            raise ValueError(
                f"Caminho absoluto local proibido em '{skill_dir.name}/{rel}': "
                f"'{file_uri.group(0)}'. Use caminhos relativos com '/'."
            )

        win_path = WINDOWS_PATH_PATTERN.search(text)
        if win_path:
            raise ValueError(
                f"Caminho em estilo Windows proibido em '{skill_dir.name}/{rel}': "
                f"'{win_path.group(0)}'. Use barras normais ('/')."
            )


def validate_skill_evals(skill_dir: Path) -> SkillEvalSuite:
    """Valida o arquivo `evals.json` de uma skill contra o contrato canonico.

    Args:
        skill_dir: Diretorio individual da skill.

    Returns:
        Instancia de SkillEvalSuite validada.

    Raises:
        FileNotFoundError: Se `evals.json` nao existir no diretorio da skill.
        ValueError: Se o JSON for invalido ou o campo `skill` divergir da pasta.
    """
    evals_file = skill_dir / "evals.json"
    if not evals_file.is_file():
        raise FileNotFoundError(
            f"Diretorio '{skill_dir.name}' nao contem o arquivo 'evals.json'."
        )

    try:
        raw_data = json.loads(evals_file.read_text(encoding="utf-8"))
    except json.JSONDecodeError as err:
        raise ValueError(
            f"JSON invalido em '{skill_dir.name}/evals.json': {err}"
        ) from err

    suite = SkillEvalSuite(**raw_data)
    if suite.skill != skill_dir.name:
        raise ValueError(
            f"Inconsistencia em evals.json: o campo 'skill' ('{suite.skill}') "
            f"deve coincidir com o diretorio ('{skill_dir.name}')."
        )
    return suite


def validate_skill_directory(skill_dir: Path) -> SkillMetadata:
    """Valida se um diretorio individual de skill segue a especificacao.

    Verifica presenca de `SKILL.md`, regras oficiais de frontmatter, teto de
    500 linhas no corpo, ausencia de caminhos `file:///` ou estilo Windows,
    correspondencia entre `name` e diretorio, e emite alertas de sumario para
    referencias longas (>100 linhas).

    Args:
        skill_dir: Caminho da pasta da skill individual.

    Returns:
        Instancia de SkillMetadata validada.

    Raises:
        NotADirectoryError: Se o caminho informado nao for um diretorio.
        FileNotFoundError: Se nao houver um arquivo SKILL.md no diretorio.
        ValueError: Se os metadados, tamanho ou caminhos forem invalidos.
    """
    if not skill_dir.is_dir():
        raise NotADirectoryError(f"Caminho nao e um diretorio: {skill_dir}")

    skill_file = skill_dir / "SKILL.md"
    if not skill_file.is_file():
        raise FileNotFoundError(
            f"Diretorio '{skill_dir.name}' nao contem o arquivo obrigatorio 'SKILL.md'."
        )

    content = skill_file.read_text(encoding="utf-8")
    _, body = _split_frontmatter_and_body(content, skill_file.name)
    raw_meta = extract_frontmatter(skill_file)
    metadata = SkillMetadata(**raw_meta)

    if metadata.name != skill_dir.name:
        raise ValueError(
            "Inconsistencia de nomenclatura: o campo 'name' no frontmatter "
            f"('{metadata.name}') deve corresponder exatamente ao nome do "
            f"diretorio ('{skill_dir.name}')."
        )

    _validate_portability_and_size(skill_dir, body)

    for alert in check_skill_warnings(skill_dir):
        warnings.warn(alert, UserWarning, stacklevel=2)

    return metadata


def validate_skills_directory(skills_root: Path) -> dict[str, SkillMetadata]:
    """Valida a raiz plana de skills garantindo 'one directory per skill'.

    Args:
        skills_root: Caminho do diretorio raiz que contem as skills.

    Returns:
        Dicionario mapeando o nome da skill para seus metadados validados.

    Raises:
        FileNotFoundError: Se o diretorio raiz nao existir.
    """
    if not skills_root.exists():
        raise FileNotFoundError(f"Diretorio raiz nao encontrado: {skills_root}")

    valid_skills: dict[str, SkillMetadata] = {}
    for item in sorted(skills_root.iterdir()):
        if item.is_dir() and not item.name.startswith((".", "_")):
            metadata = validate_skill_directory(item)
            valid_skills[metadata.name] = metadata

    return valid_skills
