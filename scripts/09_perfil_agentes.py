"""Passo 9: perfil das violacoes por agente (complemento da RQ2).

Sem rede e sem ferramentas externas. Usa data/resultados_arquivos.csv, data/mensagens.csv,
data/pr_nivel.csv e data/amostra.csv, e SO os arquivos pareados (before E after) dos PRs da analise
final (mesmo criterio de montar_pr_nivel em 04_estatistica.py: ferramentas ok e sloc > 0).

1. Δ da densidade do Pylint (por KLOC, por PR) por tipo de mensagem: convention, refactor,
   warning e error. Mediana por agente; Kruskal-Wallis entre os agentes (epsilon^2; Holm entre
   os 4 tipos); pos-hoc Mann-Whitney + Holm + delta de Cliff so para os tipos significativos.
2. Regras com maior saldo liquido (introduzidas - removidas, por arquivo e regra, como no 04)
   por agente: 5 do Pylint e 3 do Bandit, com o saldo por 1000 linhas de SLOC "depois".
3. Participacao de formatacao e de docstring no saldo liquido do Pylint de cada agente.

Uso:
    python scripts/09_perfil_agentes.py

Saida: resultados/perfil_agentes.md (tambem impresso na tela)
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
MIN_N = 5  # minimo por grupo (igual ao 04_estatistica.py)
TIPOS = {"convention": "pylint_convention", "refactor": "pylint_refactor",
         "warning": "pylint_warning", "error": "pylint_error"}
FORMATACAO = ["trailing-whitespace", "bad-indentation", "line-too-long"]
DOCSTRING_RE = r"^missing-.*-docstring$"
TOP_PYLINT, TOP_BANDIT = 5, 3


def cliffs_delta(x, y) -> float:  # igual ao 04_estatistica.py
    x, y = np.asarray(x, float), np.asarray(y, float)
    u1 = stats.mannwhitneyu(x, y, alternative="two-sided").statistic
    return 2 * u1 / (len(x) * len(y)) - 1


def rotulo_delta(d: float) -> str:  # igual ao 04_estatistica.py
    a = abs(d)
    return ("negligenciável" if a < 0.147 else "pequeno" if a < 0.330
            else "médio" if a < 0.474 else "grande")


def montar_pares(fa: pd.DataFrame) -> pd.DataFrame:
    """Arquivos pareados (before E after) pelo mesmo criterio do 04."""
    ok = fa[fa["pylint_ok"] & fa["bandit_ok"] & fa["radon_ok"] & (fa["sloc"].fillna(0) > 0)]
    antes = ok[ok["version"] == "before"].set_index(["pr_id", "file"])
    depois = ok[ok["version"] == "after"].set_index(["pr_id", "file"])
    return antes.join(depois, how="inner", suffixes=("_b", "_a")).reset_index()


def saldo_por_regra(msgs: pd.DataFrame) -> pd.DataFrame:
    """Introduzidas/removidas por (agente, ferramenta, regra), calculadas por arquivo e regra."""
    c = (msgs.groupby(["agent", "pr_id", "file", "tool", "symbol", "version"]).size()
         .unstack("version", fill_value=0).reset_index())
    for v in ("before", "after"):
        if v not in c:
            c[v] = 0
    c["introduzidas"] = (c["after"] - c["before"]).clip(lower=0)
    c["removidas"] = (c["before"] - c["after"]).clip(lower=0)
    r = (c.groupby(["agent", "tool", "symbol"])[["introduzidas", "removidas"]].sum()
         .assign(saldo=lambda d: d["introduzidas"] - d["removidas"]).reset_index())
    return r


def main() -> None:
    ensure_dirs()
    am = pd.read_csv(DATA / "amostra.csv", dtype={"pr_id": str})
    fa = pd.read_csv(DATA / "resultados_arquivos.csv", dtype={"pr_id": str})
    msg = pd.read_csv(DATA / "mensagens.csv", dtype={"pr_id": str})
    nivel = pd.read_csv(DATA / "pr_nivel.csv", dtype={"pr_id": str})
    agente_de = am.set_index("pr_id")["agent"]
    agentes = sorted(am["agent"].unique())

    pares = montar_pares(fa)
    pares = pares[pares["pr_id"].isin(set(nivel["pr_id"]))].copy()
    pares["agent"] = pares["pr_id"].map(agente_de)
    assert len(set(pares["pr_id"])) == len(nivel), "pares nao cobrem os PRs de pr_nivel.csv"

    # ---------- 1. Δ densidade por tipo de mensagem do Pylint ----------
    g = pares.groupby("pr_id")
    sloc_b, sloc_a = g["sloc_b"].sum(), g["sloc_a"].sum()
    d = pd.DataFrame(index=sloc_b.index)
    for tipo, col in TIPOS.items():
        d[tipo] = g[f"{col}_a"].sum() / (sloc_a / 1000) - g[f"{col}_b"].sum() / (sloc_b / 1000)
    d["total"] = g["pylint_total_a"].sum() / (sloc_a / 1000) - g["pylint_total_b"].sum() / (sloc_b / 1000)
    d = d.reset_index()
    d["agent"] = d["pr_id"].map(agente_de)

    # conferencias: os 4 tipos somam o total, e o total reproduz o pr_nivel.csv
    dif_soma = float((d[list(TIPOS)].sum(axis=1) - d["total"]).abs().max())
    dif_nivel = float((d.merge(nivel[["pr_id", "d_pylint_dens"]], on="pr_id")
                       .eval("abs(total - d_pylint_dens)")).max())

    medianas = d.groupby("agent")[list(TIPOS)].median().round(3)
    medianas.insert(0, "n_PRs", d.groupby("agent").size())
    medianas.loc["TODOS"] = [len(d), *d[list(TIPOS)].median().round(3)]

    kw_linhas, grupos_tipo = [], {}
    for tipo in TIPOS:
        grupos = [d.loc[d["agent"] == a, tipo] for a in agentes]
        grupos_tipo[tipo] = grupos
        h, p = stats.kruskal(*grupos)
        kw_linhas.append({"tipo": tipo, "H": h, "p_bruto": p, "epsilon2": h / (len(d) - 1)})
    kw = pd.DataFrame(kw_linhas)
    kw["p_holm_4_tipos"] = multipletests(kw["p_bruto"], method="holm")[1]
    kw["significativo"] = kw["p_holm_4_tipos"] < ALPHA

    posthoc = []
    for tipo in kw.loc[kw["significativo"], "tipo"]:
        ps, linhas = [], []
        for a, b in itertools.combinations(agentes, 2):
            x, y = d.loc[d["agent"] == a, tipo], d.loc[d["agent"] == b, tipo]
            if len(x) < MIN_N or len(y) < MIN_N:
                continue
            ps.append(stats.mannwhitneyu(x, y, alternative="two-sided").pvalue)
            dl = cliffs_delta(x, y)
            linhas.append({"tipo": tipo, "agente_A": a, "agente_B": b,
                           "cliffs_delta": dl, "efeito": rotulo_delta(dl)})
        for lin, pv, pa in zip(linhas, ps, multipletests(ps, method="holm")[1]):
            posthoc.append(lin | {"p": pv, "p_holm": pa})
    ph = pd.DataFrame(posthoc)
    ph_sig = ph[ph["p_holm"] < ALPHA] if len(ph) else ph

    # ---------- 2 e 3. regras por agente (so arquivos pareados) ----------
    chaves = pares[["pr_id", "file", "agent"]]
    m = msg.merge(chaves, on=["pr_id", "file"], how="inner")
    regras = saldo_por_regra(m)
    sloc_depois = pares.groupby("agent")["sloc_a"].sum()
    regras["saldo_por_1000_SLOC"] = regras["saldo"] / regras["agent"].map(sloc_depois) * 1000

    def top(tool: str, n: int) -> pd.DataFrame:
        r = regras[regras["tool"] == tool].sort_values(["agent", "saldo"], ascending=[True, False])
        r = r.groupby("agent").head(n).copy()
        r.insert(1, "rank", r.groupby("agent").cumcount() + 1)
        return r.drop(columns="tool").round(2)

    top_pyl, top_ban = top("pylint", TOP_PYLINT), top("bandit", TOP_BANDIT)

    # participacao de formatacao e docstring no saldo liquido do Pylint
    pyl = regras[regras["tool"] == "pylint"]
    part = []
    for a in agentes:
        r = pyl[pyl["agent"] == a]
        tot = int(r["saldo"].sum())
        fmt = int(r.loc[r["symbol"].isin(FORMATACAO), "saldo"].sum())
        doc = int(r.loc[r["symbol"].str.match(DOCSTRING_RE), "saldo"].sum())
        outras = tot - fmt - doc
        pct = (lambda v: round(100 * v / tot, 1) if tot else np.nan)
        part.append({"agent": a, "saldo_pylint": tot, "formatação": fmt, "% formatação": pct(fmt),
                     "docstring": doc, "% docstring": pct(doc), "outras": outras,
                     "% outras": pct(outras)})
    part = pd.DataFrame(part)
    tot_all = int(part["saldo_pylint"].sum())

    # reconciliacao com o saldo do 04 (que nao restringe a arquivos pareados)
    rq1 = pd.read_csv(RESULTADOS / "rq1_saldo_por_ferramenta.csv").set_index("tool")["saldo"]
    s_pyl = int(regras.loc[regras["tool"] == "pylint", "saldo"].sum())
    s_ban = int(regras.loc[regras["tool"] == "bandit", "saldo"].sum())

    saida = [
        "# Perfil das violações por agente (complemento da RQ2)",
        "",
        f"- PRs: {len(d)} (os da análise final); arquivos pareados (before E after): {len(pares)}.",
        f"- Conferência: os 4 tipos somam o Δ total (diferença máxima {dif_soma:.1e}) e o total "
        f"reproduz `pr_nivel.csv` (diferença máxima {dif_nivel:.1e}).",
        f"- Saldo líquido só nos arquivos pareados: Pylint {s_pyl}, Bandit {s_ban}. O `resumo.md` "
        f"(04) traz Pylint {int(rq1['pylint'])} e Bandit {int(rq1['bandit'])} porque conta também "
        "arquivos novos (`added`) e não pareados dos mesmos PRs.",
        "",
        "## 1. Δ densidade do Pylint por tipo de mensagem (issues/KLOC; Δ>0 = piora)",
        "### Mediana por agente",
        medianas.to_markdown(), "",
        "### Kruskal-Wallis entre os 6 agentes (Holm entre os 4 tipos)",
        kw.round(4).to_markdown(index=False), "",
        "### Pós-hoc Mann-Whitney + Holm (só tipos significativos; só pares com p_holm < 0,05)",
        (ph_sig.round(4).to_markdown(index=False) if len(ph_sig)
         else "Nenhum tipo significativo, ou nenhum par com p_holm < 0,05."), "",
        f"## 2. Regras com maior saldo líquido por agente (saldo por 1000 linhas de SLOC \"depois\")",
        f"### Pylint (top {TOP_PYLINT})",
        top_pyl.to_markdown(index=False), "",
        f"### Bandit (top {TOP_BANDIT})",
        top_ban.to_markdown(index=False), "",
        "## 3. Participação de formatação e docstring no saldo líquido do Pylint",
        f"Formatação = {', '.join(FORMATACAO)}. Docstring = `missing-*-docstring`. "
        "Percentuais sobre o saldo líquido total do Pylint do agente (introduzidas − removidas); "
        "com saldo próximo de zero ou negativo o percentual perde sentido, olhe as contagens.",
        "",
        part.to_markdown(index=False), "",
        f"Total (6 agentes): saldo Pylint = {tot_all}.", "",
    ]
    texto = "\n".join(saida)
    (RESULTADOS / "perfil_agentes.md").write_text(texto, encoding="utf-8")
    print(texto)


if __name__ == "__main__":
    main()
