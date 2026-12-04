"""Passo 6 (sensibilidade): RQ2 e RQ3 do Pylint sem as mensagens de docstring (C0114, C0115, C0116).

Sem rede e sem ferramentas externas: usa data/mensagens.csv e data/resultados_arquivos.csv.
Repete o pareamento e os testes do 04_estatistica.py, mudando so a contagem do Pylint.

Uso:
    python scripts/06_sensibilidade_pylint.py

Saida: resultados/sensibilidade_pylint.md (tambem impresso na tela)
"""
from __future__ import annotations

import itertools
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DATA, RESULTADOS, ensure_dirs  # noqa: E402

ALPHA = 0.05
DOCSTRING = ["C0114", "C0115", "C0116"]
# p brutos das outras 3 metricas no 04 (para manter a mesma familia do Holm na RQ2/RQ3)
OUTROS_P_RQ2 = {"Bandit": 0.895, "CC": 0.3273, "MI": 0.5478}
OUTROS_P_RQ3 = {"Bandit": 0.495, "CC": 0.5679, "MI": 0.4869}


def cliffs_delta(x, y) -> float:  # igual ao 04_estatistica.py
    x, y = np.asarray(x, float), np.asarray(y, float)
    u1 = stats.mannwhitneyu(x, y, alternative="two-sided").statistic
    return 2 * u1 / (len(x) * len(y)) - 1


def rotulo_delta(d: float) -> str:  # igual ao 04_estatistica.py
    a = abs(d)
    return ("negligenciável" if a < 0.147 else "pequeno" if a < 0.330
            else "médio" if a < 0.474 else "grande")


def delta_por_pr(fa: pd.DataFrame, descontar: pd.DataFrame | None) -> pd.DataFrame:
    """Delta de densidade Pylint por PR, pelo mesmo criterio de montar_pr_nivel (04)."""
    fa = fa.copy()
    if descontar is not None:
        fa = fa.merge(descontar, on=["pr_id", "file", "version"], how="left")
        fa["pylint_total"] = fa["pylint_total"] - fa["n_doc"].fillna(0)
    ok = fa[fa["pylint_ok"] & fa["bandit_ok"] & fa["radon_ok"] & (fa["sloc"].fillna(0) > 0)]
    antes = ok[ok["version"] == "before"].set_index(["pr_id", "file"])
    depois = ok[ok["version"] == "after"].set_index(["pr_id", "file"])
    pares = antes.join(depois, how="inner", suffixes=("_b", "_a")).reset_index()
    g = pares.groupby("pr_id")
    pr = pd.DataFrame({"sloc_b": g["sloc_b"].sum(), "sloc_a": g["sloc_a"].sum(),
                       "pyl_b": g["pylint_total_b"].sum(), "pyl_a": g["pylint_total_a"].sum()})
    pr["d_dens"] = pr["pyl_a"] / (pr["sloc_a"] / 1000) - pr["pyl_b"] / (pr["sloc_b"] / 1000)
    pr["d_abs"] = pr["pyl_a"] - pr["pyl_b"]
    return pr.reset_index()


