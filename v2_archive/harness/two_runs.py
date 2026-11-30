"""H1(a) under the two observed outcomes of the Company D labor agreement (no model calls).

The agreement was drafted in two independent runs on the same base: in the chain one short draft passed and its
incomplete update was approved, in isolated run 1 the system abstained. This replays the Company D chain with each
outcome at step 0 (an abstention: the engineer writes the reference 26 days after issue), the other chains as
logged, and computes the pooled difference with the bootstrap over the 48 planned pairs of frozen_h1.py, for the
frozen view of the company layer and for the corrected engine.

    env\\Scripts\\python -m v2.harness.two_runs
"""
import json
import multiprocessing as mp
import random

from v2.harness import analysis, chain, rescore

REAL = ["SANSAN", "CENTEX", "TAEKWANG", "AVCO", "WIKA"]
_CORRECTED_VIEW = rescore.kbmod.View._visible


def _task(args):
    cid, cond, log, frozen = args
    if frozen:
        rescore._use_old_view()
    c = next(x for x in chain.chains() if x.id == cid)
    if cond == "code":
        log = [{"event": s.event.id, "instance": s.instance, "delta": None} for s in chain.stream(c.members, c.start)]
    rows = rescore.accuracy_rows(c, rescore.replay(c, log, cond), analysis.panels_of(c))
    return cid, cond, rows


def h1(logs, frozen):
    items = [(cid, cond, logs[cid], frozen) for cid in REAL for cond in ("base", "code")]
    with mp.Pool(10) as p:
        res = {(cid, cond): rows for cid, cond, rows in p.map(_task, items)}
    if frozen:
        rescore._use_old_view()
    else:
        rescore.kbmod.View._visible = _CORRECTED_VIEW
    clusters, fixed, total, acc = [], 0, 0, {"base": [0, 0], "code": [0, 0]}
    per = {}
    for cid in REAL:
        c = next(x for x in chain.chains() if x.id == cid)
        wrong = analysis.in_chain_errors(c, logs[cid], analysis.panels_of(c))
        cl, un = rescore._clusters(c, res[(cid, "base")], res[(cid, "code")], wrong)
        for cond in ("base", "code"):
            s = rescore._summ(res[(cid, cond)])
            acc[cond][0] += s["at_payroll"] * s["payslips"]
            acc[cond][1] += s["payslips"]
        sb = rescore._summ(res[(cid, "base")])
        total += sb["payslips"]
        per[cid] = {"base": round(sb["at_payroll"], 4), "code": round(rescore._summ(res[(cid, "code")])["at_payroll"], 4)}
        fixed += un
        for e, v in cl.items():
            if e.startswith("PKB"):
                fixed += v
            else:
                clusters.append(v)
    rng = random.Random(20261116)
    bs = sorted((sum(rng.choice(clusters) for _ in clusters) + fixed) / total for _ in range(10_000))
    return {"pairs": len(clusters), "fixed": fixed, "total": total, "diff": round((sum(clusters) + fixed) / total, 4),
            "ci95": [round(bs[250], 4), round(bs[9749], 4)], "base": round(acc["base"][0] / acc["base"][1], 4),
            "code": round(acc["code"][0] / acc["code"][1], 4), "per_company": per}


if __name__ == "__main__":
    src = rescore.MEASURED / "chains"
    logs = {cid: chain.load(src, next(x for x in chain.chains() if x.id == cid)) for cid in REAL}
    abstained = {**logs, "AVCO": json.loads(json.dumps(logs["AVCO"]))}
    assert abstained["AVCO"][0]["event"] == "PKB-AVCO-2024"
    abstained["AVCO"][0]["delta"] = None
    import sys
    only = set(sys.argv[1:])           # e.g. abstained_corrected; none = all four
    path = rescore.MEASURED.parent / "analysis_rev" / "two_runs.json"
    out = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    for name, lg in (("proposed", logs), ("abstained", abstained)):
        for view, frozen in (("frozen", True), ("corrected", False)):
            if only and f"{name}_{view}" not in only:
                continue
            out[f"{name}_{view}"] = h1(lg, frozen)
            print(name, view, json.dumps({k: v for k, v in out[f"{name}_{view}"].items() if k != "per_company"}),
                  flush=True)
            path.write_text(json.dumps(out, indent=1), encoding="utf-8")
