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

## 5. Decisões metodológicas (registrar no artigo)

- **Amostra estratificada por agente** (`--per-agent`), e não aleatória simples: sem isso, agentes com poucos PRs (por exemplo Devin ou Claude Code em Python) ficam sem dados para a RQ2. Consequência: a amostra **não representa a proporção real** de PRs de cada agente; não reportem taxa de merge geral. Entra em Ameaças à Validade.
- Só PRs **finalizados** (mesclados ou fechados sem merge); PRs abertos são descartados (RQ3).
- **Antes** = arquivo no *merge-base* do PR; **depois** = arquivo no último commit do PR (`head.sha`).
- Só arquivos `.py` **modificados ou renomeados** entram na comparação pareada. Arquivos novos (`added`) são baixados mas não pareados (não existe "antes").
- Pylint com **uma configuração única** (`config/pylintrc`), igual nas duas versões. Desligamos só mensagens que dependem do projeto inteiro (imports, `no-member`). **Atenção:** mensagens de docstring (`missing-*-docstring`) costumam dominar a contagem. Decidam se mantêm ou desligam (`C0114`, `C0115`, `C0116` em `disable=`) e **escrevam a decisão na Metodologia**.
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
- Publicar o repositório no Anonymous GitHub (anonymous.4open.science) e/ou numa release no Zenodo (DOI). Escolham uma licença para o **código** (MIT ou Apache-2.0).

## 7. Problemas comuns

- `Nao achei a coluna de ...`: o script mostrou as colunas reais; ajuste os nomes candidatos em `pick_col(...)`.
- `Nao consegui baixar pull_request.parquet`: o script lista os arquivos do dataset; ajuste o nome em `load_table`, ou baixe os parquets na mão e use `--local-dir`.
- `limite da API atingido`: o script espera sozinho. Sem token o limite é de 60 requisições/hora; com token, 5.000.
- Muitos `before indisponivel`: o repositório pode ter sido apagado ou reescrito; é descartado e contado.
