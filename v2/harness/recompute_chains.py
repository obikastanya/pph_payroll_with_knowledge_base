"""Recompute every chain analysis of the paper from the current chain logs (no model calls), one after another.

    env\\Scripts\\python -m v2.harness.recompute_chains [chain ...]

The chains given (default: AVCO) are rescored, the others reuse their stored payslip rows. Each step writes its
output under v2/work/analysis_rev and its log under v2/work/recompute_<step>.log."""
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PY = str(ROOT / "env" / "Scripts" / "python.exe")
WORK = ROOT / "v2" / "work"


def step(name, args):
    t = time.time()
    with open(WORK / f"recompute_{name}.log", "w", encoding="utf-8") as log:
        code = subprocess.call([PY, "-m", *args], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
    with open(WORK / "recompute_progress.log", "a", encoding="utf-8") as p:
        p.write(f"{time.strftime('%H:%M')} {name} exit {code} in {round(time.time() - t)} s\n")
    if code:
        sys.exit(code)


if __name__ == "__main__":
    only = sys.argv[1:] or ["AVCO"]
    (WORK / "recompute_progress.log").write_text(f"{time.strftime('%H:%M')} start, rescoring {only}\n",
                                                 encoding="utf-8")
    step("chains", ["v2.harness.rescore", "chains", "--workers", "12", "--only", *only])
    step("frozen_h1", ["v2.harness.frozen_h1"])
    step("rootcause", ["v2.harness.rootcause"])
    step("monthly", ["v2.harness.rescore", "monthly"])
    step("affected", ["v2.harness.affected"])
    step("lag", ["v2.harness.rescore", "lag", "--workers", "12"])
    step("curve", ["v2.harness.curve", "12"])
    with open(WORK / "recompute_progress.log", "a", encoding="utf-8") as p:
        p.write(f"{time.strftime('%H:%M')} all done\n")
