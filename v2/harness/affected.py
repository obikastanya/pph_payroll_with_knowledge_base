"""Payslip accuracy restricted to the employee-months that some document changed (no model calls).

An employee-month is affected when its reference payslip differs from the payslip of the knowledge base at
installation, so the months that no document touched leave the comparison."""
import json
import sys
from multiprocessing import Pool

from v2.harness import analysis as A, chain

REAL = ["SANSAN", "CENTEX", "TAEKWANG", "AVCO", "WIKA"]


def _key(r):
    return json.dumps({k: v for k, v in r.items() if k not in ("at_payroll", "at_end")}, sort_keys=True, default=str)


def one(cid):
    c = [x for x in chain.chains() if x.id == cid][0]
    log = chain.load(A.MEASURED / "chains", c)
    panels = A.panels_of(c)
    empty = [{"event": r["event"], "instance": r["instance"], "delta": None} for r in log]
    still = chain.accuracy(c, chain.replay(c, empty, "none"), panels)
    base = chain.accuracy(c, chain.replay(c, log, "base"), panels)
    code = chain.accuracy(c, chain.replay(c, empty, "code"), panels)
    out = {"payslips": 0, "affected": 0, "base": 0, "code": 0}
    for m in still:
        s = {_key(r): r for r in still[m]}
        b = {_key(r): r for r in base[m]}
        k = {_key(r): r for r in code[m]}
        for key, r in s.items():
            out["payslips"] += 1
            if r["at_end"] and r["at_payroll"]:
                continue
            out["affected"] += 1
            out["base"] += bool(b[key]["at_payroll"])
            out["code"] += bool(k[key]["at_payroll"])
    return cid, out


if __name__ == "__main__":
    with Pool(5) as p:
        res = dict(p.map(one, REAL))
    tot = {k: sum(v[k] for v in res.values()) for k in ("payslips", "affected", "base", "code")}
    res["pooled"] = tot
    for v in res.values():
        v["base_acc"] = v["base"] / v["affected"] if v["affected"] else None
        v["code_acc"] = v["code"] / v["affected"] if v["affected"] else None
    A.OUT.mkdir(parents=True, exist_ok=True)
    path = A.OUT.parent / "analysis_rev" / "affected.json"
    path.write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))
