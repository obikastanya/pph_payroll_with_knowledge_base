"""H1(a) over the 48 planned event-chain pairs for given chain logs (no model calls).

h1(logs, frozen) replays the five real chains under the reviewer condition and the code-based update, attributes the
payslips that the two score differently to event-chain pairs (analysis.in_chain_errors and rescore._clusters), and
returns the pooled difference with a percentile bootstrap over the planned pairs (10,000 resamples, seed 20261116).
frozen=True reads the company layer with the frozen engine's view (rescore._use_old_view)."""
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


