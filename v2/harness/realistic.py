"""Payslip accuracy when the HC software engineer rejects a proposal only on signals the review screen shows
(no model calls, no reference rules used to decide).

The engineer sees, for the selected draft: whether the three drafts agreed, whether the draft needed the repair
round, the G3 warnings (dead, subsumed or redundant rules), and the G5 warnings (an element without effect on any
generated case, or a stated effective date that changes no generated case). A rule maps these signals to
reject or approve. A rejected proposal is written by the engineer as code would be, CODE_DAYS after issue.

For every proposal the script also records whether the reference rules would have caught it (chain._caught), so that
each signal can be compared with the actual errors.
Usage: python -m v2.harness.realistic [workers]
"""
import json
import sys
import time

from v2.harness import analysis, chain, gold, rescore

REAL = ["SANSAN", "CENTEX", "TAEKWANG", "AVCO", "WIKA"]
SIM = ["SIM-A", "SIM-B"]
CODE_DAYS = 26
RES = rescore.MEASURED / "chains" / "results"

RULES = {
    "disagree": lambda s: s["disagree"],
    "date": lambda s: s["date"],
    "g5": lambda s: s["g5"],
    "disagree_or_g5": lambda s: s["disagree"] or s["g5"],
    "any": lambda s: s["disagree"] or s["g5"] or s["g3"] or s["repaired"],
}


def signals(cid, event):
    path = RES / cid / f"{event}.json"
    if not path.exists():
        return None
    d = json.loads(path.read_text(encoding="utf-8"))
    drafts = d.get("drafts") or []
    chosen = next((x for x in drafts if x.get("n") == d.get("selected")), None) or {}
    gl = chosen.get("gate_log") or {}
    g5 = [str(w) for w in gl.get("G5_warnings") or []]
    sizes = sorted((len(g) for g in d.get("groups") or []), reverse=True)
    passing = sum(1 for x in drafts if x.get("passed"))
    return {"disagree": bool(sizes) and sizes[0] < passing,
            "repaired": bool(chosen.get("repaired")),
            "g3": bool(gl.get("G3_warnings")),
            "g5": bool(g5),
            "date": any("effective date" in w for w in g5)}


def replay(c, log, rule):
    reg = gold.chain().known_on(c.start)
    kbs = {i.id: reg for i in c.members}
    events = {s.event.id: s.event for s in chain.stream(c.members, c.start)}
    seen = []
    for row in log:
        ev = events[row["event"]]
        targets = list(kbs) if row["instance"] is None else [row["instance"]]
        update, how = (row["delta"], "system") if row["delta"] is not None else (None, "none")
        if update is None and ev.gold:
            update, how = chain.shifted(gold.delta(ev.gold), CODE_DAYS), "hr"
        if how == "system":
            sig = signals(c.id, ev.id) or {}
            wrong = ev.gold is not None and any(chain._caught(kbs[t], row["delta"], ev) for t in targets)
            reject = bool(sig) and RULES[rule](sig)
            seen.append({"event": ev.id, "instance": row["instance"], "signals": sig, "wrong": wrong,
                         "rejected": reject})
            if reject and ev.gold:
                update, how = chain.shifted(gold.delta(ev.gold), CODE_DAYS), "hr-rejected"
            elif reject:
                update, how = None, "rejected"
        if update is not None:
            for t in targets:
                kbs[t] = chain.lenient(kbs[t], update, f"{ev.id}-{how}")
    return kbs, seen


def _task(args):
    cid, rule = args
    t0 = time.time()
    c = next(x for x in chain.chains() if x.id == cid)
    log = chain.load(rescore.MEASURED / "chains", c)
    kbs, seen = replay(c, log, rule)
    rows = rescore.accuracy_rows(c, kbs, analysis.panels_of(c))
    flat = [x for rs in rows.values() for x in rs]
    return {"chain": cid, "rule": rule, "at_payroll": sum(x["at_payroll"] for x in flat),
            "at_end": sum(x["at_end"] for x in flat), "n": len(flat), "seen": seen,
            "seconds": round(time.time() - t0)}


def main(workers, chains):
    items = [(cid, rule) for cid in chains for rule in RULES]
    out = {"code_days": CODE_DAYS, "raw": {}}
    for r in rescore._pmap(_task, items, workers):
        out["raw"].setdefault(r["rule"], {})[r["chain"]] = {k: r[k] for k in ("at_payroll", "at_end", "n", "seen")}
        print(r["rule"], r["chain"], r["seconds"], "s", flush=True)
    path = rescore.MEASURED.parent / "analysis_rev" / "realistic.json"
    path.write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 5, REAL + (SIM if "--sim" in sys.argv else []))
