"""Funções compartilhadas pelos scripts do pipeline."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RAW = DATA / "raw"
CODE = DATA / "code"
RESULTADOS = ROOT / "resultados"
FIGURAS = ROOT / "figures"

PR_URL_RE = re.compile(r"github\.com/(?P<owner>[^/]+)/(?P<repo>[^/]+)/pull/(?P<number>\d+)")
API_REPO_RE = re.compile(r"repos/(?P<owner>[^/]+)/(?P<repo>[^/?#]+)")


def ensure_dirs() -> None:
    for d in (DATA, RAW, CODE, RESULTADOS, FIGURAS):
        d.mkdir(parents=True, exist_ok=True)


def parse_repo(html_url: str | None, repo_url: str | None, number) -> tuple[str, str, int] | None:
    """Extrai (owner, repo, number) do html_url do PR ou, se faltar, do repo_url + number."""
    if isinstance(html_url, str):
        m = PR_URL_RE.search(html_url)
        if m:
            return m["owner"], m["repo"], int(m["number"])
    if isinstance(repo_url, str) and number is not None:
        m = API_REPO_RE.search(repo_url)
        if m:
            return m["owner"], m["repo"], int(number)
    return None


def pick_col(df, candidates: list[str], what: str) -> str:
    """Escolhe a primeira coluna existente; se nenhuma existir, mostra as colunas e falha."""
    for c in candidates:
        if c in df.columns:
            return c
    raise SystemExit(
        f"Nao achei a coluna de '{what}'. Tentei: {candidates}.\n"
        f"Colunas disponiveis: {list(df.columns)}\n"
        f"Ajuste a lista de candidatos em scripts/common.py ou no script."
    )
