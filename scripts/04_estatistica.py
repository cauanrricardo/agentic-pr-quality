"""Passo 4: monta a tabela por PR e roda a estatistica das RQ1, RQ2 e RQ3 + graficos.

Le: data/amostra.csv, data/resultados_arquivos.csv, data/mensagens.csv
Gera: data/pr_nivel.csv (dataset final, 1 linha por PR), resultados/*.csv, figures/*.png,
      resultados/resumo.md

Uso:
    python scripts/04_estatistica.py
"""
from __future__ import annotations

import itertools
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats  # noqa: E402
from statsmodels.stats.multitest import multipletests  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DATA, FIGURAS, RESULTADOS, ensure_dirs  # noqa: E402

ALPHA = 0.05
METRICAS = {
    "d_pylint_dens": "Δ densidade Pylint (issues/KLOC)",
    "d_bandit_dens": "Δ densidade Bandit (issues/KLOC)",
    "d_cc_mean": "Δ complexidade ciclomática média",
    "d_mi": "Δ índice de manutenibilidade",
}


def cliffs_delta(x, y) -> float:
    x, y = np.asarray(x, float), np.asarray(y, float)
    u1 = stats.mannwhitneyu(x, y, alternative="two-sided").statistic
    return 2 * u1 / (len(x) * len(y)) - 1


def rotulo_delta(d: float) -> str:
    a = abs(d)
    return ("negligenciável" if a < 0.147 else "pequeno" if a < 0.330
            else "médio" if a < 0.474 else "grande")


def montar_pr_nivel() -> pd.DataFrame:
    am = pd.read_csv(DATA / "amostra.csv")
    fa = pd.read_csv(DATA / "resultados_arquivos.csv")
    ok = fa[(fa["pylint_ok"]) & (fa["bandit_ok"]) & (fa["radon_ok"]) & (fa["sloc"].fillna(0) > 0)]
    antes = ok[ok["version"] == "before"].set_index(["pr_id", "file"])
    depois = ok[ok["version"] == "after"].set_index(["pr_id", "file"])
    pares = antes.join(depois, lsuffix="_b", rsuffix="_a", how="inner").reset_index()
    print(f"Arquivos pareados (antes+depois, sem erro de ferramenta): {len(pares)}")

    g = pares.groupby("pr_id")
    pr = pd.DataFrame({
        "n_arquivos": g.size(),
        "sloc_antes": g["sloc_b"].sum(), "sloc_depois": g["sloc_a"].sum(),
        "pylint_antes": g["pylint_total_b"].sum(), "pylint_depois": g["pylint_total_a"].sum(),
        "bandit_antes": g["bandit_total_b"].sum(), "bandit_depois": g["bandit_total_a"].sum(),
        "cc_antes": g["cc_mean_b"].mean(), "cc_depois": g["cc_mean_a"].mean(),
        "mi_antes": g["mi_b"].mean(), "mi_depois": g["mi_a"].mean(),
    }).reset_index()
    for ferr in ("pylint", "bandit"):
        pr[f"{ferr}_dens_antes"] = pr[f"{ferr}_antes"] / (pr["sloc_antes"] / 1000)
        pr[f"{ferr}_dens_depois"] = pr[f"{ferr}_depois"] / (pr["sloc_depois"] / 1000)
        pr[f"d_{ferr}_dens"] = pr[f"{ferr}_dens_depois"] - pr[f"{ferr}_dens_antes"]
        pr[f"d_{ferr}_abs"] = pr[f"{ferr}_depois"] - pr[f"{ferr}_antes"]
    pr["d_cc_mean"] = pr["cc_depois"] - pr["cc_antes"]
    pr["d_mi"] = pr["mi_depois"] - pr["mi_antes"]
    pr = pr.merge(am[["pr_id", "agent", "state", "merged", "owner", "repo", "number"]], on="pr_id")
    pr.to_csv(DATA / "pr_nivel.csv", index=False)
    print(f"PRs na analise final: {len(pr)}")
    return pr


