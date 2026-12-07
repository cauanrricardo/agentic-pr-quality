# Agentes de IA deixam o código melhor ou pior? (pipeline de dados)

Pipeline para o artigo *Agentes de IA deixam o código melhor ou pior? Uma análise estática de pull requests agênticos no GitHub*.

Ideia: sortear PRs do dataset **AIDev**, baixar o arquivo `.py` completo **antes** e **depois** de cada PR, rodar **Pylint, Bandit e Radon** nas duas versões e comparar (RQ1 saldo de issues, RQ2 entre agentes, RQ3 mesclado × fechado).

> **Estado dos testes (leia):** os scripts 03 e 04 foram testados de ponta a ponta com dados sintéticos
> (Pylint, Bandit e Radon rodando de verdade). Os scripts 01 e 02 foram testados com tabelas e API do GitHub
> **simuladas**, porque o ambiente de teste não alcançava o Hugging Face nem a API do GitHub. Por isso o **piloto
> de 20 PRs (abaixo) é obrigatório**: ele é o teste com os dados reais. Se algo quebrar, o erro costuma dizer
> qual coluna ou arquivo ajustar.

## 1. Preparar (uma vez)

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate      Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env     # (Windows: copy .env.example .env) e cole seu token do GitHub no .env
```

Token do GitHub: Settings > Developer settings > Personal access tokens. Basta permissão de leitura de repositórios públicos. **Nunca suba o `.env`** (já está no `.gitignore`).

## 2. Piloto com 20 PRs (hoje)

```bash
python scripts/01_amostrar.py --per-agent 4 --seed 20261201
python scripts/02_baixar_codigo.py --limit 20
python scripts/03_rodar_ferramentas.py
python scripts/04_estatistica.py
```

O passo 01 imprime as colunas das tabelas e quantos PRs elegíveis existem por agente. **Anote esses números**: vão para o artigo (e mostram se algum agente tem poucos PRs em Python).

O piloto usa a mesma semente que a execução final, então os 20 PRs do piloto fazem parte da amostra final e **não são baixados de novo**.

## 3. Execução completa

```bash
python scripts/01_amostrar.py --per-agent 80 --seed 20261201
python scripts/02_baixar_codigo.py          # pode demorar; pode interromper e rodar de novo
python scripts/03_rodar_ferramentas.py --workers 2
python scripts/04_estatistica.py
```

Estimativas (conferir no piloto): download 20 a 40 min para ~400 PRs; ferramentas ~0,5 s por arquivo-versão por núcleo (cerca de 30 a 60 min com 2 núcleos). Dá para deixar rodando à noite.

## 4. O que cada script gera

| Script | Entrada | Saída |
|---|---|---|
| `01_amostrar.py` | AIDev (Hugging Face) | `data/amostra.csv` |
| `02_baixar_codigo.py` | `amostra.csv` + API do GitHub | `data/code/…`, `data/manifest.csv` |
| `03_rodar_ferramentas.py` | `manifest.csv` | `data/resultados_arquivos.csv`, `data/mensagens.csv` |
| `04_estatistica.py` | os dois acima | `data/pr_nivel.csv` (**dataset final, 1 linha por PR**), `resultados/*.csv`, `resultados/resumo.md`, `figures/*.png` |
| `05_funil.py` | `amostra`, `manifest`, `resultados_arquivos`, `pr_nivel` | `resultados/funil.md` (funil de dados por agente e descartes) |
| `06_sensibilidade_pylint.py` | `resultados_arquivos`, `mensagens`, `pr_nivel`, `amostra` | `resultados/sensibilidade_pylint.md` (RQ2 e RQ3 sem as mensagens C0114, C0115 e C0116) |
| `07_robustez_rq3.py` | `pr_nivel.csv` | `resultados/rq3_robustez.md` (Δ por agente, RQ3 sem o Codex e dentro de cada agente) |
| `08_figuras.py` | `pr_nivel.csv` | `figures/fig_rq{1,2,3}.png` e `.pdf` (3,4 × 2,6 pol, 300 dpi) |
| `09_perfil_agentes.py` | `resultados_arquivos`, `mensagens`, `pr_nivel`, `amostra` | `resultados/perfil_agentes.md` (Δ por tipo de mensagem, regras de maior saldo, formatação e docstring) |

Os scripts 05 a 09 não usam rede nem ferramentas externas: só leem os CSVs de `data/` e podem ser rodados quantas vezes for preciso, sem refazer os passos 01 a 04.

### O que está no repositório

| Caminho | Conteúdo |
|---|---|
| `scripts/` | passos 01 a 09 e `common.py` |
| `config/pylintrc` | configuração única do Pylint |
| `requirements.txt`, `requirements-lock.txt` | dependências (a segunda com as versões exatas da execução) |
| `LICENSE` | MIT (código) |
| `data/amostra.csv` | os 480 PRs sorteados (6 agentes × 80, semente `20261201`) |
| `data/manifest.csv` | um registro por arquivo `.py` baixado, com `merge_base`, `head_sha` e motivo de descarte (coluna `error`) |
| `data/resultados_arquivos.csv` | métricas por arquivo e versão (before/after): Pylint, Bandit, Radon e erros das ferramentas |
| `data/mensagens.csv` | cada mensagem do Pylint e do Bandit (arquivo, versão, regra); ~15 MB |
| `data/pr_nivel.csv` | **dataset final**, 1 linha por PR analisado (385 PRs, 946 pares de arquivos) |
| `resultados/` | `resumo.md` e `rq*.csv` (04), `funil.md` (05), `sensibilidade_pylint.md` (06), `rq3_robustez.md` (07), `perfil_agentes.md` (09) |
| `figures/` | `fig_rq1`, `fig_rq2` e `fig_rq3` (PNG e PDF) usadas no artigo, e `d_pylint_dens.png` e `d_bandit_dens.png` (gráficos automáticos do 04) |

**Não estão no repositório** (ver `.gitignore`):

- `data/code/`: o código-fonte baixado dos projetos analisados (pertence aos autores originais). O script 02 o recria a partir do `manifest.csv`/`amostra.csv` e da API do GitHub, desde que os repositórios e commits ainda existam.
- `data/raw/`: as tabelas do AIDev (`pull_request.parquet` e `pr_commit_details.parquet`, ~12 GB). O script 01 as baixa do Hugging Face na revisão indicada na seção 6.
- `data/tool_cache.jsonl` e `logs/`: cache e logs de execução.
- `.env` (token do GitHub) e `.venv/`.

Para refazer só a análise a partir dos dados publicados, basta `pip install -r requirements-lock.txt` e rodar os scripts 04 a 09.

## 5. Decisões metodológicas (registrar no artigo)

- **Amostra estratificada por agente** (`--per-agent`), e não aleatória simples: sem isso, agentes com poucos PRs (por exemplo Devin ou Claude Code em Python) ficam sem dados para a RQ2. Consequência: a amostra **não representa a proporção real** de PRs de cada agente; não reportem taxa de merge geral. Entra em Ameaças à Validade.
- Só PRs **finalizados** (mesclados ou fechados sem merge); PRs abertos são descartados (RQ3).
- **Antes** = arquivo no *merge-base* do PR; **depois** = arquivo no último commit do PR (`head.sha`).
- Só arquivos `.py` **modificados ou renomeados** entram na comparação pareada. Arquivos novos (`added`) são baixados mas não pareados (não existe "antes").
- Pylint com **uma configuração única** (`config/pylintrc`), igual nas duas versões. Desligamos só mensagens que dependem do projeto inteiro (imports, `no-member`) e mensagens sobre diretivas de supressão no código. **Decisão adotada:** as mensagens de docstring (`missing-*-docstring`, C0114, C0115 e C0116) ficam **ligadas** na análise principal (13,8% das mensagens do Pylint); o script 06 repete RQ2 e RQ3 sem elas.
- Densidade = issues por KLOC (SLOC do Radon, sem linhas em branco e comentários). Em arquivos muito pequenos a densidade dispara; por isso a análise agrega **por PR** e `pr_nivel.csv` traz também o Δ absoluto (`d_pylint_abs`, `d_bandit_abs`). Se necessário, filtrem PRs com poucas linhas.
- Testes estatísticos: Kruskal-Wallis (RQ2) com pós-hoc Mann-Whitney corrigido por Holm, Mann-Whitney (RQ3) com Holm, tamanho de efeito Cliff's delta (limiares 0,147 / 0,330 / 0,474).
- Arquivos que não rodam (erro de sintaxe, Python 2, arquivo grande demais) são **descartados e contados**: `manifest.csv` (coluna `error`) e `resultados_arquivos.csv` (coluna `erro`). Reportem esses números.

## 6. Reprodutibilidade e publicação

- Registro da execução completa:
  - **Semente:** `20261201` (`python scripts/01_amostrar.py --per-agent 80 --seed 20261201`).
  - **AIDev:** `hao-li/AIDev` no Hugging Face, revisão `b8dc67df93e7c11f6f20c84129db7232eb1ec253`, baixado em 1º/12/2026.
  - **Python 3.12.3**, Pylint 4.1.5, Bandit 1.9.4, Radon 6.0.1.
  - **Dependências exatas:** `requirements-lock.txt` (gerado com `pip freeze`). Para reproduzir o ambiente: `pip install -r requirements-lock.txt`.
- Não copiar o AIDev inteiro para o repositório; `data/amostra.csv` já lista os PRs sorteados. O código baixado (`data/code/`) fica fora do Git por padrão (os arquivos pertencem aos projetos originais); o script 02 o recria.
- Publicar o repositório no Anonymous GitHub (anonymous.4open.science) e/ou numa release no Zenodo (DOI). O código está sob a licença MIT (`LICENSE`).

## 7. Problemas comuns

- `Nao achei a coluna de ...`: o script mostrou as colunas reais; ajuste os nomes candidatos em `pick_col(...)`.
- `Nao consegui baixar pull_request.parquet`: o script lista os arquivos do dataset; ajuste o nome em `load_table`, ou baixe os parquets na mão e use `--local-dir`.
- `limite da API atingido`: o script espera sozinho. Sem token o limite é de 60 requisições/hora; com token, 5.000.
- Muitos `before indisponivel`: o repositório pode ter sido apagado ou reescrito; é descartado e contado.
