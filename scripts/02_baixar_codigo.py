"""Passo 2: para cada PR da amostra, baixa o arquivo .py COMPLETO antes e depois do PR.

- "Depois": arquivo no commit final do PR (head.sha).
- "Antes": arquivo no merge-base (ponto em que o PR saiu da branch principal).

Precisa de um token do GitHub em .env (GITHUB_TOKEN=...). Pode ser interrompido e rodado de novo:
o que ja foi baixado nao e baixado outra vez.

Uso:
    python scripts/02_baixar_codigo.py --limit 20      # piloto
    python scripts/02_baixar_codigo.py                 # amostra inteira

Saida: data/code/<pr_id>/{before,after}/... e data/manifest.csv
"""
from __future__ import annotations

import argparse
import csv
import os
import sys
import time
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import CODE, DATA, ROOT, ensure_dirs  # noqa: E402

API = "https://api.github.com"
RAW_URL = "https://raw.githubusercontent.com"
MAX_BYTES = 300_000  # ignora arquivos gigantes (Pylint fica lento)
MAX_FILES_LISTED = 300

MANIFEST_FIELDS = ["pr_id", "owner", "repo", "number", "file", "status", "before_path",
                   "after_path", "merge_base", "head_sha", "error"]


class Gh:
    def __init__(self, token: str | None):
        self.s = requests.Session()
        self.s.headers.update({"Accept": "application/vnd.github+json",
                               "User-Agent": "agentic-pr-quality-study"})
        if token:
            self.s.headers["Authorization"] = f"Bearer {token}"

    def get(self, url: str, **kw) -> requests.Response:
        for tentativa in range(5):
            r = self.s.get(url, timeout=60, **kw)
            if r.status_code in (403, 429) and ("rate limit" in r.text.lower() or
                                                r.headers.get("X-RateLimit-Remaining") == "0"):
                reset = int(r.headers.get("X-RateLimit-Reset", time.time() + 60))
                espera = max(reset - time.time(), 5) + 2
                print(f"  limite da API atingido; esperando {espera:.0f}s...", flush=True)
                time.sleep(min(espera, 3700))
                continue
            if r.status_code >= 500:
                time.sleep(2 ** tentativa)
                continue
            return r
        return r

    def raw(self, owner: str, repo: str, sha: str, path: str) -> bytes | None:
        r = self.get(f"{RAW_URL}/{owner}/{repo}/{sha}/{path}")
        return r.content if r.status_code == 200 else None


def safe(path: str) -> str:
    return path.replace("/", "__")


def processar_pr(gh: Gh, row: pd.Series, writer: csv.DictWriter) -> None:
    owner, repo, number, pr_id = row["owner"], row["repo"], int(row["number"]), row["pr_id"]
    base = {"pr_id": pr_id, "owner": owner, "repo": repo, "number": number}

    def falha(msg: str, **extra):
        writer.writerow({**base, "error": msg, **extra})

    r = gh.get(f"{API}/repos/{owner}/{repo}/pulls/{number}")
    if r.status_code != 200:
        return falha(f"pulls HTTP {r.status_code}")
    info = r.json()
    head, base_sha = info["head"]["sha"], info["base"]["sha"]

    merge_base = base_sha
    rc = gh.get(f"{API}/repos/{owner}/{repo}/compare/{base_sha}...{head}")
    if rc.status_code == 200:
        merge_base = rc.json().get("merge_base_commit", {}).get("sha", base_sha)

    arquivos, pagina = [], 1
    while len(arquivos) < MAX_FILES_LISTED:
        rf = gh.get(f"{API}/repos/{owner}/{repo}/pulls/{number}/files",
                    params={"per_page": 100, "page": pagina})
        if rf.status_code != 200:
            return falha(f"files HTTP {rf.status_code}", merge_base=merge_base, head_sha=head)
        lote = rf.json()
        arquivos += lote
        if len(lote) < 100:
            break
        pagina += 1

    py = [f for f in arquivos if f["filename"].endswith(".py")
          and f["status"] in ("modified", "added", "renamed", "changed")]
    if not py:
        return falha("sem arquivos .py", merge_base=merge_base, head_sha=head)

    for f in py:
        nome, status = f["filename"], f["status"]
        antes_nome = f.get("previous_filename", nome)
        reg = {**base, "file": nome, "status": status, "merge_base": merge_base, "head_sha": head}
        pasta = CODE / str(pr_id)
        p_after = pasta / "after" / safe(nome)
        p_before = pasta / "before" / safe(nome)

        if not p_after.exists():
            conteudo = gh.raw(owner, repo, head, nome)
            if conteudo is None:
                writer.writerow({**reg, "error": "after indisponivel"})
                continue
            if len(conteudo) > MAX_BYTES:
                writer.writerow({**reg, "error": "arquivo grande demais"})
                continue
            p_after.parent.mkdir(parents=True, exist_ok=True)
            p_after.write_bytes(conteudo)

        before_ok = ""
        if status != "added":
            if not p_before.exists():
                conteudo = gh.raw(owner, repo, merge_base, antes_nome)
                if conteudo is None:
                    writer.writerow({**reg, "after_path": str(p_after.relative_to(ROOT)),
                                     "error": "before indisponivel"})
                    continue
                p_before.parent.mkdir(parents=True, exist_ok=True)
                p_before.write_bytes(conteudo)
            before_ok = str(p_before.relative_to(ROOT))

        writer.writerow({**reg, "before_path": before_ok,
                         "after_path": str(p_after.relative_to(ROOT)), "error": ""})


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None, help="so os N primeiros PRs (piloto)")
    args = ap.parse_args()
    ensure_dirs()

    try:
        from dotenv import load_dotenv
        load_dotenv(ROOT / ".env")
    except ImportError:
        pass
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        print("AVISO: sem GITHUB_TOKEN no .env; o limite sera de 60 requisicoes/hora.")

    amostra = pd.read_csv(DATA / "amostra.csv")
    if args.limit:
        amostra = amostra.head(args.limit)

    manifest = DATA / "manifest.csv"
    ja_feitos = set()
    if manifest.exists():
        ja_feitos = set(pd.read_csv(manifest)["pr_id"].astype(str))
    novo = not manifest.exists()

    gh = Gh(token)
    with open(manifest, "a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=MANIFEST_FIELDS)
        if novo:
            w.writeheader()
        for i, (_, row) in enumerate(amostra.iterrows(), 1):
            if str(row["pr_id"]) in ja_feitos:
                continue
            print(f"[{i}/{len(amostra)}] {row['owner']}/{row['repo']}#{row['number']}", flush=True)
            try:
                processar_pr(gh, row, w)
            except Exception as exc:  # noqa: BLE001
                w.writerow({"pr_id": row["pr_id"], "owner": row["owner"], "repo": row["repo"],
                            "number": row["number"], "error": f"excecao: {exc}"})
            fh.flush()

    m = pd.read_csv(manifest)
    print("\nResumo do manifest:")
    print("  linhas:", len(m), "| com sucesso:", int((m["error"].isna() | (m["error"] == "")).sum()))
    print(m["error"].fillna("ok").replace("", "ok").value_counts().head(10))


if __name__ == "__main__":
    main()
