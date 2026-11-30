"""Recheck (v2/harness/recheck.py) of the results that the latest runs put in place, merged into the stored recheck.

    env\\Scripts\\python -m v2.harness.recheck_latest [--workers N]

Rechecks every step of the chain of Company D, step 0 of the chains of Companies A and B, and the isolated units
PKB-AVCO-2024 and PKB-SANSAN-2021, replaces their rows in v2/work/recheck/recheck.jsonl, and rewrites recheck.json."""
import argparse
import json
import multiprocessing as mp

from . import chain
from .measure import MEASURED
from .recheck import OUT, _run

LATEST_ISOLATED = [("isolated-real-1", "PKB-AVCO-2024"), ("isolated-real-1", "PKB-SANSAN-2021")]


def tasks():
    d = next(x for x in chain.chains() if x.id == "AVCO")
    return ([("AVCO", r["k"]) for r in chain.load(MEASURED / "chains", d)] + [("CENTEX", 0), ("SANSAN", 0)]
            + LATEST_ISOLATED)


def key(r):
    return (r.get("stage") or r.get("chain"), r.get("unit") if "unit" in r else r.get("k"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=12)
    a = ap.parse_args()
    todo = tasks()
    with mp.Pool(a.workers) as p:
        new = list(p.imap_unordered(_run, todo, chunksize=1))
    fresh = {key(r): r for r in new}
    rows = [json.loads(x) for x in (OUT / "recheck.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    rows = [fresh.pop(key(r), r) for r in rows] + list(fresh.values())
    (OUT / "recheck.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False, default=str) + "\n" for r in rows),
                                       encoding="utf-8")
    summary = {"tasks": len(rows),
               "errors": [r for r in rows if r.get("error")],
               "gate_diff": [r for r in rows if r.get("gate_diff")],
               "selection_diff": [r for r in rows if r.get("selection_diff")],
               "view_diff": [r for r in rows if r.get("view_diff")],
               "warning_only": sum(bool(r.get("warning_diff")) for r in rows)}
    (OUT / "recheck.json").write_text(json.dumps(summary, indent=1, default=str, ensure_ascii=False), encoding="utf-8")
    print("rechecked", len(new), json.dumps([{k: r.get(k) for k in ("chain", "stage", "k", "unit", "gate_diff",
                                                                    "selection_diff", "view_diff", "error")}
                                             for r in new if r.get("gate_diff") or r.get("selection_diff")
                                             or r.get("error") or r.get("view_diff")], default=str))
    print(json.dumps({k: (len(v) if isinstance(v, list) else v) for k, v in summary.items()}))
