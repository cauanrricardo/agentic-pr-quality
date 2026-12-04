"""Passo 5: funil de dados (da amostra ate a analise final), por agente.

Sem rede e sem ferramentas externas: so le os CSVs gerados pelos passos 01 a 04.

Uso:
    python scripts/05_funil.py

Entrada: data/amostra.csv, data/manifest.csv, data/resultados_arquivos.csv, data/pr_nivel.csv
Saida:   resultados/funil.md (tambem impresso na tela)
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DATA, RESULTADOS, ensure_dirs  # noqa: E402


def ler(nome: str) -> pd.DataFrame:
    return pd.read_csv(DATA / nome, dtype={"pr_id": str})


def com_total(s: pd.Series, nome: str) -> pd.Series:
    """Serie indexada por agente + linha TOTAL."""
    s = s.rename(nome)
    s.loc["TOTAL"] = s.sum()
    return s.astype(int)


def main() -> None:
    ensure_dirs()
    am = ler("amostra.csv")
    man = ler("manifest.csv")
    fa = ler("resultados_arquivos.csv")
    pr = ler("pr_nivel.csv")

    agente_de = am.set_index("pr_id")["agent"]
    agentes = sorted(am["agent"].unique())

    # --- 1. funil por agente ---
    n_amostra = am.groupby("agent").size().reindex(agentes, fill_value=0)

    man_ok = man[man["error"].isna()]
    n_baixado = (man_ok.drop_duplicates("pr_id").assign(agent=lambda d: d["pr_id"].map(agente_de))
                 .groupby("agent").size().reindex(agentes, fill_value=0))

    # mesmo criterio de montar_pr_nivel (04_estatistica.py)
    ok = fa[fa["pylint_ok"] & fa["bandit_ok"] & fa["radon_ok"] & (fa["sloc"].fillna(0) > 0)]
    antes = ok[ok["version"] == "before"].set_index(["pr_id", "file"])
    depois = ok[ok["version"] == "after"].set_index(["pr_id", "file"])
    pares = antes.join(depois, how="inner", suffixes=("_b", "_a")).reset_index()
    n_pares = (pares.assign(agent=pares["pr_id"].map(agente_de))
               .groupby("agent").size().reindex(agentes, fill_value=0))

    n_final = (pr.assign(agent=pr["pr_id"].map(agente_de))
               .groupby("agent").size().reindex(agentes, fill_value=0))

    tab = pd.concat([com_total(n_amostra, "PRs na amostra"),
                     com_total(n_baixado, "PRs com arquivo baixado"),
                     com_total(n_pares, "Pares antes/depois"),
                     com_total(n_final, "PRs na análise final")], axis=1)
    tab["% da amostra (final/amostra)"] = (100 * tab["PRs na análise final"]
                                           / tab["PRs na amostra"]).round(1)

    # --- 2. descartes do download ---
    err = man["error"].dropna().astype(str).str.replace(r"^excecao:.*", "excecao", regex=True)
    descarte_download = err.value_counts().rename("linhas do manifest")

    # --- 3. descartes das ferramentas ---
    descarte_ferr = fa["erro"].dropna().astype(str).value_counts().rename("arquivo-versões")

    # --- 4. arquivos added ---
    added = man[man["status"].astype(str) == "added"].assign(
        agent=lambda d: d["pr_id"].map(agente_de))
    n_added = com_total(added.groupby("agent").size().reindex(agentes, fill_value=0),
                        "arquivos added (sem par)")

    # --- 5. PRs analisados por agente e estado ---
    pr = pr.assign(agent=pr["pr_id"].map(agente_de))
    pr["estado"] = pr["merged"].map({True: "merged", False: "closed (sem merge)"})
    por_estado = pr.groupby(["agent", "estado"]).size().unstack(fill_value=0)
    por_estado.loc["TOTAL"] = por_estado.sum()

    # --- 6. n_arquivos por PR ---
    desc = pr["n_arquivos"].describe().rename("n_arquivos por PR").to_frame().round(2)

    saida = [
        "# Funil de dados",
        "",
        "## 1. Da amostra à análise final, por agente",
        tab.to_markdown(),
        "",
        "## 2. Descartes do download (manifest.csv, coluna `error`)",
        f"Linhas do manifest: {len(man)} (sem erro: {len(man_ok)}).",
        "",
        descarte_download.to_markdown(),
        "",
        "## 3. Descartes das ferramentas (resultados_arquivos.csv, coluna `erro`)",
        f"Arquivo-versões: {len(fa)} (com erro: {int(fa['erro'].notna().sum())}).",
        "",
        descarte_ferr.to_markdown() if len(descarte_ferr) else "Nenhum erro registrado.",
        "",
        "## 4. Arquivos `added` (baixados, mas sem par antes/depois)",
        n_added.to_markdown(),
        "",
        "## 5. PRs analisados por agente e estado (RQ3)",
        por_estado.to_markdown(),
        "",
        "## 6. Arquivos pareados por PR (PRs na análise final)",
        desc.to_markdown(),
        "",
    ]
    texto = "\n".join(saida)
    (RESULTADOS / "funil.md").write_text(texto, encoding="utf-8")
    print(texto)


if __name__ == "__main__":
    main()
