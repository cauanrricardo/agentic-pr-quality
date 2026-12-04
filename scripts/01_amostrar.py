"""Passo 1: carrega o AIDev (subconjunto curado) e sorteia a amostra de PRs com arquivos Python.

Uso:
    python scripts/01_amostrar.py --per-agent 80 --seed 20261201
    python scripts/01_amostrar.py --local-dir caminho/dos/parquets   # se ja baixou os arquivos

Saida: data/amostra.csv (uma linha por PR sorteado).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import RAW, DATA, ensure_dirs, parse_repo, pick_col  # noqa: E402

REPO_ID = "hao-li/AIDev"


def load_table(name: str, local_dir: Path | None, columns: list[str] | None = None) -> pd.DataFrame:
    """Le <name>.parquet do Hugging Face (ou de uma pasta local).

    `columns` limita as colunas lidas (pr_commit_details tem ~12 GB por causa de `patch`).
    """
    fname = f"{name}.parquet"
    if local_dir is not None:
        return pd.read_parquet(local_dir / fname, columns=columns)
    from huggingface_hub import HfApi, hf_hub_download

    try:
        path = hf_hub_download(REPO_ID, fname, repo_type="dataset", local_dir=RAW)
    except Exception as exc:  # noqa: BLE001
        files = HfApi().list_repo_files(REPO_ID, repo_type="dataset")
        raise SystemExit(
            f"Nao consegui baixar {fname} ({exc}).\nArquivos do dataset:\n  " + "\n  ".join(files)
        )
    return pd.read_parquet(path, columns=columns)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-agent", type=int, default=80, help="PRs por agente (estratificado)")
    ap.add_argument("--seed", type=int, required=True, help="semente do sorteio (anote no artigo)")
    ap.add_argument("--max-py-files", type=int, default=15, help="descarta PRs com mais .py que isso")
    ap.add_argument("--closed-quota", type=int, default=0,
                    help="se >0, garante ate N PRs fechados-sem-merge por agente")
    ap.add_argument("--local-dir", type=Path, default=None)
    args = ap.parse_args()
    ensure_dirs()

    pr = load_table("pull_request", args.local_dir)
    # so as colunas usadas abaixo; ler tudo (com `patch`) estoura a RAM
    det = load_table("pr_commit_details", args.local_dir, columns=["pr_id", "filename", "status"])
    print("Colunas pull_request:", list(pr.columns))
    print("Colunas pr_commit_details:", list(det.columns))

    c_id = pick_col(pr, ["id", "pr_id"], "id do PR")
    c_agent = pick_col(pr, ["agent", "agent_name"], "agente")
    c_state = pick_col(pr, ["state"], "estado do PR")
    c_merged = pick_col(pr, ["merged_at"], "data de merge")
    c_html = "html_url" if "html_url" in pr.columns else None
    c_repo = "repo_url" if "repo_url" in pr.columns else None
    c_num = "number" if "number" in pr.columns else None

    d_pr = pick_col(det, ["pr_id"], "id do PR em pr_commit_details")
    d_file = pick_col(det, ["filename", "file_path", "path"], "nome do arquivo")
    d_status = "status" if "status" in det.columns else None

    # PRs ja finalizados (fechados ou mesclados); abertos nao servem para RQ3
    pr = pr[pr[c_state].astype(str).str.lower() != "open"].copy()
    pr["merged"] = pr[c_merged].notna()

    # arquivos .py alterados (ignora removidos)
    py = det[det[d_file].astype(str).str.endswith(".py")]
    if d_status:
        py = py[py[d_status].astype(str).str.lower() != "removed"]
    n_py = py.groupby(d_pr)[d_file].nunique().rename("n_py_files")
    pr = pr.merge(n_py, left_on=c_id, right_index=True, how="inner")
    pr = pr[(pr["n_py_files"] >= 1) & (pr["n_py_files"] <= args.max_py_files)]
    if pr.empty:
        raise SystemExit(
            "Nenhum PR com arquivo .py apos juntar as tabelas. Confira se pull_request.id "
            f"casa com pr_commit_details.pr_id.\nExemplo de ids: {list(det[d_pr].head(3))} (details) "
            "x ids de pull_request acima.")

    # owner/repo/number
    parsed = pr.apply(
        lambda r: parse_repo(r[c_html] if c_html else None, r[c_repo] if c_repo else None,
                             r[c_num] if c_num else None), axis=1)
    pr = pr[parsed.notna()].copy()
    parsed = parsed[parsed.notna()]
    pr["owner"] = parsed.map(lambda t: t[0])
    pr["repo"] = parsed.map(lambda t: t[1])
    pr["number"] = parsed.map(lambda t: t[2])

    print("\nPRs elegiveis (Python, finalizados) por agente e merge:")
    print(pr.groupby([c_agent, "merged"]).size().unstack(fill_value=0))

    partes = []
    for agent, g in pr.groupby(c_agent):
        g = g.sample(frac=1, random_state=args.seed)  # embaralha de forma reprodutivel
        if args.closed_quota > 0:
            fechados = g[~g["merged"]].head(args.closed_quota)
            resto = g.drop(fechados.index).head(max(args.per_agent - len(fechados), 0))
            sel = pd.concat([fechados, resto])
        else:
            sel = g.head(args.per_agent)
        if len(sel) < args.per_agent:
            print(f"AVISO: {agent} tem so {len(sel)} PRs elegiveis (pedido: {args.per_agent})")
        partes.append(sel)
    amostra = pd.concat(partes)

    out = amostra[[c_id, "number", "owner", "repo", c_agent, c_state, "merged", "n_py_files"]
                  + ([c_html] if c_html else [])].rename(
        columns={c_id: "pr_id", c_agent: "agent", c_state: "state"})
    out = out.assign(_o=out.groupby("agent").cumcount()).sort_values(["_o", "agent"]).drop(columns="_o")
    out.to_csv(DATA / "amostra.csv", index=False)
    print(f"\nSalvo data/amostra.csv com {len(out)} PRs (semente={args.seed})")
    print(out.groupby(["agent", "merged"]).size().unstack(fill_value=0))


if __name__ == "__main__":
    main()
