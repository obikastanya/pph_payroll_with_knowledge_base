"""H1 over the 48 planned event-chain pairs with the frozen engine's view of the company layer (no model calls).

The frozen engine read the company layer at its latest version whatever the knowledge date was. Its scores were
stored without the pair values, so they are recomputed here with that view (rescore._use_old_view). The other
correction (the lex posterior check) changes no recorded decision and is kept."""
import json
import multiprocessing as mp
import random

from v2.harness import analysis, chain, rescore

REAL = ["SANSAN", "CENTEX", "TAEKWANG", "AVCO", "WIKA"]


def _init():
    rescore._use_old_view()


if __name__ == "__main__":
    rescore._use_old_view()
    src = rescore.MEASURED / "chains"
    logs = {k: v for k, v in rescore._chain_logs(src).items() if k in REAL}
    items = [(cid, cond, src, 0, chain.HR_DAYS) for cid in logs for cond in ("base", "code")]
    with mp.Pool(10, initializer=_init) as p:
        res = {(r["chain"], r["condition"]): r["rows"] for r in p.imap_unordered(rescore._cond_task, items)}
    out, clusters, fixed, total, acc = {}, [], 0, 0, {"base": [0, 0], "code": [0, 0]}
    for cid, log in logs.items():
        c = next(x for x in chain.chains() if x.id == cid)
        wrong = analysis.in_chain_errors(c, log, analysis.panels_of(c))
        cl, un = rescore._clusters(c, res[(cid, "base")], res[(cid, "code")], wrong)
        out[cid] = {"clusters": cl, "unattributed": un}
        for cond in ("base", "code"):
            s = rescore._summ(res[(cid, cond)])
            acc[cond][0] += s["at_payroll"] * s["payslips"]
            acc[cond][1] += s["payslips"]
        total += rescore._summ(res[(cid, "base")])["payslips"]
        fixed += un
        for e, v in cl.items():
            if e.startswith("PKB"):
                fixed += v
            else:
                clusters.append(v)
    rng = random.Random(20261116)
    bs = sorted((sum(rng.choice(clusters) for _ in clusters) + fixed) / total for _ in range(10_000))
    summary = {"pairs": len(clusters), "fixed": fixed, "total": total,
               "diff": (sum(clusters) + fixed) / total, "ci95": [bs[250], bs[9749]],
               "base": acc["base"][0] / acc["base"][1], "code": acc["code"][0] / acc["code"][1]}
    (rescore.MEASURED.parent / "analysis_rev" / "frozen_h1.json").write_text(
        json.dumps({"summary": summary, "chains": out}, indent=1, default=str), encoding="utf-8")
    print(json.dumps(summary, indent=1))
