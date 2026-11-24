"""Rescore the recorded prospective proposals on an enlarged test space (no model calls).

The fixed test space of a prospective unit holds its trigger employees and the general cases of the trigger years,
which lie mostly after 2026, so most units had only a few cases. Here a regulation unit also gets the 684 general
cases of 2026 and a company unit the 2026 panel of its company, both moved to each trigger year."""
import copy
import json
import sys
from collections import Counter
from multiprocessing import Pool

from v2.harness import gold, instances, prospective, score, units
from v2.harness.isolated import set_dictionary
from v2.harness.rescore import MEASURED

STAGE = "isolated-prospective"


def _moved(cases, years, policy=None):
    out = []
    for y in sorted(years):
        for c in cases:
            d = copy.deepcopy(c)
            d["tax_year"] = y
            d["case_id"] = f"{d.get('case_id', 'X')}-{y}"
            if policy is not None:
                d.setdefault("employer", {})["policy"] = policy
            out.append(d)
    return out


def one(spec_id):
    spec = [s for s in prospective.specs() if s["id"] == spec_id][0]
    res = json.loads((MEASURED / STAGE / "results" / f"{spec_id}.json").read_text(encoding="utf-8"))
    years = {t["year"] for t in spec.get("triggers", [])}
    if spec["layer"] == "company":
        inst = [i for i in instances.fictional() if i.id == spec["instance"]][0]
        fields = units.fields_of(inst)
        extra = [c for c in instances.panel(inst, fields=fields) if c["tax_year"] == 2026]
        extra = _moved(extra, years, spec["policy"])
    else:
        fields = None
        extra = _moved([c for c in units.general_cases() if c["tax_year"] == 2026], years)
    u = prospective.unit_of(spec, units.general_cases())
    set_dictionary(fields)
    ev = u.event
    delta = score.delta_of(res, ev)
    expected = score.Behaviour(gold.apply(u.base, u.expected, update_id="GOLD"))
    ws = gold.omegas(ev)
    small = score.score_delta(u.base, delta, expected, u.cases, ws).outcome
    big = score.score_delta(u.base, delta, expected, u.cases + extra, ws).outcome
    set_dictionary(None)
    return {"unit": spec_id, "layer": spec["layer"], "small_n": len(u.cases), "big_n": len(u.cases) + len(extra),
            "small": small, "big": big}


if __name__ == "__main__":
    ids = [s["id"] for s in prospective.specs()]
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 16) as p:
        rows = p.map(one, ids, chunksize=1)
    summary = {lay: {"small": dict(Counter(r["small"] for r in rows if r["layer"] == lay)),
                     "big": dict(Counter(r["big"] for r in rows if r["layer"] == lay))}
               for lay in ("regulation", "company")}
    out = {"summary": summary, "rows": rows}
    (MEASURED.parent / "analysis_rev" / "bigspace.json").write_text(json.dumps(out, indent=1, default=str),
                                                                   encoding="utf-8")
    print(json.dumps(summary, indent=1))
    print([r for r in rows if r["small"] != r["big"]])
