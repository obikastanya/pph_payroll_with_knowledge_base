"""Mechanical root-cause attribution (no model calls), added for the review of 24 Nov 2026.

rootcause.py took the wrongly updated events from the check of the silent errors against the provision text. This
script decides them by rule: an applied system update is wrong by its own rules when, applied to the reference state
of the member just before the event (every earlier reference update recorded on its issue day), it gives other
results than the reference update applied to the same state, on the member's panel for the event's years at both
knowledge dates. A system update that matches there is not a root cause, whatever earlier errors of the chain do to
the comparison. The lost and gained payslips are then attributed as in rootcause.attribute.

Result (24 Nov 2026): the rule counted four of the five E10 and E11 updates that the pre-specified comparison rule
miscounted as wrong as well (SANSAN E10 and E11, TAEKWANG E10, AVCO E11; only AVCO E10 passed), because these updates were
written for the system's own earlier rules and do not apply cleanly to the reference state. The paper therefore
keeps the attribution by the check against the provision text and reports this rule as a failed alternative.

    env\\Scripts\\python -m v2.harness.rootcause_mech
"""
import json
import multiprocessing as mp

from v2.harness import analysis as A, chain, gold, score
from v2.harness import testspace as ts
from v2.harness.rootcause import CHECKED, REAL, attribute


def own_rules_wrong(cid):
    c = next(x for x in chain.chains() if x.id == cid)
    log = chain.load(A.MEASURED / "chains", c)
    panels = A.panels_of(c)
    events = {s.event.id: s.event for s in chain.stream(c.members, c.start)}
    member = c.members[0].id
    state = gold.chain().known_on(c.start)
    wrong = {}
    for row in log:
        ev = events[row["event"]]
        if row["delta"] is not None and ev.gold:
            years = set(ts.event_years(ev)) if ev.layer != "company" else None
            cases = [x for x in panels[member] if years is None or x["tax_year"] in years]
            want = chain.lenient(state, gold.delta(ev.gold), "MECH-GOLD")
            try:
                got = chain.lenient(state, row["delta"], "MECH-SYS")
                s = score.compare(score.Behaviour(got), score.Behaviour(want), cases, gold.omegas(ev))
                bad = s.outcome != "correct"
            except Exception:  # noqa: BLE001 - an update that cannot be applied is wrong
                bad = True
            if bad:
                wrong[ev.id] = True
        if ev.gold:
            state = chain.lenient(state, gold.delta(ev.gold), f"{ev.id}-ref")
    return cid, sorted(wrong)


if __name__ == "__main__":
    with mp.Pool(5) as p:
        mech = dict(p.map(own_rules_wrong, REAL))
    rows = json.loads((A.WORK / "analysis_rev" / "chains_rows.json").read_text(encoding="utf-8"))
    out, total = {}, {"mechanical": 0, "checked": 0}
    for cid in REAL:
        c = next(x for x in chain.chains() if x.id == cid)
        base, code = rows[f"{cid}|base"], rows[f"{cid}|code"]
        m, um = attribute(c, base, code, set(mech[cid]))
        k, uk = attribute(c, base, code, CHECKED[cid])
        out[cid] = {"mechanical_wrong": mech[cid], "checked_wrong": sorted(CHECKED[cid]),
                    "same_events": set(mech[cid]) == CHECKED[cid],
                    "mechanical": {e: v for e, v in m.items() if v}, "unattributed_mechanical": um,
                    "checked": {e: v for e, v in k.items() if v}, "unattributed_checked": uk}
    (A.WORK / "analysis_rev" / "rootcause_mech.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))
