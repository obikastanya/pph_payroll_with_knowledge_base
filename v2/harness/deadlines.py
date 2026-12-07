"""Payroll deadlines of the 13 test regulations and the processing time of the system (no model calls).

For a payday on day d of every month, the deadline of a regulation is the first payday on or after both its issue
date and its effective date. The available time is the number of days from issue to that deadline. Paydays on or
after the effective date but before the issue date are months already paid, which a retroactive rule must correct.
A code-based update made L days after issue misses the deadline when issue + L falls after it, because an update
recorded on a payday counts for that payday.

The processing time of a document is read from the model-call log of the five real chains: the relevance call, the three drafts, and the repairs,
which the system calls one after another. It leaves out the time of the deterministic gates.
Usage: python -m v2.harness.deadlines
"""
import json
import re
import statistics
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVENTS = {  # event: (issued, effective), as in Table 4 of the paper
    "E01": ("2023-02-27", "2023-03-01"), "E02": ("2023-06-27", "2023-07-01"), "E03": ("2023-12-27", "2024-01-01"),
    "E04": ("2023-12-29", "2024-01-01"), "E05": ("2024-02-28", "2024-03-01"), "E06": ("2025-02-04", "2025-01-01"),
    "E07": ("2025-02-07", "2025-02-01"), "E08": ("2025-02-27", "2025-03-01"), "E09": ("2025-09-04", "2025-08-01"),
    "E10": ("2025-10-28", "2025-10-01"), "E11": ("2025-12-31", "2026-01-01"), "E12": ("2026-02-25", "2026-03-01"),
    "E13": ("2025-05-22", "2025-01-01")}
PAYDAYS = (25, 1, 7)
CODE_DELAYS = (7, 14, 21, 26, 30, 60, 915)


def paydays(day, start, end):
    y, m = start.year, start.month
    while True:
        p = date(y, m, day)
        if p > end:
            return
        if p >= start:
            yield p
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def deadline_rows(day):
    rows = []
    for ev, (i, e) in EVENTS.items():
        issued, effective = date.fromisoformat(i), date.fromisoformat(e)
        due = next(paydays(day, max(issued, effective), issued + timedelta(days=400)))
        paid = [p for p in paydays(day, effective, issued) if p < issued]
        rows.append({"event": ev, "issued": i, "effective": e, "notice_days": (effective - issued).days,
                     "deadline": due.isoformat(), "available_days": (due - issued).days,
                     "months_already_paid": len(paid),
                     "code_misses": {L: issued + timedelta(days=L) > due for L in CODE_DELAYS}})
    return rows


def processing_time():
    calls = [json.loads(x) for x in (ROOT / "work/measured/calls/chains/calls.jsonl").read_text("utf-8").splitlines()]
    docs = defaultdict(lambda: defaultdict(list))
    for c in calls:
        m = re.match(r"m-chain-(.+?)-(\d\d)-", c["call_id"])
        if m and not m.group(1).startswith("SIM"):
            docs[(m.group(1), m.group(2), c["event"])][c["step"]].append(float(c["seconds"]))
    def minutes(d):
        return sum(sum(v) for v in d.values()) / 60
    allm = sorted(minutes(d) for d in docs.values())
    drafted = sorted(minutes(d) for d in docs.values() if "draft" in d)
    q = lambda xs, p: xs[min(len(xs) - 1, int(p * len(xs)))]
    return {"documents": len(allm), "median_min": statistics.median(allm), "p90_min": q(allm, 0.9),
            "max_min": allm[-1], "drafted": len(drafted), "drafted_median_min": statistics.median(drafted),
            "drafted_p90_min": q(drafted, 0.9), "within_60_min": sum(x <= 60 for x in allm)}


if __name__ == "__main__":
    out = {"deadlines": {}, "summary": {}, "processing": processing_time()}
    for d in PAYDAYS:
        rows = deadline_rows(d)
        av = sorted(r["available_days"] for r in rows)
        out["deadlines"][d] = rows
        out["summary"][d] = {"available_min": av[0], "available_max": av[-1], "available_median": statistics.median(av),
                             "code_misses": {L: sum(r["code_misses"][L] for r in rows) for L in CODE_DELAYS},
                             "retroactive": sum(r["months_already_paid"] > 0 for r in rows),
                             "months_already_paid": sum(r["months_already_paid"] for r in rows)}
    (ROOT / "work/analysis_rev/deadlines.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out["summary"], indent=1))
    print(json.dumps(out["processing"], indent=1))
    for r in out["deadlines"][25]:
        print(r["event"], r["notice_days"], r["available_days"], r["months_already_paid"], r["code_misses"][26])
