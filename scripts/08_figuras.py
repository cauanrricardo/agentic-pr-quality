"""Passo 8: figuras do artigo (largura de uma coluna, 3,4 x 2,6 pol, 300 dpi).

Sem rede e sem ferramentas externas: usa so data/pr_nivel.csv. Boxplots sem outliers
(whiskers = 1,5 x IQR); as legendas do artigo devem dizer isso.

Uso:
    python scripts/08_figuras.py

Saida: figures/fig_rq1.png, figures/fig_rq2.png, figures/fig_rq3.png
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib import cbook  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DATA, FIGURAS, ensure_dirs  # noqa: E402

TAM = (3.4, 2.6)
DPI = 300
YLIM_RQ2 = (-12, 8)  # inclui o Q1 do Codex (-11,5)
YLIM_RQ3 = (-8, 8)
COL = "d_pylint_dens"
ROTULO = {"Claude_Code": "Claude\nCode", "Copilot": "Copilot", "Cursor": "Cursor",
          "Devin": "Devin", "Google_Jules": "Jules", "OpenAI_Codex": "Codex"}
METRICAS = [("d_pylint_dens", "Δ Pylint\n(issues/KLOC)"),
            ("d_bandit_dens", "Δ Bandit\n(issues/KLOC)"),
            ("d_cc_mean", "Δ CC média"),
            ("d_mi", "Δ MI")]

plt.rcParams.update({
    "font.size": 8, "axes.labelsize": 8, "xtick.labelsize": 8, "ytick.labelsize": 8,
    "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
    "boxplot.boxprops.linewidth": 0.8, "boxplot.whiskerprops.linewidth": 0.8,
    "boxplot.capprops.linewidth": 0.8, "boxplot.medianprops.linewidth": 1.2,
    "boxplot.medianprops.color": "tab:red",
})


def caixa(ax, grupos: list[pd.Series], largura: float = 0.6) -> None:
    ax.boxplot(grupos, showfliers=False, widths=largura, patch_artist=True,
               boxprops={"facecolor": "#dddddd"})


def zero(ax) -> None:
    ax.axhline(0, ls="--", c="gray", lw=0.7, zorder=0)


def cortes(nome: str, grupos: dict[str, pd.Series], lim: tuple[float, float]) -> None:
    """Imprime quantos whiskers ficam fora do eixo y (para conferir/descrever na legenda)."""
    for rot, s in grupos.items():
        st = cbook.boxplot_stats(s.dropna())[0]
        fora = [f"{v:.1f}" for v in (st["whislo"], st["whishi"]) if not lim[0] <= v <= lim[1]]
        if fora:
            print(f"  [{nome}] whisker cortado em {rot.replace(chr(10), ' ')}: {', '.join(fora)}")


def salvar(fig, nome: str) -> None:
    fig.savefig(FIGURAS / nome, dpi=DPI)
    plt.close(fig)
    print(f"Salvo figures/{nome}")


def main() -> None:
    ensure_dirs()
    pr = pd.read_csv(DATA / "pr_nivel.csv", dtype={"pr_id": str})
    pr["merged"] = pr["merged"].astype(bool)

    # --- fig_rq1: 4 metricas, 2x2, eixo y proprio ---
    fig, axs = plt.subplots(2, 2, figsize=TAM)
    for ax, (col, rot) in zip(axs.ravel(), METRICAS):
        s = pr[col].dropna()
        caixa(ax, [s], largura=0.5)
        zero(ax)
        ax.set_ylabel(rot, labelpad=1)
        ax.set_xticks([])
        print(f"  [rq1] {col}: ylim = ({ax.get_ylim()[0]:.3f}, {ax.get_ylim()[1]:.3f})")
    fig.tight_layout(pad=0.3, w_pad=0.6, h_pad=0.6)
    salvar(fig, "fig_rq1.png")

    # --- fig_rq2: Pylint por agente, ordenado pela mediana ---
    ordem = pr.groupby("agent")[COL].median().sort_values().index.tolist()
    grupos = {ROTULO[a]: pr.loc[pr["agent"] == a, COL] for a in ordem}
    fig, ax = plt.subplots(figsize=TAM)
    caixa(ax, list(grupos.values()))
    zero(ax)
    ax.set_xticks(range(1, len(grupos) + 1), list(grupos))
    ax.set_ylim(*YLIM_RQ2)
    ax.set_ylabel("Δ densidade Pylint (issues/KLOC)", labelpad=1)
    fig.tight_layout(pad=0.3)
    salvar(fig, "fig_rq2.png")
    print(f"  [rq2] ordem por mediana: {ordem}")
    cortes("rq2", grupos, YLIM_RQ2)

    # --- fig_rq3: Pylint mesclado x fechado ---
    m, c = pr.loc[pr["merged"], COL], pr.loc[~pr["merged"], COL]
    grupos = {f"Mesclado ({len(m)})": m, f"Fechado ({len(c)})": c}
    fig, ax = plt.subplots(figsize=TAM)
    caixa(ax, list(grupos.values()), largura=0.45)
    zero(ax)
    ax.set_xticks([1, 2], list(grupos))
    ax.set_ylim(*YLIM_RQ3)
    ax.set_ylabel("Δ densidade Pylint (issues/KLOC)", labelpad=1)
    fig.tight_layout(pad=0.3)
    salvar(fig, "fig_rq3.png")
    cortes("rq3", grupos, YLIM_RQ3)


if __name__ == "__main__":
    main()
