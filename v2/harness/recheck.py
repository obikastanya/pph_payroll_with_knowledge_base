"""Recheck of the recorded runs after two engine corrections (2026-11-23, after the measured runs).

1. The knowledge date omega now filters the company layer as it filters the regulation layer (kb.View). Before, the
   engine read the latest record of every company element whatever omega was.
2. Lex posterior reports a conflict when the version it would keep was recorded before a version that reaches back
   over its start of validity (engine._check_posterior), instead of choosing silently.

The recheck reruns, without any model call, everything in the recorded runs that the engine decides: the gates of
every recorded draft (its first check and, after a repair, its second), the consensus among the passing drafts, and
the views from which the prompts are built. A recorded decision stands unchanged when the gate logs, the selected
draft, and the views all equal the recorded ones; then the corrected system would have sent the same prompts and
received the same recorded answers.

    env\\Scripts\\python -m v2.harness.recheck run        writes v2/work/recheck/recheck.json
"""
import argparse
import json
import multiprocessing as mp
import time
from dataclasses import replace
from datetime import timedelta

from pph21kbs import pipeline  # noqa: E402
from pph21kbs.kb import Tombstone  # noqa: E402

from . import WORK, chain, gold, units
from .isolated import as_pipeline_event, set_dictionary
from .measure import MEASURED, config_measured, prospective_units

OUT = WORK / "recheck"
STAGES = {"isolated-prospective": "pros", "isolated-real-1": "real", "isolated-real-2": "real",
          "sonnet-prospective": "pros", "sonnet-real": "real"}
_POOLS = {}


def pool(name):
    if name not in _POOLS:
        if name == "pros":
            _POOLS[name] = {u.event.id: u for u in prospective_units()}
        else:
            from . import instances as ins
            _POOLS[name] = {u.event.id: u for u in units.regulation_units() + units.company_units(list(ins.REAL))}
    return _POOLS[name]


def old_view_ids(kb, omega):
    """The record ids and versions the engine saw at omega before correction 1."""
    policy_updates = {r.update_id for r in kb.records if getattr(r, "layer", None) == "company"}
    latest = {}
    for r in kb.records:
        company = (getattr(r, "layer", None) == "company" or r.id.startswith("PRS.") or r.update_id in policy_updates)
        if company or r.recorded_on <= omega:
            prev = latest.get(r.id)
            if prev is None or r.key > prev.key:
                latest[r.id] = r
    return {(r.id, r.seq) for r in latest.values() if not isinstance(r, Tombstone)}


def new_view_ids(kb, omega):
    return {(r.id, r.seq) for r in kb.view(omega).records}


def _decisive(log):
    """The part of a gate log that decides: pass or fail of each gate and the failure messages (the repair prompt
    carries only these)."""
    return {k: v for k, v in (log or {}).items() if not k.endswith("_warnings")}


def recheck_result(res, base, ev, cfg, policies):
    """Compare a recorded pipeline result with the corrected engine. Returns a dict of differences."""
    issued = ev.issued
    omegas = {issued - timedelta(days=1), issued, cfg.policy_omega if ev.layer == "company" else issued}
    view_diff = [w.isoformat() for w in sorted(omegas) if old_view_ids(base, w) != new_view_ids(base, w)]
    out = {"view_diff": view_diff, "gate_diff": [], "warning_diff": [], "selection_diff": None}
    drafts = res.get("drafts") or []
    if not drafts:
        return out
    rel = (res.get("relevance") or {}).get("output")
    event = as_pipeline_event(ev)
    passing, order_of = {}, {d["n"]: d["order"] for d in drafts}
    for d in drafts:
        checks = []
        first = d["initial_delta"] if d.get("repaired") and d.get("initial_delta") else (
            None if d.get("repaired") else d.get("delta"))
        if first is not None:
            checks.append(("first", first, d.get("first_gate_log")))
        if d.get("repaired") and d.get("delta") is not None:
            checks.append(("repaired", d["delta"], d.get("gate_log")))
        final_ok = None
        for label, delta, want in checks:
            ok, log, kb2, sgs = pipeline.check(base, delta, event, issued, rel, cfg, policies)
            if _decisive(log) != _decisive(want):
                out["gate_diff"].append({"draft": d["n"], "check": label, "recorded": _decisive(want),
                                         "now": _decisive(log)})
            elif log != want:
                out["warning_diff"].append({"draft": d["n"], "check": label})
            final_ok = (ok, kb2, sgs)
        if final_ok and final_ok[0]:
            passing[d["n"]] = (final_ok[1], final_ok[2].cases, final_ok[2].omegas)
    sel, groups, status = pipeline.choose(passing, sorted(passing, key=lambda n: order_of[n]))
    if res.get("status") in ("proposed", "abstain") and (sel != res.get("selected") or status != res.get("status")):
        out["selection_diff"] = {"recorded": [res.get("status"), res.get("selected"), res.get("groups")],
                                 "now": [status, sel, groups]}
    return out


