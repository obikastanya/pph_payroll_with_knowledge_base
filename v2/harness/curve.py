"""Pooled payslip accuracy difference against the delay of code and engineer, day by day around the payroll
dates, and the effect of detecting the incomplete agreement of Company D after k payroll cycles (no model calls)."""
import json
import multiprocessing as mp
import sys

from v2.harness import analysis, chain, gold, rescore

REAL = ["SANSAN", "CENTEX", "TAEKWANG", "AVCO", "WIKA"]
DAYS = [0, 5, 10, 14, 18, 21, 23, 24, 25, 26, 27, 28, 29, 30, 31, 33, 35, 40, 45, 50, 60]
DETECT = [30, 91, 182]          # the engineer notices the incomplete agreement after about 1, 3, and 6 payrolls
SRC = rescore.MEASURED / "chains"


def _flat(rows):
    flat = [x for rs in rows.values() for x in rs]
    return sum(x["at_payroll"] for x in flat), len(flat)


def curve_task(args):
    cid, cond, days = args
    r = rescore._cond_task((cid, cond, SRC, 0, days))
    return cid, cond, days, _flat(r["rows"])


def detect_task(k):
    c = next(x for x in chain.chains() if x.id == "AVCO")
    log = chain.load(SRC, c)
    kbs = rescore.replay(c, log, "base", 0, chain.HR_DAYS)
    ev = next(s.event for s in chain.stream(c.members, c.start) if s.event.id == "PKB-AVCO-2024")
    kbs["AVCO"] = chain.lenient(kbs["AVCO"], chain.shifted(gold.delta(ev.gold), k), f"DETECT-{k}")
    rows = rescore.accuracy_rows(c, kbs, analysis.panels_of(c))
    return k, _flat(rows)


if __name__ == "__main__":
    items = [(cid, cond, d) for d in DAYS for cid in REAL for cond in ("base", "code")]
    with mp.Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 20) as p:
        det = p.map_async(detect_task, DETECT)
        res = {}
        for cid, cond, d, v in p.imap_unordered(curve_task, items):
            res[(cid, cond, d)] = v
            print(cid, cond, d, flush=True)
        det = det.get()
    out = {"curve": {}, "detect": {}}
    for d in DAYS:
        b = {c: res[(c, "base", d)] for c in REAL}
        k = {c: res[(c, "code", d)] for c in REAL}
        n = sum(v[1] for v in b.values())
        nD = sum(v[1] for c, v in b.items() if c != "AVCO")
        out["curve"][d] = {"diff": (sum(v[0] for v in b.values()) - sum(v[0] for v in k.values())) / n,
                           "diff_without_D": (sum(v[0] for c, v in b.items() if c != "AVCO")
                                              - sum(v[0] for c, v in k.items() if c != "AVCO")) / nD,
                           "ahead": sum(b[c][0] >= k[c][0] for c in REAL)}
    for kdays, v in det:
        out["detect"][kdays] = {"AVCO_correct": v[0], "AVCO_payslips": v[1]}
    (rescore.MEASURED.parent / "analysis_rev" / "curve.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))
