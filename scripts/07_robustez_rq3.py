"""Passo 7 (robustez da RQ3): Δ densidade Pylint por agente, e RQ3 sem o OpenAI_Codex e por agente.

Sem rede e sem ferramentas externas: usa so data/pr_nivel.csv.

Uso:
    python scripts/07_robustez_rq3.py

Saida: resultados/rq3_robustez.md (tambem impresso na tela)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DATA, RESULTADOS, ensure_dirs  # noqa: E402

COL = "d_pylint_dens"
EXCLUIDO = "OpenAI_Codex"
MIN_N = 5  # mesmo minimo por grupo do 04_estatistica.py


def cliffs_delta(x, y) -> float:  # igual ao 04_estatistica.py
    x, y = np.asarray(x, float), np.asarray(y, float)
    u1 = stats.mannwhitneyu(x, y, alternative="two-sided").statistic
    return 2 * u1 / (len(x) * len(y)) - 1


def rotulo_delta(d: float) -> str:  # igual ao 04_estatistica.py
    a = abs(d)
    return ("negligenciável" if a < 0.147 else "pequeno" if a < 0.330
            else "médio" if a < 0.474 else "grande")


def mwu(df: pd.DataFrame) -> dict:
    """Mann-Whitney merged x closed (mesmo calculo da RQ3 do 04)."""
    m, c = df.loc[df["merged"], COL].dropna(), df.loc[~df["merged"], COL].dropna()
    out = {"n_merged": len(m), "n_closed": len(c)}
    if len(m) < MIN_N or len(c) < MIN_N:
        return out | {"mediana_merged": np.nan, "mediana_closed": np.nan, "U": np.nan,
                      "p": np.nan, "cliffs_delta": np.nan, "efeito": "n<5 (não testado)"}
    u = stats.mannwhitneyu(m, c, alternative="two-sided")
    d = cliffs_delta(m, c)
    return out | {"mediana_merged": m.median(), "mediana_closed": c.median(), "U": u.statistic,
                  "p": u.pvalue, "cliffs_delta": d, "efeito": rotulo_delta(d)}


def main() -> None:
    ensure_dirs()
    pr = pd.read_csv(DATA / "pr_nivel.csv", dtype={"pr_id": str})
    pr["merged"] = pr["merged"].astype(bool)

    # 1. descritiva por agente + % de merge
    g = pr.groupby("agent")
    desc = pd.DataFrame({
        "n_PRs": g.size(),
        "mediana": g[COL].median(),
        "Q1": g[COL].quantile(0.25),
        "Q3": g[COL].quantile(0.75),
        "% merge": 100 * g["merged"].mean(),
    }).round(3)

    # 2. RQ3 completa x sem o OpenAI_Codex
    sem = pr[pr["agent"] != EXCLUIDO]
    cmp = pd.DataFrame({"todos os agentes": mwu(pr), f"sem {EXCLUIDO}": mwu(sem)}).T
    cmp.insert(0, "n_PRs", [len(pr), len(sem)])
    num = [c for c in cmp.columns if c != "efeito"]
    cmp[num] = cmp[num].astype(float).round(4)

    # 3. RQ3 dentro de cada agente
    linhas = {a: mwu(d) for a, d in pr.groupby("agent")}
    por_agente = pd.DataFrame(linhas).T
    testados = por_agente["p"].notna()
    por_agente["p_holm_6_agentes"] = np.nan
    if testados.any():
        por_agente.loc[testados, "p_holm_6_agentes"] = multipletests(
            por_agente.loc[testados, "p"].astype(float), method="holm")[1]
    por_agente = por_agente.round(4)

    saida = [
        "# Robustez da RQ3 (Δ densidade Pylint, issues/KLOC; Δ<0 = melhora)",
        "",
        f"Fonte: `data/pr_nivel.csv` ({len(pr)} PRs). Mann-Whitney bilateral, merged × fechado sem merge; "
        "Cliff's delta com sinal de (merged − closed): negativo = mesclados pioram menos.",
        "",
        "## 1. Δ densidade Pylint por agente e % de merge (entre os PRs analisados)",
        desc.to_markdown(), "",
        f"## 2. RQ3 do Pylint: todos os agentes × sem {EXCLUIDO}",
        cmp.to_markdown(), "",
        "## 3. RQ3 do Pylint dentro de cada agente",
        f"`p_holm_6_agentes`: Holm entre os agentes testados. Grupos com menos de {MIN_N} PRs não são testados.",
        "",
        por_agente.to_markdown(), "",
    ]
    texto = "\n".join(saida)
    (RESULTADOS / "rq3_robustez.md").write_text(texto, encoding="utf-8")
    print(texto)


if __name__ == "__main__":
    main()
