"""Passo 8: figuras do artigo (largura de uma coluna, 3,4 x 2,6 pol), em PNG (300 dpi) e PDF vetorial.

Sem rede e sem ferramentas externas: usa so data/pr_nivel.csv. Boxplots sem outliers
(whiskers = 1,5 x IQR), com todos os PRs sobrepostos como pontos (jitter horizontal fixo).
Triangulos na borda do eixo marcam whiskers cortados pelo ylim.

Uso:
    python scripts/08_figuras.py

Saida: figures/fig_rq{1,2,3}.png e figures/fig_rq{1,2,3}.pdf
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib import cbook  # noqa: E402
from matplotlib.ticker import ScalarFormatter  # noqa: E402
from matplotlib.transforms import blended_transform_factory  # noqa: E402
from scipy import stats  # noqa: E402
from statsmodels.stats.multitest import multipletests  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DATA, FIGURAS, ensure_dirs  # noqa: E402

TAM = (3.4, 2.6)
DPI = 300
SEED = 20261201  # jitter reprodutivel
YLIM = (-12, 8)  # fig_rq2 e fig_rq3 (mesmo eixo)
COL = "d_pylint_dens"
ROTULO = {"Claude_Code": "Claude\nCode", "Copilot": "Copilot", "Cursor": "Cursor",
          "Devin": "Devin", "Google_Jules": "Jules", "OpenAI_Codex": "Codex"}
# (coluna, rotulo do eixo, sinal que significa piora)
METRICAS = [("d_pylint_dens", "Δ Pylint\n(issues/KLOC)", +1),
            ("d_bandit_dens", "Δ Bandit\n(issues/KLOC)", +1),
            ("d_cc_mean", "Δ CC média", +1),
            ("d_mi", "Δ MI", -1)]  # MI: Δ<0 = piora
CLARO, ESCURO = "#ececec", "#a8a8a8"
PONTO = "#2b2b2b"

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["STIXGeneral"], "mathtext.fontset": "stix",
    "font.size": 8, "axes.labelsize": 8, "xtick.labelsize": 8, "ytick.labelsize": 8,
    "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
    "pdf.fonttype": 42, "ps.fonttype": 42,
})


def virgula(x: float, nd: int) -> str:
    """Numero com virgula decimal e sinal de menos tipografico."""
    return f"{x:.{nd}f}".replace(".", ",").replace("-", "−")


class FormatoVirgula(ScalarFormatter):
    """Ticks com virgula decimal (0,1 em vez de 0.1)."""

    def __call__(self, x, pos=None):
        return super().__call__(x, pos).replace(".", ",")


def virgula_y(ax) -> None:
    ax.yaxis.set_major_formatter(FormatoVirgula())


def cliffs_delta(x, y) -> float:  # igual ao 04_estatistica.py
    x, y = np.asarray(x, float), np.asarray(y, float)
    u1 = stats.mannwhitneyu(x, y, alternative="two-sided").statistic
    return 2 * u1 / (len(x) * len(y)) - 1


def caixa(ax, grupos, posicoes, cores, largura=0.6) -> None:
    bp = ax.boxplot(grupos, positions=posicoes, widths=largura, showfliers=False,
                    patch_artist=True,
                    boxprops={"linewidth": 0.8}, whiskerprops={"linewidth": 0.8},
                    capprops={"linewidth": 0.8},
                    medianprops={"color": "black", "linewidth": 1.8, "zorder": 4})
    for patch, cor in zip(bp["boxes"], cores):
        patch.set_facecolor(cor)


def pontos(ax, grupos, posicoes, rng, meia_largura=0.18) -> None:
    for x0, s in zip(posicoes, grupos):
        s = np.asarray(s.dropna(), float)
        ax.scatter(x0 + rng.uniform(-meia_largura, meia_largura, len(s)), s,
                   s=4, alpha=0.35, color=PONTO, linewidths=0, zorder=3, clip_on=True)


def zero(ax) -> None:
    ax.axhline(0, ls="--", c="gray", lw=0.7, zorder=1)


def triangulos(ax, grupos, posicoes, ylim, nome: str, rotulos: list[str]) -> None:
    """Triangulo na borda do eixo onde um whisker passa do ylim."""
    tr = blended_transform_factory(ax.transData, ax.transAxes)
    for x0, s, rot in zip(posicoes, grupos, rotulos):
        st = cbook.boxplot_stats(s.dropna())[0]
        if st["whishi"] > ylim[1]:
            ax.plot([x0], [0.975], marker="^", ms=3.5, color="black", transform=tr,
                    clip_on=False, zorder=5, ls="")
            print(f"  [{nome}] whisker superior cortado em {rot.replace(chr(10), ' ')}: {st['whishi']:.1f}")
        if st["whislo"] < ylim[0]:
            ax.plot([x0], [0.025], marker="v", ms=3.5, color="black", transform=tr,
                    clip_on=False, zorder=5, ls="")
            print(f"  [{nome}] whisker inferior cortado em {rot.replace(chr(10), ' ')}: {st['whislo']:.1f}")


def salvar(fig, base: str) -> None:
    fig.savefig(FIGURAS / f"{base}.png", dpi=DPI)
    fig.savefig(FIGURAS / f"{base}.pdf")
    plt.close(fig)
    print(f"Salvo figures/{base}.png e figures/{base}.pdf")


def main() -> None:
    ensure_dirs()
    rng = np.random.default_rng(SEED)
    pr = pd.read_csv(DATA / "pr_nivel.csv", dtype={"pr_id": str})
    pr["merged"] = pr["merged"].astype(bool)

    # ---------- fig_rq1: 4 metricas, 2x2, eixo y proprio ----------
    fig, axs = plt.subplots(2, 2, figsize=TAM)
    for ax, (col, rot, sinal) in zip(axs.ravel(), METRICAS):
        s = pr[col].dropna()
        pct = 100 * ((s * sinal) > 0).mean()
        caixa(ax, [s], [1], [CLARO], largura=0.5)
        lim = ax.get_ylim()  # limites dos whiskers (antes dos pontos)
        pontos(ax, [s], [1], rng)
        zero(ax)
        ax.set_ylim(*lim)
        ax.set_xlim(0.4, 1.6)
        ax.set_xticks([])
        virgula_y(ax)
        ax.set_ylabel(rot, labelpad=1)
        ax.text(0.04, 0.96, f"{virgula(pct, 1)}%\npioram", transform=ax.transAxes, fontsize=7,
                va="top", ha="left", zorder=6,
                bbox={"fc": "white", "ec": "none", "alpha": 0.85, "pad": 0.8})
        print(f"  [rq1] {col}: {pct:.1f}% pioram; ylim = ({lim[0]:.3f}, {lim[1]:.3f})")
    fig.tight_layout(pad=0.3, w_pad=0.6, h_pad=0.6)
    salvar(fig, "fig_rq1")

    # ---------- fig_rq2: Pylint por agente, ordenado pela mediana ----------
    ordem = pr.groupby("agent")[COL].median().sort_values().index.tolist()
    grupos = [pr.loc[pr["agent"] == a, COL] for a in ordem]
    rotulos = [f"{ROTULO[a]}\n({len(g)})" if "\n" not in ROTULO[a]
               else f"{ROTULO[a]} ({len(g)})" for a, g in zip(ordem, grupos)]
    # "Claude\nCode (64)" fica estreito demais: usa tres linhas
    rotulos = [r.replace(" (", "\n(") for r in rotulos]
    pos = list(range(1, len(grupos) + 1))
    fig, ax = plt.subplots(figsize=TAM)
    caixa(ax, grupos, pos, [CLARO] * len(grupos))
    pontos(ax, grupos, pos, rng)
    zero(ax)
    ax.set_xticks(pos, rotulos)
    ax.set_xlim(0.4, len(grupos) + 0.6)
    ax.set_ylim(*YLIM)
    ax.set_yticks(range(YLIM[0], YLIM[1] + 1, 4))
    virgula_y(ax)
    ax.set_ylabel("Δ densidade Pylint (issues/KLOC)", labelpad=1)
    fig.tight_layout(pad=0.3)
    triangulos(ax, grupos, pos, YLIM, "rq2", rotulos)
    print(f"  [rq2] ordem por mediana: {ordem}")
    salvar(fig, "fig_rq2")

    # ---------- fig_rq3: mesclado x fechado, mesmo eixo ----------
    m, c = pr.loc[pr["merged"], COL], pr.loc[~pr["merged"], COL]
    grupos, pos = [m, c], [1, 2]
    rotulos = [f"Mesclado ({len(m)})", f"Fechado ({len(c)})"]
    # delta e p_Holm (4 metricas, como no 04_estatistica.py)
    ps = []
    for col, _, _ in METRICAS:
        mm, cc = pr.loc[pr["merged"], col].dropna(), pr.loc[~pr["merged"], col].dropna()
        ps.append(stats.mannwhitneyu(mm, cc, alternative="two-sided").pvalue)
    p_holm = multipletests(ps, method="holm")[1][0]
    d = cliffs_delta(m, c)
    nota = f"δ = {virgula(d, 2)}; $p_{{\\mathrm{{Holm}}}}$ = {virgula(p_holm, 3)}"
    fig, ax = plt.subplots(figsize=TAM)
    caixa(ax, grupos, pos, [CLARO, ESCURO], largura=0.45)
    pontos(ax, grupos, pos, rng, meia_largura=0.14)
    zero(ax)
    ax.set_xticks(pos, rotulos)
    ax.set_xlim(0.4, 2.6)
    ax.set_ylim(*YLIM)
    ax.set_yticks(range(YLIM[0], YLIM[1] + 1, 4))
    virgula_y(ax)
    ax.set_ylabel("Δ densidade Pylint (issues/KLOC)", labelpad=1)
    ax.text(0.03, 0.97, nota, transform=ax.transAxes, fontsize=7, va="top", ha="left", zorder=6,
            bbox={"fc": "white", "ec": "none", "alpha": 0.85, "pad": 1.0})
    fig.tight_layout(pad=0.3)
    triangulos(ax, grupos, pos, YLIM, "rq3", rotulos)
    print(f"  [rq3] delta = {d:.4f}; p_Holm = {p_holm:.4f}; anotacao: {nota}")
    salvar(fig, "fig_rq3")


if __name__ == "__main__":
    main()
