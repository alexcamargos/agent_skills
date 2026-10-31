"""Validador de estrutura e metadados para skills de LLM."""

import re
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field


class SkillMetadata(BaseModel):
    """Metadados extraidos do frontmatter YAML de um arquivo SKILL.md.

    Attributes:
        name: Identificador unico da skill (deve coincidir com o diretorio).
        description: Descricao clara da finalidade e gatilhos de ativacao.
    """

    name: str = Field(..., min_length=2, max_length=100)
    description: str = Field(..., min_length=10)


def extract_frontmatter(file_path: Path) -> dict[str, Any]:
    """Extrai e faz o parse do bloco YAML inicial de um arquivo markdown.

    Args:
        file_path: Caminho completo para o arquivo SKILL.md.

    Returns:
        Dicionario contendo as chaves e valores presentes no frontmatter YAML.

    Raises:
        FileNotFoundError: Se o arquivo informado nao existir.
        ValueError: Se o arquivo nao contiver um frontmatter YAML delimitado.
    """
    if not file_path.exists():
        raise FileNotFoundError(f"Arquivo nao encontrado: {file_path}")

    content = file_path.read_text(encoding="utf-8")
    match = re.match(r"^---\r?\n(.*?)\r?\n---", content, re.DOTALL)
    if not match:
        raise ValueError(
            f"Arquivo {file_path.name} nao contem bloco YAML frontmatter "
            "delimitado por '---'."
        )

    yaml_block = match.group(1)
    parsed = yaml.safe_load(yaml_block)
    if not isinstance(parsed, dict):
        raise ValueError(
            f"O frontmatter do arquivo {file_path.name} deve ser um dicionario valido."
        )

    return parsed


def validate_skill_directory(skill_dir: Path) -> SkillMetadata:
    """Valida se um diretorio individual de skill segue a convencao especificada.

    Verifica se a pasta contem o arquivo SKILL.md, se o frontmatter e valido
    e se o campo 'name' coincide com o nome do diretorio.

    Args:
        skill_dir: Caminho da pasta da skill individual.

    Returns:
        Instancia de SkillMetadata validada.

    Raises:
        NotADirectoryError: Se o caminho informado nao for um diretorio.
        FileNotFoundError: Se nao houver um arquivo SKILL.md no diretorio.
        ValueError: Se os metadados forem invalidos ou o nome divergir da pasta.
    """
    if not skill_dir.is_dir():
        raise NotADirectoryError(f"Caminho nao e um diretorio: {skill_dir}")

    skill_file = skill_dir / "SKILL.md"
    if not skill_file.is_file():
        raise FileNotFoundError(
            f"Diretorio '{skill_dir.name}' nao contem o arquivo obrigatorio 'SKILL.md'."
        )

    raw_meta = extract_frontmatter(skill_file)
    metadata = SkillMetadata(**raw_meta)

    if metadata.name != skill_dir.name:
        raise ValueError(
            "Inconsistencia de nomenclatura: o campo 'name' no frontmatter "
            f"('{metadata.name}') deve corresponder exatamente ao nome do "
            f"diretorio ('{skill_dir.name}')."
        )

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