def descritivas(pr: pd.DataFrame, saida: list[str]) -> None:
    linhas = []
    for col, nome in METRICAS.items():
        s = pr[col].dropna()
        linhas.append({"metrica": nome, "n": len(s), "media": s.mean(), "mediana": s.median(),
                       "q1": s.quantile(.25), "q3": s.quantile(.75),
                       "%PRs piora (Δ>0)": 100 * (s > 0).mean(), "%PRs igual (Δ=0)": 100 * (s == 0).mean(),
                       "%PRs melhora (Δ<0)": 100 * (s < 0).mean()})
    t = pd.DataFrame(linhas).round(3)
    t.to_csv(RESULTADOS / "rq1_descritivas.csv", index=False)
    saida += ["## RQ1 – estatísticas descritivas dos Δ por PR (Δ>0 = piora para Pylint/Bandit/CC; "
              "para MI, Δ<0 = piora)", t.to_markdown(index=False), ""]

    # saldo por regra (introduzidas x removidas)
    msgs = pd.read_csv(DATA / "mensagens.csv")
    ids_ok = set(pr["pr_id"])
    msgs = msgs[msgs["pr_id"].isin(ids_ok)]
    if len(msgs):
        c = (msgs.groupby(["pr_id", "file", "tool", "symbol", "version"]).size()
             .unstack("version", fill_value=0).reset_index())
        for v in ("before", "after"):
            if v not in c:
                c[v] = 0
        c["introduzidas"] = (c["after"] - c["before"]).clip(lower=0)
        c["removidas"] = (c["before"] - c["after"]).clip(lower=0)
        por_regra = (c.groupby(["tool", "symbol"])[["introduzidas", "removidas"]].sum()
                     .assign(saldo=lambda d: d["introduzidas"] - d["removidas"])
                     .reset_index().sort_values("introduzidas", ascending=False))
        por_regra.to_csv(RESULTADOS / "rq1_regras.csv", index=False)
        tot = por_regra.groupby("tool")[["introduzidas", "removidas", "saldo"]].sum()
        tot.to_csv(RESULTADOS / "rq1_saldo_por_ferramenta.csv")
        saida += ["## RQ1 – saldo total de issues (introduzidas − removidas)", tot.to_markdown(), "",
                  "### 10 regras mais introduzidas", por_regra.head(10).to_markdown(index=False), ""]


def rq2(pr: pd.DataFrame, saida: list[str]) -> None:
    saida.append("## RQ2 – comparação entre agentes (Kruskal-Wallis; pós-hoc Mann-Whitney com Holm)")
    contagem = pr.groupby("agent").size().rename("n_PRs")
    saida += [contagem.to_markdown(), ""]
    agentes = [a for a, n in contagem.items() if n >= 5]
    kw_linhas, ph_linhas = [], []
    for col, nome in METRICAS.items():
        grupos = [pr.loc[pr["agent"] == a, col].dropna() for a in agentes]
        grupos_ok = [g for g in grupos if len(g) >= 5]
        if len(grupos_ok) < 2:
            continue
        h, p = stats.kruskal(*grupos_ok)
        n = sum(len(g) for g in grupos_ok)
        kw_linhas.append({"metrica": nome, "H": h, "p": p, "epsilon2": h / (n - 1), "n": n,
                          "significativo": p < ALPHA})
        pares, ps = [], []
        for a, b in itertools.combinations(agentes, 2):
            x, y = pr.loc[pr["agent"] == a, col].dropna(), pr.loc[pr["agent"] == b, col].dropna()
            if len(x) < 5 or len(y) < 5:
                continue
            ps.append(stats.mannwhitneyu(x, y, alternative="two-sided").pvalue)
            d = cliffs_delta(x, y)
            pares.append({"metrica": nome, "agente_A": a, "agente_B": b, "cliffs_delta": d,
                          "efeito": rotulo_delta(d)})
        if ps:
            adj = multipletests(ps, method="holm")[1]
            for lin, pv, pa in zip(pares, ps, adj):
                lin.update({"p": pv, "p_holm": pa, "significativo": pa < ALPHA})
            ph_linhas += pares
    kw = pd.DataFrame(kw_linhas).round(4)
    ph = pd.DataFrame(ph_linhas).round(4)
    kw.to_csv(RESULTADOS / "rq2_kruskal.csv", index=False)
    ph.to_csv(RESULTADOS / "rq2_posthoc.csv", index=False)
    if len(kw):
        saida += [kw.to_markdown(index=False), ""]
    if len(ph):
        saida += ["### Pós-hoc (só pares com p ajustado < 0,05)",
                  ph[ph["significativo"]].to_markdown(index=False) or "nenhum", ""]


