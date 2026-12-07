"""Payslip accuracy of the reviewer condition and the code-based update when the company pays in the first week of
the month instead of on the 25th (no model calls).

The payday of tax month M becomes day PAYDAY of month M, so every payslip is scored with the knowledge base as known
on that day. PAYDAY is read from the environment so that the worker processes see the same value.
Usage: PAYDAY=1 python -m v2.harness.payday [workers]
"""
import json
import os
import sys
from datetime import date

from v2.harness import rescore, score

PAYDAY = int(os.environ.get("PAYDAY", "25"))
score.payroll_date = lambda y, m: date(y, m, PAYDAY)

REAL = ["SANSAN", "CENTEX", "TAEKWANG", "AVCO", "WIKA"]
APPROVE = [0, 3]


def main(workers):
    src = rescore.MEASURED / "chains"
    items = [(cid, "code", src, 0, 26) for cid in REAL]
    items += [(cid, "base", src, a, 26) for cid in REAL for a in APPROVE]
    res = {}
    for r in rescore._pmap(rescore._cond_task, items, workers):
        flat = [x for rs in r["rows"].values() for x in rs]
        key = "code" if r["condition"] == "code" else f"reviewer|{r['approve']}"
        res.setdefault(key, {})[r["chain"]] = [sum(x["at_payroll"] for x in flat), len(flat)]
        print(PAYDAY, key, r["chain"], r["seconds"], flush=True)
    out = {"payday": PAYDAY, "raw": res, "summary": {}}
    n = sum(v[1] for v in res["code"].values())
    for a in APPROVE:
        rv = res[f"reviewer|{a}"]
        out["summary"][f"approve_{a}"] = {
            "reviewer": sum(v[0] for v in rv.values()) / n,
            "code": sum(v[0] for v in res["code"].values()) / n,
            "diff": (sum(v[0] for v in rv.values()) - sum(v[0] for v in res["code"].values())) / n,
            "payslips_gained": sum(v[0] for v in rv.values()) - sum(v[0] for v in res["code"].values()),
            "companies_at_or_above": sum(rv[c][0] >= res["code"][c][0] for c in REAL),
            "per_company": {c: [rv[c][0] / rv[c][1], res["code"][c][0] / res["code"][c][1]] for c in REAL}}
    path = rescore.MEASURED.parent / "analysis_rev" / f"payday_{PAYDAY}.json"
    path.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out["summary"], indent=1))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 15)
