"""Attribution of the payslips that the reviewer condition and the code-based update score differently, with the
wrongly updated events taken from the check of the silent errors against the provision text instead of the
comparison rule (no model calls). Five chained cases in which the reference update could not be applied on the
system's own earlier rules are not counted as wrong; their payslips then belong to the earlier root cause."""
import json
from collections import Counter

from v2.harness import analysis as A, chain, score

REAL = ["SANSAN", "CENTEX", "TAEKWANG", "AVCO", "WIKA"]
CHECKED = {"SANSAN": {"E06"}, "CENTEX": {"E11"}, "TAEKWANG": {"E06", "E11"}, "AVCO": {"PKB-AVCO-2024"}, "WIKA": set()}


def attribute(c, base, code, wrong):
    steps = A._steps(c)
    contrib, un = Counter(), 0
    for m, rows in base.items():
        cmap = {A._key(r): r for r in code[m]}
        for r in rows:
            a, b = r["at_payroll"], cmap[A._key(r)]["at_payroll"]
            if a == b:
                continue
            pay = score.payroll_date(r["year"], r["month"])
            if a and not b:
                owner = A.window_owner(steps, m, pay)
            else:
                cands = [ev.id for ev, t in steps if m in t and ev.issued <= pay and ev.id in wrong]
                owner = cands[-1] if cands else None
            if owner is None:
                un += 1 if a else -1
            else:
                contrib[owner] += 1 if a else -1
    return contrib, un


if __name__ == "__main__":
    rows = json.loads((A.WORK / "analysis_rev" / "chains_rows.json").read_text(encoding="utf-8"))
    rep = json.loads((A.WORK / "analysis_rev" / "chains.json").read_text(encoding="utf-8"))["chains"]
    out = {}
    for cid in REAL:
        c = [x for x in chain.chains() if x.id == cid][0]
        base, code = rows[f"{cid}|base"], rows[f"{cid}|code"]
        orig, u0 = attribute(c, base, code, set(rep[cid]["in_chain_errors"]))
        new, u1 = attribute(c, base, code, CHECKED[cid])
        out[cid] = {"comparison_rule": {k: v for k, v in orig.items() if v}, "unattributed_rule": u0,
                    "checked": {k: v for k, v in new.items() if v}, "unattributed_checked": u1}
    (A.WORK / "analysis_rev" / "rootcause.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))