def rq3(pr: pd.DataFrame, saida: list[str]) -> None:
    saida.append("## RQ3 – PRs mesclados × fechados sem merge (Mann-Whitney)")
    saida += [pr.groupby("merged").size().rename("n_PRs").to_markdown(), ""]
    linhas = []
    for col, nome in METRICAS.items():
        m = pr.loc[pr["merged"], col].dropna()
        c = pr.loc[~pr["merged"], col].dropna()
        if len(m) < 5 or len(c) < 5:
            continue
        u = stats.mannwhitneyu(m, c, alternative="two-sided")
        d = cliffs_delta(m, c)
        linhas.append({"metrica": nome, "mediana_merged": m.median(), "mediana_closed": c.median(),
                       "U": u.statistic, "p": u.pvalue, "cliffs_delta": d, "efeito": rotulo_delta(d),
                       "significativo": u.pvalue < ALPHA})
    t = pd.DataFrame(linhas).round(4)
    t.to_csv(RESULTADOS / "rq3_mannwhitney.csv", index=False)
    if len(t):
        p_adj = multipletests(t["p"], method="holm")[1]
        t["p_holm"] = np.round(p_adj, 4)
        t.to_csv(RESULTADOS / "rq3_mannwhitney.csv", index=False)
        saida += [t.to_markdown(index=False), ""]


def graficos(pr: pd.DataFrame) -> None:
    for col, nome in (("d_pylint_dens", "Δ densidade Pylint (issues/KLOC)"),
                      ("d_bandit_dens", "Δ densidade Bandit (issues/KLOC)")):
        s = pr.dropna(subset=[col])
        if s.empty:
            continue
        agentes = sorted(s["agent"].unique())
        fig, ax = plt.subplots(1, 2, figsize=(11, 4))
        ax[0].boxplot([s.loc[s["agent"] == a, col] for a in agentes], showfliers=False)
        ax[0].set_xticks(range(1, len(agentes) + 1), agentes, rotation=20)
        ax[0].axhline(0, ls="--", c="gray", lw=.8)
        ax[0].set_title("Por agente (RQ2)")
        ax[0].set_ylabel(nome)
        ax[1].boxplot([s.loc[s["merged"], col], s.loc[~s["merged"], col]], showfliers=False)
        ax[1].set_xticks([1, 2], ["mesclado", "fechado sem merge"])
        ax[1].axhline(0, ls="--", c="gray", lw=.8)
        ax[1].set_title("Merge × qualidade (RQ3)")
        fig.tight_layout()
        fig.savefig(FIGURAS / f"{col}.png", dpi=200)
        plt.close(fig)


def main() -> None:
    ensure_dirs()
    pr = montar_pr_nivel()
    saida = [f"# Resultados automáticos (n = {len(pr)} PRs)", ""]
    descritivas(pr, saida)
    rq2(pr, saida)
    rq3(pr, saida)
    graficos(pr)
    (RESULTADOS / "resumo.md").write_text("\n".join(saida), encoding="utf-8")
    print("\n".join(saida))
    print("\nSalvo: data/pr_nivel.csv, resultados/*.csv, resultados/resumo.md, figures/*.png")


if __name__ == "__main__":
    main()
