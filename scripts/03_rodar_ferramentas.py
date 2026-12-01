"""Passo 3: roda Pylint, Bandit e Radon em cada arquivo (antes e depois).

Le data/manifest.csv; grava
  - data/tool_cache.jsonl      (1 linha por arquivo-versao; permite retomar)
  - data/resultados_arquivos.csv  (tabela achatada)
  - data/mensagens.csv            (cada regra disparada: para a RQ1 "quais problemas")

Uso:
    python scripts/03_rodar_ferramentas.py            # usa todos os nucleos
    python scripts/03_rodar_ferramentas.py --workers 2
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DATA, ROOT, ensure_dirs  # noqa: E402

PYLINTRC = ROOT / "config" / "pylintrc"
CACHE = DATA / "tool_cache.jsonl"
TIMEOUT = 180
lock = threading.Lock()


def run_pylint(path: Path) -> dict:
    cmd = [sys.executable, "-m", "pylint", f"--rcfile={PYLINTRC}", "--output-format=json",
           "--score=n", str(path)]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT, encoding="utf-8",
                           errors="replace")
        msgs = json.loads(p.stdout) if p.stdout.strip() else []
    except subprocess.TimeoutExpired:
        return {"ok": False, "erro": "pylint timeout", "msgs": []}
    except json.JSONDecodeError:
        return {"ok": False, "erro": "pylint saida invalida", "msgs": []}
    fatal = [m for m in msgs if m.get("type") == "fatal" or m.get("message-id") in ("E0001", "F0001")]
    if fatal:
        return {"ok": False, "erro": f"pylint fatal: {fatal[0].get('symbol')}", "msgs": []}
    return {"ok": True, "msgs": [{"id": m["message-id"], "symbol": m["symbol"], "type": m["type"]}
                                 for m in msgs]}


def run_bandit(path: Path) -> dict:
    cmd = [sys.executable, "-m", "bandit", "-f", "json", "-q", str(path)]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT, encoding="utf-8",
                           errors="replace")
        data = json.loads(p.stdout) if p.stdout.strip() else {}
    except subprocess.TimeoutExpired:
        return {"ok": False, "erro": "bandit timeout", "res": []}
    except json.JSONDecodeError:
        return {"ok": False, "erro": "bandit saida invalida", "res": []}
    if data.get("errors"):
        return {"ok": False, "erro": "bandit nao conseguiu ler o arquivo", "res": []}
    return {"ok": True, "res": [{"id": r["test_id"], "symbol": r["test_name"],
                                 "sev": r["issue_severity"]} for r in data.get("results", [])]}


def run_radon(path: Path) -> dict:
    from radon.complexity import cc_visit
    from radon.metrics import mi_visit
    from radon.raw import analyze

    try:
        code = path.read_text(encoding="utf-8", errors="replace")
        raw = analyze(code)
        blocos = cc_visit(code)
        cc = [b.complexity for b in blocos]
        return {"ok": True, "sloc": raw.sloc, "loc": raw.loc, "cc_mean": (sum(cc) / len(cc)) if cc else 0.0,
                "cc_max": max(cc) if cc else 0, "n_blocos": len(cc),
                "mi": mi_visit(code, multi=True)}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "erro": f"radon: {type(exc).__name__}"}


def analisar(pr_id, arquivo, versao, caminho: str) -> dict:
    p = ROOT / caminho
    return {"pr_id": pr_id, "file": arquivo, "version": versao,
            "pylint": run_pylint(p), "bandit": run_bandit(p), "radon": run_radon(p)}


def carregar_cache() -> dict:
    feito = {}
    if CACHE.exists():
        for linha in CACHE.read_text(encoding="utf-8").splitlines():
            if linha.strip():
                r = json.loads(linha)
                feito[(str(r["pr_id"]), r["file"], r["version"])] = r
    return feito


def achatar(resultados: list[dict]) -> None:
    linhas, regras = [], []
    for r in resultados:
        py, bd, rd = r["pylint"], r["bandit"], r["radon"]
        tipos = Counter(m["type"] for m in py.get("msgs", []))
        sev = Counter(x["sev"] for x in bd.get("res", []))
        linhas.append({
            "pr_id": r["pr_id"], "file": r["file"], "version": r["version"],
            "sloc": rd.get("sloc"), "loc": rd.get("loc"),
            "pylint_ok": py["ok"], "pylint_total": len(py.get("msgs", [])),
            "pylint_convention": tipos.get("convention", 0), "pylint_refactor": tipos.get("refactor", 0),
            "pylint_warning": tipos.get("warning", 0), "pylint_error": tipos.get("error", 0),
            "bandit_ok": bd["ok"], "bandit_total": len(bd.get("res", [])),
            "bandit_high": sev.get("HIGH", 0), "bandit_medium": sev.get("MEDIUM", 0),
            "bandit_low": sev.get("LOW", 0),
            "radon_ok": rd["ok"], "cc_mean": rd.get("cc_mean"), "cc_max": rd.get("cc_max"),
            "mi": rd.get("mi"),
            "erro": "; ".join(e for e in (py.get("erro"), bd.get("erro"), rd.get("erro")) if e) or None,
        })
        for m in py.get("msgs", []):
            regras.append({"pr_id": r["pr_id"], "file": r["file"], "version": r["version"],
                           "tool": "pylint", "rule_id": m["id"], "symbol": m["symbol"], "extra": m["type"]})
        for m in bd.get("res", []):
            regras.append({"pr_id": r["pr_id"], "file": r["file"], "version": r["version"],
                           "tool": "bandit", "rule_id": m["id"], "symbol": m["symbol"], "extra": m["sev"]})
    pd.DataFrame(linhas).to_csv(DATA / "resultados_arquivos.csv", index=False)
    pd.DataFrame(regras, columns=["pr_id", "file", "version", "tool", "rule_id", "symbol", "extra"]
                 ).to_csv(DATA / "mensagens.csv", index=False)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=None)
    args = ap.parse_args()
    ensure_dirs()

    m = pd.read_csv(DATA / "manifest.csv")
    m = m[m["error"].isna() | (m["error"] == "")]
    tarefas = []
    for _, r in m.iterrows():
        if isinstance(r["before_path"], str) and r["before_path"]:
            tarefas.append((r["pr_id"], r["file"], "before", r["before_path"]))
        tarefas.append((r["pr_id"], r["file"], "after", r["after_path"]))

    feito = carregar_cache()
    pendentes = [t for t in tarefas if (str(t[0]), t[1], t[2]) not in feito]
    print(f"{len(tarefas)} arquivo-versoes no total; {len(pendentes)} por rodar.")

    with ThreadPoolExecutor(max_workers=args.workers) as ex, open(CACHE, "a", encoding="utf-8") as fh:
        futs = [ex.submit(analisar, *t) for t in pendentes]
        for i, f in enumerate(as_completed(futs), 1):
            res = f.result()
            with lock:
                fh.write(json.dumps(res) + "\n")
                fh.flush()
            feito[(str(res["pr_id"]), res["file"], res["version"])] = res
            if i % 25 == 0 or i == len(futs):
                print(f"  {i}/{len(futs)}", flush=True)

    # so os arquivo-versoes que estao no manifest atual
    chaves = {(str(t[0]), t[1], t[2]) for t in tarefas}
    achatar([v for k, v in feito.items() if k in chaves])
    print("Salvo data/resultados_arquivos.csv e data/mensagens.csv")


if __name__ == "__main__":
    main()
