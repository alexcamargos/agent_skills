# CCDS v2 e Matriz de Precedência de Conflitos

## Sumário

- [Hierarquia de Precedência](#hierarquia-de-precedência)
- [Matriz de Resolução de Conflitos](#matriz-de-resolução-de-conflitos)
- [Os Cinco Princípios do CCDS v2 Adotados](#os-cinco-princípios-do-ccds-v2-adotados)
- [Scaffolding via CLI da Skill vs. Gerador Oficial CCDS](#scaffolding-via-cli-da-skill-vs-gerador-oficial-ccds)
- [Mapa de Opções do Gerador CCDS v2](#mapa-de-opções-do-gerador-ccds-v2)

---

## Hierarquia de Precedência

Esta skill consolida três famílias de referências sob uma ordem explícita de autoridade:

1. **Nível 1 (Prevalência máxima):** Instruções nucleares de `data-project-architecture` (camadas Medallion `raw -> interim -> processed`, particionamento por contexto, pacote modular em `src/<package_name>/`, pipelines como comandos CLI no pacote, proibição de scripts de negócio na raiz, `pyproject.toml` gerenciado via Astral `uv`, `scratch/` no `.gitignore` e integridade empírica).
2. **Nível 2:** Padrões do [Cookiecutter Data Science v2](https://cookiecutter-data-science.drivendata.org/) e regras de posicionamento de arquivos para repositórios de ciência de dados.
3. **Nível 3:** Diretrizes de reprodutibilidade experimental, comunicação de resultados em `reports/` e verificação rigorosa de citações e fontes oriundas da literatura de pesquisa em ML.

Quando dois níveis entram em choque, o nível de número menor vence sem exceção.

---

## Matriz de Resolução de Conflitos

| Tema | Padrão CCDS v2 / Guias Externos | Regra que Prevalece nesta Skill (Nível 1) | Motivo Técnico |
| :--- | :--- | :--- | :--- |
| **Localização do pacote Python** | `<module_name>/` diretamente na raiz do repositório (padrão CCDS v2). | **`src/<package_name>/`** obrigatório com `pythonpath = ["src"]` e build backend explícito no `pyproject.toml`. | O `src/` layout impede imports acidentais de módulos não instalados a partir da raiz e isola código de negócio de pastas auxiliares. |
| **Gerenciador de ambiente e dependências** | Permite `virtualenv`, `conda`, `pipenv`, `poetry`, `pixi` ou `requirements.txt` com `pip install -e .`. | **Exclusivamente `pyproject.toml` + Astral `uv`** (`uv sync`, `uv run`, `uv.lock`). | Fonte única de verdade determinística, rápida e uniforme para dependências, linter, testes e scripts CLI. |
| **Scripts auxiliares e drivers de pipeline** | Alguns layouts criam pasta `scripts/` na raiz ou mantêm scripts soltos para download e execução de jobs. | **Proibido manter scripts de lógica de negócio soltos na raiz.** Toda rotina de download, ingestão, treino e pré-computação vive em `src/<package_name>/` e é exposta em `[project.scripts]`. Experimentos descartáveis vão em `scratch/`. | Elimina duplicação de lógica fora do pacote testável e garante execução reproduzível via CLI versionada. |
| **Framework de testes** | CCDS permite escolher `none`, `pytest` ou `unittest`. | **Exclusivamente `pytest`** (com `pytest-mock` quando mocks forem necessários), espelhando a árvore de `src/<package_name>/`. | Testes baseados em funções e fixtures nativas evitam boilerplate e padronizam a cobertura em CI. |
| **Ambiente volátil temporário** | CCDS não define pasta dedicada para experimentos descartáveis; guias de pesquisa sugerem `analysis/<round>/` ou `experiments/<round>/` versionados. | **`scratch/` na raiz**, estritamente listado no `.gitignore` para dumps, testes pontuais e screenshots descartáveis. Análises formais que geram evidência vão em `notebooks/` ou `reports/`. | Impede poluição do histórico Git com artefatos efêmeros e mantém clara a fronteira entre rascunho volátil e entrega rastreável. |
| **Granularidade de `data/`** | CCDS traz `raw/`, `interim/`, `processed/`, `external/` sem impor estrutura interna de subpastas. | **Particionamento obrigatório por contexto** dentro de cada camada (domínio, fonte, safra/ano, turno ou recorte geográfico) + manifesto SHA-256 em `data/raw/`. | Evita sobrescrita silenciosa entre safras heterogêneas e preserva auditabilidade da camada Bronze. |
| **Comunicação científica vs. relatórios de projeto** | Guias de artigos ML focam templates LaTeX de conferências (NeurIPS, ICML, ICLR, SIGIR) e estrutura de submissão acadêmica. | Aproveitar apenas **reprodutibilidade, verificação de código vs. texto, figuras acessíveis, calibração de achados e verificação de fontes** dentro de `reports/`, `docs/` e `EXPERIMENTS.md`. Manuscritos acadêmicos ficam fora do escopo desta skill. | Mantém a skill focada em arquitetura de projetos de dados sem misturar regras editoriais de conferências acadêmicas. |

---

## Os Cinco Princípios do CCDS v2 Adotados

Do Cookiecutter Data Science v2, incorporamos integralmente os princípios compatíveis com o Nível 1:

1. **Análise de dados é um grafo acíclico dirigido (DAG):** dados brutos nunca mudam; toda transformação até `interim/` e `processed/` é código determinístico reexecutável de ponta a ponta.
2. **Notebooks exploram; módulos de código repetem:** exploração visual e prototipagem rápida acontecem em `notebooks/` (usando `%load_ext autoreload` e `%autoreload 2` durante iteração), mas qualquer lógica reutilizada migra imediatamente para `src/<package_name>/`.
3. **Ambiente reproduzível desde a base:** o projeto deve subir do zero em outra máquina com `uv sync`, sem passos manuais ocultos.
4. **Segredos e configuração fora do controle de versão:** credenciais ficam em `.env` (gitignored), carregadas por variáveis de ambiente ou `python-dotenv`, com `.env.example` documentando as chaves necessárias sem valores reais.
5. **Padrões conservadores com adaptação disciplinada:** a árvore canônica evita reinventar estrutura a cada projeto; subpacotes adicionais crescem dentro de `src/<package_name>/` (ex.: `features/` substituindo `features.py`), nunca como novas pastas arbitrárias na raiz.

---

## Scaffolding via CLI da Skill vs. Gerador Oficial CCDS

### Caminho preferencial (compatível com o Nível 1 desde o primeiro segundo)

Use a CLI interna desta skill (resolvendo `<skill_dir>` para o diretório onde a skill foi carregada, ex.: `~/.agents/skills/data-project-architecture`) para criar o projeto já no layout `src/<package_name>/`, `uv`, `scratch/` e camadas Medallion:

```bash
uv run python <skill_dir>/scripts/data_arch_cli.py scaffold \
  --name "analise-credito-2026" \
  --description "Pipeline analitico de risco de credito" \
  --output "./analise-credito-2026"
```

### Caminho alternativo (quando o usuário solicitar explicitamente o gerador oficial `ccds`)

O gerador oficial pode ser invocado sem instalação permanente via `uvx`. Ao passar `--no-input` e variáveis extras, a URL do template como primeiro argumento posicional é obrigatória (caso contrário o `ccds` interpreta `project_name=...` como caminho do template e falha):

```bash
uvx --from cookiecutter-data-science ccds \
  https://github.com/drivendataorg/cookiecutter-data-science --no-input -o "." \
  project_name="analise_credito_2026" \
  description="Pipeline analitico de risco de credito" \
  python_version_number=3.12 \
  environment_manager=uv \
  dependency_file=pyproject.toml \
  pydata_packages=basic \
  testing_framework=pytest \
  linting_and_formatting=ruff \
  open_source_license=MIT \
  docs=mkdocs \
  include_code_scaffold=Yes
```

Logo após rodar o gerador oficial, execute os quatro ajustes de normalização para o Nível 1:

1. Mova `<module_name>/` para `src/<module_name>/` e configure `packages = ["src/<module_name>"]` (ou `[tool.hatch.build.targets.wheel]`) e `pythonpath = ["src"]` no `pyproject.toml`.
2. Crie `src/<module_name>/ingestion/` e mova/expanda `dataset.py` para comandos CLI declarados em `[project.scripts]`.
3. Crie `scratch/` e confirme que `.gitignore` inclui `data/`, `scratch/`, `.env`, `models/*.pkl`, `models/*.pt` e caches.
4. Execute `uv run python <skill_dir>/scripts/data_arch_cli.py audit .` para validar conformidade integral.

---

## Mapa de Opções do Gerador CCDS v2

| Chave CCDS v2 | Opções do Template Oficial | Valor Recomendado nesta Skill |
| :--- | :--- | :--- |
| `environment_manager` | `virtualenv`, `conda`, `pipenv`, `uv`, `pixi`, `poetry`, `none` | `uv` |
| `dependency_file` | `requirements.txt`, `pyproject.toml`, `environment.yml`, `Pipfile`, `pixi.toml` | `pyproject.toml` |
| `testing_framework` | `none`, `pytest`, `unittest` | `pytest` |
| `linting_and_formatting` | `ruff`, `flake8+black+isort` | `ruff` |
| `pydata_packages` | `none`, `basic` | `none` ou `basic` conforme escopo |
| `include_code_scaffold` | `Yes`, `No` | `Yes` (normalizando para `src/`) |
| `dataset_storage` | `none`, `s3`, `azure`, `gcs` | `none` no modo não interativo; configurar armazenamento em nuvem via módulo de ingestão ou CLI interativa se necessário |