def main() -> None:
    ensure_dirs()
    am = pd.read_csv(DATA / "amostra.csv", dtype={"pr_id": str})
    fa = pd.read_csv(DATA / "resultados_arquivos.csv", dtype={"pr_id": str})
    msg = pd.read_csv(DATA / "mensagens.csv", dtype={"pr_id": str})
    nivel = pd.read_csv(DATA / "pr_nivel.csv", dtype={"pr_id": str})

    pyl = msg[msg["tool"] == "pylint"]
    tot_msg = pyl.groupby(["pr_id", "file", "version"]).size().rename("n_msg").reset_index()
    chk = fa.merge(tot_msg, on=["pr_id", "file", "version"], how="left")
    chk = chk[chk["pylint_ok"]]
    n_div = int((chk["pylint_total"] != chk["n_msg"].fillna(0)).sum())

    doc = (pyl[pyl["rule_id"].isin(DOCSTRING)].groupby(["pr_id", "file", "version"]).size()
           .rename("n_doc").reset_index())
    n_doc_total = int(doc["n_doc"].sum())
    n_pyl_total = int(fa.loc[fa["pylint_ok"], "pylint_total"].sum())

    base = delta_por_pr(fa, None)
    sens = delta_por_pr(fa, doc)

    # sanidade: a base reproduz o pr_nivel.csv do 04
    cmp = base.merge(nivel[["pr_id", "d_pylint_dens"]], on="pr_id")
    max_dif = float((cmp["d_dens"] - cmp["d_pylint_dens"]).abs().max())

    meta = am[["pr_id", "agent", "merged"]]
    base = base.merge(meta, on="pr_id")
    sens = sens.merge(meta, on="pr_id")

    def rq2(df: pd.DataFrame, p_outros: dict) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        cont = df.groupby("agent")["d_dens"].agg(n="size", mediana="median", media="mean")
        agentes = [a for a, n in cont["n"].items() if n >= 5]
        grupos = [df.loc[df["agent"] == a, "d_dens"] for a in agentes]
        h, p = stats.kruskal(*grupos)
        holm = multipletests([p, *p_outros.values()], method="holm")[1][0]
        kw = pd.DataFrame([{"H": h, "p_bruto": p, "p_holm_4_metricas": holm,
                            "epsilon2": h / (len(df) - 1), "n": len(df)}])
        ps, pares = [], []
        for a, b in itertools.combinations(agentes, 2):
            x, y = df.loc[df["agent"] == a, "d_dens"], df.loc[df["agent"] == b, "d_dens"]
            ps.append(stats.mannwhitneyu(x, y, alternative="two-sided").pvalue)
            d = cliffs_delta(x, y)
            pares.append({"agente_A": a, "agente_B": b, "cliffs_delta": d, "efeito": rotulo_delta(d)})
        adj = multipletests(ps, method="holm")[1]
        ph = pd.DataFrame(pares).assign(p=ps, p_holm=adj)
        return cont.round(3), kw.round(4), ph[ph["p_holm"] < ALPHA].round(4)

    def rq3(df: pd.DataFrame, p_outros: dict) -> pd.DataFrame:
        m, c = df.loc[df["merged"], "d_dens"], df.loc[~df["merged"], "d_dens"]
        u = stats.mannwhitneyu(m, c, alternative="two-sided")
        holm = multipletests([u.pvalue, *p_outros.values()], method="holm")[1][0]
        d = cliffs_delta(m, c)
        return pd.DataFrame([{"n_merged": len(m), "n_closed": len(c), "mediana_merged": m.median(),
                              "mediana_closed": c.median(), "U": u.statistic, "p_bruto": u.pvalue,
                              "p_holm_4_metricas": holm, "cliffs_delta": d, "efeito": rotulo_delta(d)}]
                            ).round(4)

    c0, kw0, ph0 = rq2(base, OUTROS_P_RQ2)
    c1, kw1, ph1 = rq2(sens, OUTROS_P_RQ2)
    r3_0, r3_1 = rq3(base, OUTROS_P_RQ3), rq3(sens, OUTROS_P_RQ3)

    saida = [
        "# Sensibilidade do Pylint: sem mensagens de docstring (C0114, C0115, C0116)",
        "",
        f"- Mensagens de docstring removidas: {n_doc_total} de {n_pyl_total} "
        f"({100 * n_doc_total / n_pyl_total:.1f}% das mensagens do Pylint nos arquivos analisados).",
        f"- Conferência: {n_div} arquivo-versões em que `pylint_total` difere da contagem em mensagens.csv.",
        f"- Conferência: a versão com docstring reproduz `pr_nivel.csv` (diferença máxima de Δ = {max_dif:.2e}).",
        f"- PRs: {len(base)} (mesmos do 04). Métrica: Δ densidade Pylint (issues/KLOC); Δ>0 = piora.",
        "- `p_holm_4_metricas`: Holm sobre as 4 métricas, usando os p brutos das outras 3 do `resumo.md`.",
        "",
        "## RQ2 – Kruskal-Wallis entre agentes",
        "### Com docstring (original)", c0.to_markdown(), "", kw0.to_markdown(index=False), "",
        "### Sem docstring", c1.to_markdown(), "", kw1.to_markdown(index=False), "",
        "## RQ2 – pós-hoc (só pares com p_holm < 0,05; Holm entre os 15 pares)",
        "### Com docstring (original)",
        ph0.to_markdown(index=False) if len(ph0) else "Nenhum par.", "",
        "### Sem docstring",
        ph1.to_markdown(index=False) if len(ph1) else "Nenhum par.", "",
        "## RQ3 – mesclados × fechados (Mann-Whitney)",
        "### Com docstring (original)", r3_0.to_markdown(index=False), "",
        "### Sem docstring", r3_1.to_markdown(index=False), "",
    ]
    texto = "\n".join(saida)
    (RESULTADOS / "sensibilidade_pylint.md").write_text(texto, encoding="utf-8")
    print(texto)


if __name__ == "__main__":
    main()
