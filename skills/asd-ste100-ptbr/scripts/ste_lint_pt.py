#!/usr/bin/env python3
"""Linter deterministico para regras estruturais de Portugues Tecnico Simplificado.

Verifica apenas regras detectaveis sem dicionario proprietario. Por projeto,
nunca marca modalidade epistemica (pode, poderia, talvez, provavelmente,
teria, pode ter falhado), pois expressar incerteza faz parte do conteudo
factual do texto.

Uso:
    ste_lint_pt.py [--mode estilo|estrito] [--max-words N] ARQUIVO [ARQUIVO ...]
    echo "texto" | ste_lint_pt.py [--json]
    ste_lint_pt.py --baseline 5 ARQUIVO
    ste_lint_pt.py --disable voz-passiva --disable tempo-composto ARQUIVO
    ste_lint_pt.py --selftest

Codigo de saida 1 quando as violacoes graves ultrapassam --baseline (padrao 0).
Achados de recomendacao nunca falham a execucao. Codigo de saida 2 em erro de
uso (opcao desconhecida, valor invalido, regra desconhecida ou arquivo ilegivel).
"""

from __future__ import annotations

import argparse
import bisect
import contextlib
import html.entities
import io
import json
import os
import re
import sys
import tempfile
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

MAX_WORDS_STRICT = 22
MAX_WORDS_STYLE = 28

IRREGULAR_PARTICIPLES = (
    "feit[oa]s?|dit[oa]s?|escrit[oa]s?|abert[oa]s?|post[oa]s?|vist[oa]s?|"
    "cobert[oa]s?|entregues?|aceit[oa]s?|impress[oa]s?|pag[oa]s?|ganh[oa]s?|"
    "gast[oa]s?|eleit[oa]s?|pres[oa]s?|suspens[oa]s?|solt[oa]s?|expuls[oa]s?|"
    "extint[oa]s?|vind[oa]s?"
)
REGULAR_PARTICIPLE = r"\w+(?:ad|id|íd)[oa]s?"

# Palavras em -ado/-ido frequentemente usadas como substantivos ou adjetivos
# predicativos apos "ser" ou "ter", evitando falsos positivos comuns.
NOUN_EXCEPTIONS: frozenset[str] = frozenset(
    {
        "ácido",
        "adequada",
        "adequado",
        "apropriada",
        "apropriado",
        "cada",
        "camada",
        "cândido",
        "certificado",
        "chamada",
        "chegada",
        "complicada",
        "complicado",
        "conectada",
        "conectado",
        "configurada",
        "configurado",
        "conteúdo",
        "cuidado",
        "dado",
        "dados",
        "dedicada",
        "dedicado",
        "delicada",
        "delicado",
        "desabilitada",
        "desabilitado",
        "entrada",
        "errada",
        "errado",
        "esperada",
        "esperado",
        "estado",
        "estrada",
        "exagerada",
        "exagerado",
        "habilitada",
        "habilitado",
        "jornada",
        "lado",
        "legado",
        "líquido",
        "lúcido",
        "medida",
        "mercado",
        "nada",
        "nítido",
        "ocupada",
        "ocupado",
        "partida",
        "partido",
        "pedido",
        "privada",
        "privado",
        "rápida",
        "rápido",
        "resultado",
        "rodada",
        "ruído",
        "sabido",
        "saída",
        "sentido",
        "significado",
        "sólido",
        "tímido",
        "válida",
        "válido",
        "vida",
    }
)

MODAL_PERFECT_PREFIX = re.compile(
    r"\b(?:pode|podem|poderia|poderiam|deve|devem|deveria|deveriam)\s+$",
    re.IGNORECASE,
)