def _cfg(ev):
    cfg = config_measured()
    return replace(cfg, policy_omega=ev.issued) if ev.layer == "company" else cfg


def isolated_task(args):
    stage, eid = args
    t0 = time.time()
    u = pool(STAGES[stage])[eid]
    res = json.loads((MEASURED / stage / "results" / f"{eid}.json").read_text(encoding="utf-8"))
    set_dictionary(u.extra.get("fields"))
    try:
        d = recheck_result(res, u.base, u.event, _cfg(u.event), u.policies)
    except Exception as e:  # noqa: BLE001
        d = {"error": repr(e)[:300]}
    set_dictionary(None)
    return {"stage": stage, "unit": eid, "seconds": round(time.time() - t0, 1), **d}


def chain_task(args):
    cid, k = args
    t0 = time.time()
    c = next(x for x in chain.chains() if x.id == cid)
    src = MEASURED / "chains"
    log = chain.load(src, c)
    reg = gold.chain().known_on(c.start)
    kbs = {i.id: reg for i in c.members}
    fields = {i.id: units.fields_of(i) for i in c.members}
    shared = len(c.members) > 1
    events = {s.event.id: s.event for s in chain.stream(c.members, c.start)}
    out = None
    for row in log:
        ev = events[row["event"]]
        res_path = src / "results" / c.id / f"{ev.id}.json"
        res = json.loads(res_path.read_text(encoding="utf-8")) if res_path.exists() else None
        if row["k"] == k:
            if row["instance"] is None:
                set_dictionary(None if shared else fields[c.members[0].id])
                base, policies = (reg if shared else kbs[c.members[0].id]), ()
            else:
                set_dictionary(fields[row["instance"]])
                base, policies = kbs[row["instance"]], (ev.document,)
            try:
                out = recheck_result(res, base, ev, _cfg(ev), policies) if res is not None else {"missing": True}
            except Exception as e:  # noqa: BLE001
                out = {"error": repr(e)[:300]}
            set_dictionary(None)
            break
        update, how = chain._decision(ev, res) if res is not None else (row["delta"], row["how"])
        if update is not None:
            targets = list(kbs) if row["instance"] is None else [row["instance"]]
            for t in targets:
                kbs[t] = chain.lenient(kbs[t], update, f"{ev.id}-{how}")
            if row["instance"] is None and shared:
                reg = chain.lenient(reg, update, f"{ev.id}-{how}")
    return {"chain": cid, "k": k, "event": row["event"], "seconds": round(time.time() - t0, 1), **(out or {})}


def tasks():
    iso = []
    for stage in STAGES:
        path = MEASURED / stage / "scores.jsonl"
        if path.exists():
            iso += [(stage, json.loads(x)["event"]) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
    ch = []
    for c in chain.chains():
        if (MEASURED / "chains" / f"{c.id}.jsonl").exists():
            ch += [(c.id, r["k"]) for r in chain.load(MEASURED / "chains", c)]
    return iso, ch


def _run(t):
    return isolated_task(t) if t[0] in STAGES else chain_task(t)


def main(workers):
    iso, ch = tasks()
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    with mp.Pool(workers) as p, open(OUT / "recheck.jsonl", "w", encoding="utf-8") as f:
        for r in p.imap_unordered(_run, ch + iso, chunksize=1):
            rows.append(r)
            f.write(json.dumps(r, ensure_ascii=False, default=str) + "\n")
            f.flush()
            bad = r.get("error") or r.get("gate_diff") or r.get("selection_diff") or r.get("view_diff")
            print(len(rows), "/", len(ch) + len(iso), r.get("stage") or r.get("chain"), r.get("unit") or r.get("k"),
                  r["seconds"], "DIFF" if bad else "same", flush=True)
    summary = {"tasks": len(rows),
               "errors": [r for r in rows if r.get("error")],
               "gate_diff": [r for r in rows if r.get("gate_diff")],
               "selection_diff": [r for r in rows if r.get("selection_diff")],
               "view_diff": [r for r in rows if r.get("view_diff")],
               "warning_only": sum(bool(r.get("warning_diff")) for r in rows)}
    (OUT / "recheck.json").write_text(json.dumps(summary, indent=1, default=str, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: (len(v) if isinstance(v, list) else v) for k, v in summary.items()}))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("run",))
    ap.add_argument("--workers", type=int, default=16)
    a = ap.parse_args()
    main(a.workers)
