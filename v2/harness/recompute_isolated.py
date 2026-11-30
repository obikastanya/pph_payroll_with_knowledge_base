"""Rescore the isolated units whose run was replaced by the latest runs, then rebuild the isolated report and the gate
ablation (no model calls).

    env\\Scripts\\python -m v2.harness.recompute_isolated [event ...]

Default events: PKB-AVCO-2024 and PKB-SANSAN-2021 of isolated-real-1. Their rows in analysis_rev/scores and
analysis_rev/ablation_rows.jsonl are replaced, every other row is kept."""
import json
import subprocess
import sys

from . import rescore

STAGE = "isolated-real-1"
ROOT = rescore.WORK.parent.parent
PY = str(ROOT / "env" / "Scripts" / "python.exe")

if __name__ == "__main__":
    events = sys.argv[1:] or ["PKB-AVCO-2024", "PKB-SANSAN-2021"]
    path = rescore.OUT / "scores" / f"{STAGE}.jsonl"
    rows = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
    for i, r in enumerate(rows):
        if r["event"] in events:
            _, new = rescore._rescore_task((STAGE, r["event"]))
            print(r["event"], {a: (r[a], new[a]) for a in ("outcome", "B2", "B3", "B4", "top")}, flush=True)
            rows[i] = new
    path.write_text("".join(json.dumps(r, ensure_ascii=False, default=str) + "\n" for r in rows), encoding="utf-8")
    abl = rescore.OUT / "ablation_rows.jsonl"
    kept = [x for x in abl.read_text(encoding="utf-8").splitlines()
            if x.strip() and not (json.loads(x)["stage"] == STAGE and json.loads(x)["event"] in events)]
    abl.write_text("".join(x + "\n" for x in kept), encoding="utf-8")
    for what in ("report", "ablation"):
        code = subprocess.call([PY, "-m", "v2.harness.rescore", what, "--workers", "4"], cwd=ROOT)
        if code:
            sys.exit(code)