MESMO_IDENTITY_PREFIX = re.compile(
    r"\b(?:é|são|foi|foram|era|eram|ser|seja|sejam|será|serão|continua|"
    r"continuam|permanece|permanecem|fica|ficam|sempre)\s+$",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class LintRule:
    """Definicao estruturada de uma regra baseada em expressao regular.

    Attributes:
        rule_id: Identificador unico da regra em kebab-case.
        level: Severidade da regra ('grave' ou 'recomendacao').
        pattern: Expressao regular compilada para correspondencia em linha.
        message: Orientacao concisa de correcao apresentada no relatorio.
    """

    rule_id: str
    level: str
    pattern: re.Pattern[str]
    message: str


RULES: tuple[LintRule, ...] = (
    LintRule(
        rule_id="ponto-e-virgula",
        level="grave",
        pattern=re.compile(r";"),
        message=(
            "A STE proíbe o ponto e vírgula (Regra 8.1). Divida em frases separadas."
        ),
    ),
    LintRule(
        rule_id="gerundismo",
        level="grave",
        pattern=re.compile(
            r"\b(?:vou|vais|vai|vamos|vão|irei|irá|iremos|irão|ia|iam|íamos|"
            r"para)\s+estar\s+\w+ndo\b",
            re.IGNORECASE,
        ),
        message=(
            "Gerundismo. Use o futuro simples ou verbo direto "
            "(vou enviar, não vou estar enviando)."
        ),
    ),
    LintRule(
        rule_id="jargao-corporativo",
        level="grave",
        pattern=re.compile(
            r"\b(?:(?:d[aáeê]|dar|deu|dei|dando|damos|dão|darei|dará|demos)"
            r"\s+(?:um|uma)\s+(?:start|ping|up|refresh|check|reset)|"
            r"(?:fa[zç]\w*|fez|fiz\w*)\s+(?:um|o)\s+follow[- ]?up|"
            r"start(?:ar|a|am|e|em|ou|ando|ad[oa]s?|amos)|"
            r"perform(?:ar|a|am|e|em|ou|ando|amos)|"
            r"alavanc(?:ar|a|am|ou|ando|ad[oa]s?|amos)|"
            r"endereç(?:ar|a|am|ou|ando|amos)|"
            r"input(?:ar|a|am|e|em|ou|ando|ad[oa]s?|amos)|"
            r"set(?:ar|a|am|e|em|ou|ando|ad[oa]s?|amos)|"
            r"print(?:ar|a|am|e|em|ou|ando|ad[oa]s?|amos)|"
            r"viabiliz(?:ar|a|am|e|em|ou|ando|ad[oa]s?|amos)|"
            r"potencializ(?:ar|a|am|e|em|ou|ando|ad[oa]s?|amos)|"
            r"impulsion(?:ar|a|am|e|em|ou|ando|ad[oa]s?|amos)|"
            r"agreg\w*\s+valor)\b",
            re.IGNORECASE,
        ),
        message=(
            "Gíria corporativa ou estrangeirismo desnecessário. "
            "Use o verbo simples em português."
        ),
    ),
    LintRule(
        rule_id="adjetivo-de-marketing",
        level="grave",
        pattern=re.compile(
            r"\b(?:robust[oa]s?|inovador(?:a|es|as)?|revolucionári[oa]s?|"
            r"disruptiv[oa]s?|poderos[oa]s?|incríve(?:l|is)|de ponta|"
            r"de última geração|sem esforço|sem complicaç(?:ão|ões)|"
            r"perfeitamente integrad[oa]s?|integração perfeita|"
            r"ultrarrápid[oa]s?|líder de mercado|best-in-class|"
            r"game[- ]changer|state-of-the-art|world-class)\b",
            re.IGNORECASE,
        ),
        message=(
            "Adjetivo de marketing. Exclua ou troque pela medida que "
            "justifica a afirmação."
        ),
    ),
    LintRule(
        rule_id="verbo-suporte",
        level="grave",
        pattern=re.compile(
            r"\b(?:(?:realiz|efetu|conduz|promov|proced|execut|providenci)\w*|"
            r"fa[zç]\w*|fez|fiz\w*|feit[oa]s?)\s+(?:a|à|o|ao|uma|um|as|os|às|aos)\s+"
            r"\w+(?:ção|ções|são|sões|mento|mentos|ância|ências?|agem|agens|"
            r"ise|ises)\b|"
            r"\b(?:d[aáeê]|dar|deu|dei|dando|damos|dão)\s+"
            r"(?:início|continuidade|andamento)\b|"
            r"\b(?:tomar|toma|tomou|tome|tomam|tomando)\s+(?:uma\s+)?decisão\b|"
            r"\b(?:ter|tem|têm|teve|tiver|tenha)\s+(?:acesso|conhecimento)\b",
            re.IGNORECASE,
        ),
        message=(
            "Ação congelada em substantivo com verbo-suporte. "
            "Use o verbo direto (analise, não realize a análise)."
        ),
    ),
    LintRule(
        rule_id="introducao-vazia",
        level="grave",
        pattern=re.compile(
            r"(?:^|[.!?]\s+)(?:ótima pergunta|excelente pergunta|boa pergunta|"
            r"claro!|com certeza!|sem problemas!|vamos lá:|"
            r"vou te explicar\b|posso te ajudar com isso\b)",
            re.IGNORECASE,
        ),
        message="Introdução vazia de IA. Comece diretamente pela resposta.",
    ),
    LintRule(
        rule_id="oferta-generica",
        level="grave",
        pattern=re.compile(
            r"\b(?:se precisar de mais alguma coisa|"
            r"se quiser,?\s+posso ajudar com mais|"
            r"se tiver mais alguma dúvida|"
            r"qualquer dúvida,?\s+é só (?:falar|avisar|chamar)|"
            r"fico à disposição|estou à disposição|espero ter ajudado)\b",
            re.IGNORECASE,
        ),
        message=(
            "Oferta genérica no encerramento. Remova ou proponha um próximo "
            "passo concreto."
        ),
    ),
    LintRule(
        rule_id="rodeio-vazio",
        level="grave",
        pattern=re.compile(
            r"\b(?:é importante (?:ressaltar|notar|destacar|salientar|"
            r"observar|mencionar) que|"
            r"vale (?:ressaltar|notar|destacar|salientar|a pena mencionar|"
            r"a pena notar) que|"
            r"é fundamental (?:ressaltar|notar|destacar) que|"
            r"torna-se mister|cumpre observar que)\b",
            re.IGNORECASE,
        ),
        message="Rodeio vazio sem conteúdo factual. Afirme a ideia diretamente.",
    ),
    LintRule(
        rule_id="cliche-ia",
        level="recomendacao",
        pattern=re.compile(
            r"\b(?:divisor de águas|farol de inovação|no cenário atual|"
            r"no mundo atual|nos dias de hoje|em última análise|"
            r"mergulhar a fundo|"
            r"não se trata apenas de\b.{1,80}\bmas sim)\b",
            re.IGNORECASE,
        ),
        message="Clichê típico de geração por IA. Substitua por fato direto.",
    ),
    LintRule(
        rule_id="voz-passiva",
        level="recomendacao",
        pattern=re.compile(
            r"\b(?:é|são|foi|foram|será|serão|seria|seriam|era|eram|fosse|"
            r"fossem|for|forem|sendo|sido|ser)\s+(?:"
            + REGULAR_PARTICIPLE
            + r"|"
            + IRREGULAR_PARTICIPLES
            + r")\b",
            re.IGNORECASE,
        ),
        message=(
            "Possível voz passiva. Nomeie quem age e use a voz ativa, "
            "a menos que o agente seja desconhecido ou irrelevante."
        ),
    ),
    LintRule(
        rule_id="tempo-composto",
        level="recomendacao",
        # "teria" fica de fora: futuro do preterito de distanciamento e modalidade.
        pattern=re.compile(
            r"\b(?:tem|têm|tens|tenho|temos|tinha|tinhas|tinham|tínhamos|"
            r"havia|haviam|havíamos|terá|terão|teremos|tiver|tiverem|"
            r"tivesse|tivessem)\s+(?:sido\s+)?(?:\w+(?:ado|ido|ído)|"
            r"feito|dito|escrito|aberto|posto|visto|coberto|entregue|aceito|"
            r"impresso|pago|ganho|gasto|eleito|preso|suspenso|vindo)\b",
            re.IGNORECASE,
        ),
        message=(
            "Tempo composto. 'Tem feito' indica ação repetida, não concluída. "
            "Use o pretérito perfeito simples, salvo se a repetição for o ponto."
        ),
    ),
    LintRule(
        rule_id="o-mesmo-pronome",
        level="recomendacao",
        pattern=re.compile(
            r"\b(?:o|a|os|as|do|da|dos|das|no|na|nos|nas|ao|à|aos|às|pelo|"
            r"pela|pelos|pelas)\s+mesm[oa]s?(?=\s*(?:[.,;:!?)]|$)|\s+(?:é|são|"
            r"foi|foram|deve|devem|pode|podem|está|estão|será|serão|precisa|"
            r"precisam|tem|têm)\b)",
            re.IGNORECASE,
        ),
        message="'O mesmo' usado como pronome. Repita o substantivo ou use ele/ela.",
    ),
)

_AR = (
    r"(?:ar|o|a|as|amos|am|e|es|em|emos|ei|ou|aram|ava|avam|ando|ad[oa]s?|"
    r"arei|ará|arão|aremos|aria|ariam|asse|assem|arem|ação|ações)"
)
_ER = (
    r"(?:er|o|e|es|em|emos|i|eu|eram|ia|iam|endo|id[oa]s?|erei|erá|erão|"
    r"eremos|eria|eriam|esse|essem|erem|a|am|as|amos)"
)
_IR = (
    r"(?:ir|o|e|es|em|imos|i|iu|iram|ia|iam|indo|id[oa]s?|íd[oa]s?|irei|irá|"
    r"irão|iremos|iria|iriam|isse|issem|irem|a|am|as|amos)"
)
_SUBJ_QU = r"(?:e|es|em|ei|emos)"

SYNONYM_PATTERNS: dict[str, str] = {
    "verificar": r"verific" + _AR + r"|verifiqu" + _SUBJ_QU,
    "conferir": r"confer" + _IR + r"|confir(?:o|a|as|am|amos)",
    "checar": r"chec" + _AR + r"|chequ" + _SUBJ_QU,
    "confirmar": r"confirm" + _AR,
    "validar": r"valid" + _AR,
    "excluir": r"exclu" + _IR,
    "remover": r"remov" + _ER,
    "apagar": r"apag" + _AR + r"|apagu" + _SUBJ_QU,
    "deletar": r"delet" + _AR,
    "iniciar": r"inici" + _AR,
    "começar": r"começ" + _AR + r"|comec" + _SUBJ_QU,
    "parar": r"par(?:ar|e|em|ou|aram|ando|ad[oa]s?|ará|arão|aria|asse|amos)",
    "interromper": r"interromp" + _ER,
    "encerrar": r"encerr" + _AR,
    "mostrar": r"mostr" + _AR,
    "exibir": r"exib" + _IR,
    "usar": r"us" + _AR,
    "utilizar": r"utiliz" + _AR,
    "empregar": r"empreg" + _AR + r"|empregu" + _SUBJ_QU,
    "corrigir": r"corrig" + _IR + r"|corrij(?:o|a|as|am|amos)",
    "consertar": r"consert" + _AR,
    "reparar": r"repar" + _AR,
    "enviar": r"envi" + _AR,
    "mandar": r"mand" + _AR,
    "transmitir": r"transmit" + _IR,
    "obter": (
        r"obt(?:er|enho|ém|êm|emos|ive|eve|iveram|inha|inham|endo|id[oa]s?|"
        r"erá|erão|eria|ivesse|iver|iverem|enha|enham)"
    ),
    "buscar": r"busc" + _AR + r"|busqu" + _SUBJ_QU,
    "recuperar": r"recuper" + _AR,
    "alterar": r"alter" + _AR,
    "mudar": r"mud" + _AR,
    "modificar": r"modific" + _AR + r"|modifiqu" + _SUBJ_QU,
}

SYNONYM_GROUPS: tuple[tuple[str, ...], ...] = (
    ("verificar", "conferir", "checar", "confirmar", "validar"),
    ("excluir", "remover", "apagar", "deletar"),
    ("iniciar", "começar"),
    ("parar", "interromper", "encerrar"),
    ("mostrar", "exibir"),
    ("usar", "utilizar", "empregar"),
    ("corrigir", "consertar", "reparar"),
    ("enviar", "mandar", "transmitir"),
    ("obter", "buscar", "recuperar"),
    ("alterar", "mudar", "modificar"),
)

_SYNONYM_REGEXES: dict[str, re.Pattern[str]] = {
    base: re.compile(r"\b(?:" + pattern + r")\b", re.IGNORECASE)
    for base, pattern in SYNONYM_PATTERNS.items()
}

CODE_FENCE_OPEN = re.compile(r"^\s*(`{3,}|~{3,})")
BACKTICK_RUN = re.compile(r"`+")
INLINE_CODE = re.compile(r"`[^`]*`")
CHAR_REF = re.compile(
    r"&(?:([A-Za-z][A-Za-z0-9]{1,31})|#([0-9]{1,7})|#[xX]([0-9A-Fa-f]{1,6}));"
)
AUTOLINK = re.compile(r"<[A-Za-z][A-Za-z0-9+.-]{1,31}:[^<>\s]*>")
RAW_URL = re.compile(r"\bhttps?://[^\s<>)\]]+", re.IGNORECASE)
INLINE_LINK_DEST = re.compile(r"\]\(([^)\r\n]+)\)")
FILE_NAME = re.compile(
    r"(?<![\w./\\:-])[\w./\\:-]*[\w-]\.(?:py|md|ps1|sh|json|ya?ml|txt|"
    r"html?|js|ts|css|r|qmd|docx|pptx|xlsx|pdf|png|svg|csv)\b",
    re.IGNORECASE,
)
LIST_ITEM_START = re.compile(
    r"^(?P<indent> {0,3})(?P<marker>[-*+]|[0-9]+[.)])(?P<gap> +)(?P<body>.*)$"
)
CONJUNCTION_END = re.compile(r"\b(?:e|ou)\s*$", re.IGNORECASE)
TABLE_SEPARATOR_CELL = re.compile(r"^:?-{3,}:?$")
STANDALONE_LINE = re.compile(r"^ {0,3}(?:#|<|(?:[-*_=] *){3,}$)")
BLOCKQUOTE_PREFIX = re.compile(r"^ {0,3}(?:> ?)+")
GITHUB_ALERT = re.compile(
    r"^\s*\[!(?:note|tip|important|warning|caution)\]\s*$", re.IGNORECASE
)
ANY_LIST_ITEM = re.compile(r"^\s*(?:[-*+]|[0-9]+[.)])(?:\s|$)")
LIST_PREFIX = re.compile(r"^\s*(?:[-*+]|[0-9]+[.)])\s+")
WORD_CHAR = re.compile(r"[^\W_]")
SENTENCE_END = re.compile(r"[.!?][\"'”’)\]*_]*$")
OPENERS = "\"'“‘([*_"

ABBREVIATIONS: frozenset[str] = frozenset(
    {
        "aprox.",
        "art.",
        "av.",
        "cap.",
        "cf.",
        "dr.",
        "dra.",
        "ed.",
        "eng.",
        "etc.",
        "ex.",
        "fig.",
        "ltda.",
        "máx.",
        "mín.",
        "n.",
        "nº.",
        "num.",
        "obs.",
        "p.",
        "p.ex.",
        "pag.",
        "pág.",
        "prof.",
        "profa.",
        "ref.",
        "sr.",
        "sra.",
        "srs.",
        "tel.",
        "vol.",
        "vs.",
    }
)
DOTTED_ABBREVIATION = re.compile(r"(?:[a-z]\.){2,}", re.IGNORECASE)

RULE_IDS: frozenset[str] = frozenset(
    {rule.rule_id for rule in RULES}
    | {"frase-longa", "rotacao-de-sinonimos", "conjuncao-solta"}
)


def _count_words(text: str) -> int:
    """Conta tokens separados por espaco que contem ao menos uma letra ou digito.

    Pontuacao isolada (como travessao espacado ou virgula apos codigo mascarado)
    nao e contada como palavra.

    Args:
        text: Trecho de prosa ja mascarado para codigo e links.

    Returns:
        Quantidade de palavras validas no trecho.
    """
    return sum(1 for token in text.split() if WORD_CHAR.search(token))


def _char_ref_is_markup(match: re.Match[str]) -> bool:
    """Indica se uma referencia de caractere HTML representa marcacao nao prosa.

    Referencias que renderizam ponto e virgula sao mantidas visiveis para a regra
    de pontuacao.

    Args:
        match: Correspondencia de ``CHAR_REF``.

    Returns:
        ``True`` se a referencia deve ser mascarada como marcacao HTML.
    """
    name, decimal, hexadecimal = match.groups()
    if name is not None:
        return f"{name};" in html.entities.html5 and name != "semi"
    value = int(decimal) if decimal is not None else int(hexadecimal, 16)
    return value != ord(";")


def _mask_code_spans(line: str, open_run: int) -> tuple[str, int]:
    """Mascara spans de codigo inline preservando comprimento e colunas.

    Suporta delimitadores com multiplos backticks e spans abertos na linha
    anterior.

    Args:
        line: Linha de texto Markdown original.
        open_run: Comprimento do delimitador de backticks ainda aberto, ou 0.

    Returns:
        Tupla ``(linha_mascarada, open_run_restante)``.
    """
    masked = list(line)
    start: int | None = 0 if open_run else None
    runs = list(BACKTICK_RUN.finditer(line))
    for run in runs:
        run_len = len(run.group(0))
        if start is not None:
            if run_len == open_run:
                masked[start : run.end()] = [" "] * (run.end() - start)
                start = None
                open_run = 0
            continue
        start = run.start()
        open_run = run_len
    if start is not None:
        masked[start:] = [" "] * (len(line) - start)
    return "".join(masked), open_run


def _mask_non_prose(text: str) -> str:
    """Mascara destinos de links, URLs, entidades HTML e nomes de arquivo.

    Substitui destinos e marcacoes por espacos ou sublinhados mantendo o numero
    exato de caracteres para preservar colunas dos apontamentos.

    Args:
        text: Linha ja com spans de codigo inline mascarados.

    Returns:
        Texto com elementos nao prosa mascarados.
    """
    chars = list(text)

    def _fill_range(begin: int, end: int, fill_char: str = "_") -> None:
        for idx in range(begin, end):
            if not chars[idx].isspace():
                chars[idx] = fill_char

    for match in INLINE_LINK_DEST.finditer(text):
        _fill_range(match.start(1), match.end(1), "_")

    for match in AUTOLINK.finditer(text):
        _fill_range(match.start(), match.end(), "_")

    for match in RAW_URL.finditer(text):
        _fill_range(match.start(), match.end(), "_")

    for match in CHAR_REF.finditer(text):
        if _char_ref_is_markup(match):
            _fill_range(match.start(), match.end(), "_")

    for match in FILE_NAME.finditer(text):
        _fill_range(match.start(), match.end(), "_")

    return "".join(chars)


def _fence_step(
    open_fence: tuple[str, int] | None, line: str
) -> tuple[bool, tuple[str, int] | None]:
    """Atualiza o estado de bloco de codigo cercado para a linha informada.

    Args:
        open_fence: Tupla ``(caractere, comprimento)`` do bloco aberto ou ``None``.
        line: Linha atual do documento Markdown.

    Returns:
        Tupla ``(eh_delimitador, novo_estado_open_fence)``.
    """
    stripped = line.strip()
    match = CODE_FENCE_OPEN.match(stripped)
    if not match:
        return False, open_fence
    marker = match.group(1)
    char, length = marker[0], len(marker)
    if open_fence is None:
        return True, (char, length)
    open_char, open_len = open_fence
    if char == open_char and length >= open_len and not stripped[length:].strip():
        return True, None
    return False, open_fence


def _sentence_starts(text: str) -> list[int]:
    """Retorna o deslocamento inicial de cada frase em um bloco de prosa.

    Args:
        text: Bloco de texto continuo com linhas unidas por espaco.

    Returns:
        Lista ordenada de indices de inicio de frase em ``text``.
    """
    words = list(re.finditer(r"\S+", text))
    if not words:
        return [0]
    starts = [words[0].start()]
    for word, next_word in zip(words, words[1:]):
        end = SENTENCE_END.search(word.group(0))
        if not end:
            continue
        core = word.group(0)[: end.start() + 1].lstrip(OPENERS)
        if core.lower() in ABBREVIATIONS:
            continue
        if (
            DOTTED_ABBREVIATION.fullmatch(core)
            and not next_word.group(0).lstrip(OPENERS)[:1].isupper()
        ):
            continue
        starts.append(next_word.start())
    return starts


def _long_sentence_findings(
    pieces: list[tuple[int, int, str]],
    filename: str,
    max_words: int,
) -> list[dict[str, Any]]:
    """Identifica frases que excedem o teto de palavras em um bloco de prosa.

    Args:
        pieces: Sequencia de tuplas ``(lineno, source_column, text)``.
        filename: Nome do arquivo ou ``<stdin>`` para compor os achados.
        max_words: Limite maximo de palavras permitido por frase.

    Returns:
        Lista de dicionarios de violacao para a regra ``frase-longa``.
    """
    if not pieces:
        return []
    offsets: list[int] = []
    position = 0
    for _, _, text in pieces:
        offsets.append(position)
        position += len(text) + 1
    joined = " ".join(text for _, _, text in pieces)
    findings: list[dict[str, Any]] = []
    starts = _sentence_starts(joined)
    for start, end in zip(starts, starts[1:] + [len(joined)]):
        word_count = _count_words(joined[start:end])
        if word_count <= max_words:
            continue
        index = bisect.bisect_right(offsets, start) - 1
        offset = offsets[index]
        lineno, source_column, _ = pieces[index]
        findings.append(
            {
                "file": filename,
                "line": lineno,
                "col": source_column + start - offset + 1,
                "rule": "frase-longa",
                "level": "grave",
                "match": f"{word_count} palavras",
                "message": (
                    f"A frase tem {word_count} palavras (limite {max_words}). "
                    "Divida a frase."
                ),
            }
        )
    return findings


def _leading_spaces(line: str) -> int:
    """Conta espacos a esquerda na linha.

    Args:
        line: Linha de texto bruto.

    Returns:
        Numero de espacos iniciais.
    """
    return len(line) - len(line.lstrip(" "))


def _is_list_continuation(line: str, content_indent: int) -> bool:
    """Verifica se uma linha continua o item de lista ativo.

    Args:
        line: Linha candidata a continuacao.
        content_indent: Coluna de recuo do conteudo do item aberto.

    Returns:
        ``True`` quando a linha pertence ao item de lista corrente.
    """
    if not line.strip():
        return True
    if LIST_ITEM_START.match(line):
        return False
    return _leading_spaces(line) >= content_indent


def _split_table_row(line: str) -> list[tuple[str, int]] | None:
    """Extrai celulas e colunas iniciais de uma linha de tabela Markdown.

    Args:
        line: Linha do documento Markdown.

    Returns:
        Lista de tuplas ``(texto_celula, coluna_zero_based)`` ou ``None``.
    """
    left = len(line) - len(line.lstrip())
    right = len(line.rstrip())
    content = line[left:right]
    if "|" not in content:
        return None
    if content.startswith("|"):
        content = content[1:]
        left += 1
    if content.endswith("|"):
        content = content[:-1]
    raw_cells = re.split(r"(?<!\\)\|", content)
    if len(raw_cells) < 2:
        return None

    cells: list[tuple[str, int]] = []
    column = left
    for raw_cell in raw_cells:
        leading = len(raw_cell) - len(raw_cell.lstrip())
        cells.append((raw_cell.strip(), column + leading))
        column += len(raw_cell) + 1
    return cells


def _markdown_table_cells(lines: list[str]) -> dict[int, list[tuple[str, int]]]:
    """Mapeia indices de linha de tabelas Markdown para suas celulas de prosa.

    Args:
        lines: Todas as linhas do documento.

    Returns:
        Dicionario ``indice_linha -> lista_de_celulas``.
    """
    table_cells: dict[int, list[tuple[str, int]]] = {}
    index = 1
    while index < len(lines):
        separator = _split_table_row(lines[index])
        header = _split_table_row(lines[index - 1])
        if (
            not separator
            or not header
            or len(separator) != len(header)
            or not all(
                TABLE_SEPARATOR_CELL.fullmatch(cell) for cell, _ in separator
            )
        ):
            index += 1
            continue

        table_cells[index - 1] = header
        table_cells[index] = []
        index += 1
        while index < len(lines):
            row = _split_table_row(lines[index])
            if not row or len(row) != len(separator):
                break
            table_cells[index] = row
            index += 1
    return table_cells


def _dangling_conjunction_findings(text: str, filename: str) -> list[dict[str, Any]]:
    """Detecta itens de lista Markdown encerrados por conjuncao solta ('e'/'ou').

    Args:
        text: Conteudo completo do documento.
        filename: Identificador de origem para o relatorio.

    Returns:
        Lista de violacoes para a regra ``conjuncao-solta``.
    """
    lines = text.splitlines()
    findings: list[dict[str, Any]] = []
    open_fence: tuple[str, int] | None = None
    index = 0
    while index < len(lines):
        line = lines[index]
        is_delim, open_fence = _fence_step(open_fence, line)
        if is_delim or open_fence is not None:
            index += 1
            continue
        start = LIST_ITEM_START.match(line)
        if not start:
            index += 1
            continue

        content_indent = (
            len(start.group("indent"))
            + len(start.group("marker"))
            + len(start.group("gap"))
        )
        item_lines = [(index, start.group("body"))]
        next_index = index + 1
        item_fence: tuple[str, int] | None = None
        while next_index < len(lines):
            candidate = lines[next_index]
            is_item_delim, item_fence = _fence_step(item_fence, candidate)
            if is_item_delim or item_fence is not None:
                next_index += 1
                continue
            if not _is_list_continuation(candidate, content_indent):
                break
            item_lines.append((next_index, candidate))
            next_index += 1

        meaningful: list[tuple[int, str]] = []
        for line_index, item_line in item_lines:
            cleaned = INLINE_CODE.sub(" CODE ", item_line).strip()
            if cleaned:
                meaningful.append((line_index, cleaned))

        end_line_index: int | None = None
        end_line = ""
        conjunction: re.Match[str] | None = None
        if meaningful:
            end_line_index, end_line = meaningful[-1]
            conjunction = CONJUNCTION_END.search(end_line)

        if conjunction is not None and end_line_index is not None:
            if end_line_index == index:
                finding_line = index + 1
                finding_col = start.start("marker") + 1
            else:
                raw_end_line = next(
                    raw
                    for line_idx, raw in item_lines
                    if line_idx == end_line_index
                )
                masked_end_line = INLINE_CODE.sub(
                    lambda match: " " * len(match.group(0)), raw_end_line
                )
                raw_conjunction = CONJUNCTION_END.search(masked_end_line)
                finding_line = end_line_index + 1
                finding_col = raw_conjunction.start() + 1 if raw_conjunction else 1
            findings.append(
                {
                    "file": filename,
                    "line": finding_line,
                    "col": finding_col,
                    "rule": "conjuncao-solta",
                    "level": "grave",
                    "match": end_line,
                    "message": (
                        "Item de lista termina com conjunção (e/ou). "
                        "Complete o item ou junte o item com o próximo."
                    ),
                }
            )
        index = next_index
    return findings


def _strip_list_marker(text: str) -> tuple[str, int]:
    """Remove o marcador inicial de item de lista para nao contar como palavra.

    Args:
        text: Trecho de texto sem prefixo de citacao.

    Returns:
        Tupla ``(texto_sem_marcador, deslocamento_de_coluna)``.
    """
    match = LIST_PREFIX.match(text)
    if not match:
        return text, 0
    return text[match.end() :], match.end()


def lint(
    text: str,
    filename: str = "<stdin>",
    mode: str = "estilo",
    max_words: int | None = None,
) -> tuple[list[dict[str, Any]], int]:
    """Executa todas as verificacoes estruturais e lexicais configuradas.

    Args:
        text: Texto Markdown ou prosa simples a auditar.
        filename: Nome de arquivo exibido nos apontamentos.
        mode: Modo de operacao ('estilo' ou 'estrito').
        max_words: Limite explicito de palavras por frase; se omitido, usa 22
            no modo 'estrito' e 28 no modo 'estilo'.

    Returns:
        Tupla ``(lista_de_achados_ordenada, total_de_palavras)``.

    Raises:
        ValueError: Se ``mode`` nao for 'estilo' nem 'estrito' ou se
            ``max_words`` for menor que 1.
    """
    if mode not in ("estilo", "estrito"):
        raise ValueError(f"Modo inválido: {mode!r}. Use 'estilo' ou 'estrito'.")

    effective_max = (
        max_words
        if max_words is not None
        else (MAX_WORDS_STRICT if mode == "estrito" else MAX_WORDS_STYLE)
    )
    if effective_max < 1:
        raise ValueError(
            f"O limite de palavras deve ser positivo; recebido {effective_max}."
        )

    findings: list[dict[str, Any]] = []
    words_total = 0
    open_fence: tuple[str, int] | None = None
    in_html_comment = False
    open_code_run = 0
    lines = text.splitlines()
    table_cells = _markdown_table_cells(lines)
    seen_synonyms: dict[tuple[int, str], tuple[int, int, str]] = {}
    block: list[tuple[int, int, str]] = []
    in_quote = False

    def flush() -> None:
        findings.extend(_long_sentence_findings(block, filename, effective_max))
        block.clear()

    for lineno, raw_line in enumerate(lines, start=1):
        is_delim, open_fence = _fence_step(open_fence, raw_line)
        if is_delim:
            flush()
            open_code_run = 0
            continue
        if open_fence is not None:
            continue

        stripped = raw_line.strip()
        if in_html_comment:
            if "-->" in stripped:
                in_html_comment = False
            continue
        if stripped.startswith("<!--"):
            flush()
            if "-->" not in stripped:
                in_html_comment = True
            continue

        segments = table_cells.get(lineno - 1, [(raw_line, 0)])
        is_table = (lineno - 1) in table_cells
        quote = BLOCKQUOTE_PREFIX.match(raw_line)
        is_quote = bool(quote)
        content = raw_line[quote.end() :] if quote else raw_line

        if is_quote and GITHUB_ALERT.match(content):
            flush()
            continue

        standalone = STANDALONE_LINE.match(content)
        is_list_item = bool(ANY_LIST_ITEM.match(content))
        if (
            is_table
            or not content.strip()
            or standalone
            or is_list_item
            or is_quote != in_quote
        ):
            flush()
            if not content.strip():
                open_code_run = 0
        in_quote = is_quote

        for segment, source_column in segments:
            masked_code, open_code_run = _mask_code_spans(
                segment, 0 if is_table else open_code_run
            )
            line = _mask_non_prose(masked_code)
            skip = quote.end() if quote and not is_table else 0
            prose_part = line[skip:]
            list_offset = 0
            if not is_table and is_list_item:
                prose_part, list_offset = _strip_list_marker(prose_part)
            words_total += _count_words(prose_part)

            for rule in RULES:
                for match in rule.pattern.finditer(line):
                    if rule.rule_id == "tempo-composto" and (
                        MODAL_PERFECT_PREFIX.search(line[: match.start()])
                    ):
                        continue
                    if (
                        rule.rule_id in ("voz-passiva", "tempo-composto")
                        and match.group(0).split()[-1].lower() in NOUN_EXCEPTIONS
                    ):
                        continue
                    if rule.rule_id == "o-mesmo-pronome" and (
                        MESMO_IDENTITY_PREFIX.search(line[: match.start()])
                    ):
                        continue
                    findings.append(
                        {
                            "file": filename,
                            "line": lineno,
                            "col": source_column + match.start() + 1,
                            "rule": rule.rule_id,
                            "level": rule.level,
                            "match": match.group(0).strip(),
                            "message": rule.message,
                        }
                    )

            for group_idx, group in enumerate(SYNONYM_GROUPS):
                for base in group:
                    if (group_idx, base) in seen_synonyms:
                        continue
                    match = _SYNONYM_REGEXES[base].search(line)
                    if match:
                        seen_synonyms[(group_idx, base)] = (
                            lineno,
                            source_column + match.start() + 1,
                            match.group(0),
                        )

            if prose_part.strip():
                block.append((lineno, source_column + skip + list_offset, prose_part))
            if is_table:
                flush()
        if standalone:
            flush()
    flush()

    synonym_level = "grave" if mode == "estrito" else "recomendacao"
    for group_idx, group in enumerate(SYNONYM_GROUPS):
        present = [
            (seen_synonyms[(group_idx, base)], base)
            for base in group
            if (group_idx, base) in seen_synonyms
        ]
        if len(present) > 1:
            present.sort()
            first_base = present[0][1]
            for (lineno, col, matched_text), base in present[1:]:
                findings.append(
                    {
                        "file": filename,
                        "line": lineno,
                        "col": col,
                        "rule": "rotacao-de-sinonimos",
                        "level": synonym_level,
                        "match": matched_text,
                        "message": (
                            f"'{base}' e '{first_base}' nomeiam a mesma ação. "
                            "Escolha um verbo e use sempre esse verbo."
                        ),
                    }
                )

    findings.extend(_dangling_conjunction_findings(text, filename))
    findings.sort(key=lambda item: (item["line"], item["col"]))
    return findings, words_total


def report(
    findings: list[dict[str, Any]],
    words_total: int,
    as_json: bool,
    hard_count: int,
    baseline: int,
    mode: str,
    max_words: int,
) -> None:
    """Imprime o relatorio de auditoria em texto simples ou JSON estruturado.

    Args:
        findings: Lista final de violacoes filtradas.
        words_total: Total de palavras contabilizadas no documento.
        as_json: Se ``True``, serializa a saida em JSON.
        hard_count: Total de violacoes com nivel 'grave'.
        baseline: Limite maximo tolerado de violacoes graves.
        mode: Modo aplicado ('estilo' ou 'estrito').
        max_words: Limite de palavras por frase utilizado.
    """
    rate = round(len(findings) * 100 / words_total, 1) if words_total else 0.0
    if as_json:
        payload = {
            "violations": findings,
            "count": len(findings),
            "hard_count": hard_count,
            "baseline": baseline,
            "mode": mode,
            "max_words": max_words,
            "words": words_total,
            "per_100_words": rate,
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return

    for item in findings:
        print(
            f"{item['file']}:{item['line']}:{item['col']} "
            f"{item['rule']} ({item['level']}): {item['message']} [{item['match']}]"
        )
    print(
        f"\n{len(findings)} violações ({hard_count} graves, baseline {baseline}, "
        f"modo {mode}, limite {max_words} palavras), "
        f"{words_total} palavras, {rate} por 100 palavras"
    )
    print(
        "Modalidade epistêmica (pode, talvez, provavelmente, teria) nunca é "
        "marcada: incerteza faz parte do conteúdo."
    )


def _rule_list(value: str) -> set[str]:
    """Valida e converte lista separada por virgulas de IDs de regras.

    Args:
        value: String de entrada passada via ``--disable``.

    Returns:
        Conjunto de identificadores de regras validos.

    Raises:
        argparse.ArgumentTypeError: Se alguma regra informada nao existir.
    """
    rules = {rule.strip() for rule in value.split(",") if rule.strip()}
    unknown = rules - RULE_IDS
    if unknown:
        raise argparse.ArgumentTypeError(
            f"regra(s) desconhecida(s): {', '.join(sorted(unknown))}. "
            f"Regras conhecidas: {', '.join(sorted(RULE_IDS))}"
        )
    return rules


def _non_negative_int(value: str) -> int:
    """Valida um inteiro nao negativo para a flag ``--baseline``.

    Args:
        value: Valor textual recebido pela linha de comando.

    Returns:
        Inteiro nao negativo validado.

    Raises:
        argparse.ArgumentTypeError: Se o valor for negativo ou nao numerico.
    """
    try:
        number = int(value)
    except ValueError:
        number = -1
    if number < 0:
        raise argparse.ArgumentTypeError(
            f"esperado um inteiro não negativo, recebido {value!r}"
        )
    return number


def _positive_int(value: str) -> int:
    """Valida um inteiro positivo para a flag ``--max-words``.

    Args:
        value: Valor textual recebido pela linha de comando.

    Returns:
        Inteiro maior ou igual a 1.

    Raises:
        argparse.ArgumentTypeError: Se o valor for menor que 1 ou invalido.
    """
    try:
        number = int(value)
    except ValueError:
        number = 0
    if number < 1:
        raise argparse.ArgumentTypeError(
            f"esperado um inteiro positivo, recebido {value!r}"
        )
    return number


def selftest() -> None:
    """Executa verificacoes rapidas embutidas para validacao autonoma do CLI."""
    sample = (
        "Ótima pergunta! É importante ressaltar que o painel é removido; "
        "vou estar enviando o job robusto. Realize a análise e dê um start. "
        "O job tem falhado. Salve o mesmo. Fico à disposição."
    )
    rules = {item["rule"] for item in lint(sample, mode="estrito")[0]}
    expected_rules = {
        "introducao-vazia",
        "rodeio-vazio",
        "voz-passiva",
        "ponto-e-virgula",
        "gerundismo",
        "adjetivo-de-marketing",
        "verbo-suporte",
        "jargao-corporativo",
        "tempo-composto",
        "o-mesmo-pronome",
        "oferta-generica",
    }
    missing = expected_rules - rules
    if missing:
        raise AssertionError(f"Regras não detectadas no selftest: {sorted(missing)}")

    modal_text = (
        "A requisição pode ter falhado. Talvez seja um timeout. "
        "O disco deve ter enchido. O servidor teria falhado. "
        "O servidor pode estar reiniciando. Provavelmente o job terminou."
    )
    modal_findings, _ = lint(modal_text, mode="estrito")
    if modal_findings:
        raise AssertionError(f"Modalidade marcada indevidamente: {modal_findings}")

    with tempfile.TemporaryDirectory() as tmpdir:
        path = os.path.join(tmpdir, "ok.md")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("Linha curta e clara.\n")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = main([path, "--json", "--mode", "estrito"])
        if code != 0 or json.loads(buf.getvalue())["words"] != 4:
            raise AssertionError(f"Falha no smoke test CLI: {buf.getvalue()}")

    print("selftest OK")


def main(argv: Sequence[str]) -> int:
    """Ponto de entrada da interface de linha de comando do linter.

    Args:
        argv: Lista de argumentos de linha de comando (sem o nome do programa).

    Returns:
        Codigo de saida do processo (0 se aprovado, 1 se exceder baseline).
    """
    parser = argparse.ArgumentParser(
        prog="ste_lint_pt.py",
        allow_abbrev=False,
        description=(
            "Linter determinístico para regras de Português Técnico Simplificado "
            "(ASD-STE100 PT-BR). Lê o stdin quando nenhum ARQUIVO é informado."
        ),
    )
    parser.add_argument("paths", nargs="*", metavar="ARQUIVO")
    parser.add_argument(
        "--mode",
        choices=("estilo", "estrito"),
        default="estilo",
        help=(
            "modo de validação: 'estilo' (limite 28 palavras, padrão) ou "
            "'estrito' (limite 22 palavras e rotação de sinônimos grave)"
        ),
    )
    parser.add_argument(
        "--max-words",
        type=_positive_int,
        default=None,
        metavar="N",
        help="sobrescreve o limite de palavras por frase",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="imprime os achados em JSON estruturado",
    )
    parser.add_argument(
        "--baseline",
        type=_non_negative_int,
        default=0,
        metavar="N",
        help="passa se as violações graves não passarem de N (padrão 0)",
    )
    parser.add_argument(
        "--disable",
        type=_rule_list,
        action="append",
        default=[],
        metavar="REGRAS",
        help="IDs de regras separados por vírgula para silenciar; pode repetir",
    )
    parser.add_argument(
        "--selftest",
        action="store_true",
        help="executa o autoteste rápido embutido",
    )

    args = parser.parse_intermixed_args(list(argv))
    if args.selftest:
        selftest()
        return 0

    disabled: set[str] = set().union(*args.disable) if args.disable else set()
    effective_max = (
        args.max_words
        if args.max_words is not None
        else (MAX_WORDS_STRICT if args.mode == "estrito" else MAX_WORDS_STYLE)
    )

    findings: list[dict[str, Any]] = []
    words_total = 0
    if args.paths:
        for file_path in args.paths:
            try:
                with open(file_path, encoding="utf-8") as handle:
                    content = handle.read()
            except OSError as err:
                parser.error(f"não foi possível ler {file_path}: {err.strerror}")
            except UnicodeDecodeError as err:
                parser.error(
                    f"não foi possível decodificar {file_path} como UTF-8: {err}"
                )
            file_findings, file_words = lint(
                content,
                filename=file_path,
                mode=args.mode,
                max_words=effective_max,
            )
            findings.extend(file_findings)
            words_total += file_words
    else:
        findings, words_total = lint(
            sys.stdin.read(),
            mode=args.mode,
            max_words=effective_max,
        )

    filtered = [item for item in findings if item["rule"] not in disabled]
    hard_count = sum(1 for item in filtered if item["level"] == "grave")
    report(
        filtered,
        words_total,
        args.json,
        hard_count,
        args.baseline,
        args.mode,
        effective_max,
    )
    return 1 if hard_count > args.baseline else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
