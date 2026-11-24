"""Fresh late-upload scenarios for the corrected engine (no model calls), added for the review of 24 Nov 2026.

The corrected engine had been checked only on the 108 late-upload scenarios that exposed the fault of the frozen
engine. These scenarios were not used before: every company document of the real and fictional companies with a
reference update (except the 2024 agreement of Company B at lags 1-3, already reported), uploaded 1 to 6 months late,
and the five retroactive regulations at lags 4 to 6. Each scenario records the reference update on the upload day and
checks that every result as known on the day before the upload is unchanged (the earlier payroll stays
reproducible), and counts the paid employee-months that the recalculation report corrects.

    env\\Scripts\\python -m v2.harness.fresh_late
"""
import json
from collections import Counter

from . import gold, instances, units
from .isolated import set_dictionary
from .late import RETROACTIVE
from .recheck import pool
from .rescore import MEASURED, _late_one, _pmap

COMPANY_LAGS = (1, 2, 3, 4, 5, 6)
REG_LAGS = (4, 5, 6)


def _company_units():
    return {u.event.id: u for u in units.company_units(list(instances.REAL) + instances.fictional()
                                                       + instances.fictional(instances.FICTIONAL_DEV))}


def _task(args):
    kind, eid, lag = args
    if kind == "reg":
        u = pool("real")[eid]
        row = _late_one(gold.base_before(u.event), gold.delta(u.event.gold), None, u.event, u.cases, lag)
    else:
        u = _company_units()[eid]
        set_dictionary(u.extra.get("fields"))
        row = _late_one(u.base, u.expected, None, u.event, u.cases, lag)
        set_dictionary(None)
    row.update(kind=kind)
    return row


if __name__ == "__main__":
    comp = sorted(_company_units())
    items = [("company", e, L) for e in comp for L in COMPANY_LAGS
             if not (e == "PKB-CENTEX-2024" and L <= 3)]
    items += [("reg", e, L) for e in RETROACTIVE for L in REG_LAGS]
    rows = _pmap(_task, items, 10)
    summary = {"scenarios": len(rows), "by_kind": dict(Counter(r["kind"] for r in rows)),
               "documents": len(comp), "old_results_reproducible": sum(r["old_results_reproducible"] for r in rows),
               "with_recalculation": sum(r["months_recalculated"] > 0 for r in rows),
               "months_recalculated": sum(r["months_recalculated"] for r in rows)}
    out = MEASURED.parent / "analysis_rev" / "fresh_late.json"
    out.write_text(json.dumps({"summary": summary, "rows": sorted(rows, key=lambda r: (r["event"], r["lag"]))},
                              indent=1, default=str), encoding="utf-8")
    print(json.dumps(summary))
