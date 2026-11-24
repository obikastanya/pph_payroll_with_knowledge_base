"""Revision analyses (2026-11-23), after the engine corrections of v2/harness/recheck.py. No model calls.

Every recorded decision stays as the measured run made it (recheck.py shows that the corrected engine reproduces
them); what changes is the engine that scores them. The analyses added in revision answer the review:

    isolated   rescore every isolated unit (prospective, real runs 1-2, Sonnet) with the corrected engine
    report     H2, baselines, run-to-run, Sonnet, renamed policies from the rescored units
    ablation   leave-one-gate-out, no repair, and selection rules on the recorded drafts of the isolated runs
    chains     payslip accuracy of all chains and conditions, H1 with its clusters, error size in rupiah
    lag        sensitivity of the chained comparison to the approval delay and to the delay of code and engineer
    late       late upload of the five retroactive regulations (as in the paper)
    latecomp   late upload of company policies: the 30 prospective policy units and the 2024 agreement of
               Company B, with the corrected engine and with the engine before correction
    g7         the completeness gate replayed on the recorded drafts with the corrected engine
    monthly    monthly accuracy for the timeline figure

Writes v2/work/analysis_rev/<name>.json.
"""
import argparse
import copy
import json
import multiprocessing as mp
import random
import time
from collections import Counter, defaultdict
from dataclasses import replace
from datetime import timedelta

from pph21kbs import engine, gates, kb as kbmod, pipeline, recalc  # noqa: E402
from pph21kbs.kb import Tombstone, apply_delta  # noqa: E402

from . import WORK, analysis, chain, gold, instances, score, units
from . import testspace as ts
from .isolated import _initial, _passes, as_pipeline_event, majority_without_gates, score_result, set_dictionary
from .late import LAGS, RETROACTIVE, add_months
from .measure import MEASURED, config_measured
from .recheck import STAGES, pool

OUT = WORK / "analysis_rev"
REAL = analysis.REAL_COMPANIES
OUTPUT_FACTS = ("pph21_due", "pph21_dtp", "take_home_pay")


def save(name, obj):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps(obj, indent=1, default=str, ensure_ascii=False), encoding="utf-8")


def load(name):
    return json.loads((OUT / f"{name}.json").read_text(encoding="utf-8"))


def _cfg(ev):
    cfg = config_measured()
    return replace(cfg, policy_omega=ev.issued) if ev.layer == "company" else cfg


def _pmap(fn, items, workers):
    with mp.Pool(workers) as p:
        return list(p.imap_unordered(fn, items, chunksize=1))


# ============================================================================================ isolated rescoring
def _rescore_task(args):
    stage, eid = args
    u = pool(STAGES[stage])[eid]
    res = json.loads((MEASURED / stage / "results" / f"{eid}.json").read_text(encoding="utf-8"))
    set_dictionary(u.extra.get("fields"))
    row = score_result(u, res, _cfg(u.event))
    set_dictionary(None)
    return stage, row


def rescored(stage):
    path = OUT / "scores" / f"{stage}.jsonl"
    if not path.exists():
        return {}
    return {r["event"]: r for r in (json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x)}


def isolated(workers):
    items = []
    for stage in STAGES:
        items += [(stage, eid) for eid in analysis.scores(stage)]
    rows = defaultdict(list)
    for stage, row in _pmap(_rescore_task, items, workers):
        rows[stage].append(row)
        print(stage, row["event"], row["outcome"], flush=True)
    (OUT / "scores").mkdir(parents=True, exist_ok=True)
    changed = {}
    for stage, rs in rows.items():
        rs.sort(key=lambda r: r["event"])
        with open(OUT / "scores" / f"{stage}.jsonl", "w", encoding="utf-8") as f:
            for r in rs:
                f.write(json.dumps(r, ensure_ascii=False, default=str) + "\n")
        old = analysis.scores(stage)
        changed[stage] = [{"event": r["event"], **{a: (old[r["event"]][a if a != "outcome" else "outcome"],
                                                       r[a]) for a in ("outcome", "B2", "B3", "B4", "top")}}
                          for r in rs if any(old[r["event"]][a] != r[a] for a in ("outcome", "B2", "B3", "B4", "top"))]
    save("rescore_changes", changed)
    print(json.dumps({k: len(v) for k, v in changed.items()}))


def report():
    analysis.scores = rescored
    r = analysis.isolated_report()
    save("isolated", r)
    save("posthoc_policy", analysis.posthoc_policy())
    print(json.dumps({k: r[k] for k in ("H2", "run_to_run") if k in r}, indent=1, default=str)[:3000])


# ============================================================================================ gate ablation
ORDER = ("G1", "G6", "G2", "G3", "G4", "G5")


def check_without(base, delta, event, issued, rel, cfg, policies, skip):
    """pipeline.check with the gates in `skip` left out. Returns (passed, first failing gate or None, K', cases)."""
    company = event.layer == "company"
    omega = cfg.policy_omega if company else issued
    r1, kb2 = gates.g1(base, delta)
    if not r1.passed and "G1" not in skip:
        return False, "G1", None, None
    if kb2 is None:
        try:
            kb2 = apply_delta(base, delta, validate=False)
        except Exception:  # noqa: BLE001 - a draft that cannot even be applied passes no gate set
            return False, "G1", None, None
    if "G6" not in skip and not gates.g6(base.view(omega), delta).passed:
        return False, "G6", kb2, None
    if "G2" not in skip and not gates.g2(base, delta, list(event.documents), issued).passed:
        return False, "G2", kb2, None
    if "G3" not in skip and not gates.g3(kb2, omega, policies).passed:
        return False, "G3", kb2, None
    starts, s_d = gates.effect_start(base, delta)
    sgs = gates.generate(base, kb2, delta, s_d, issued, rel, cfg.seed, starts=starts,
                         omega=cfg.policy_omega if company else None)
    extra = [e["id"] for e in delta["add"] if e["kind"] == "fact"] if company else []
    ev = gates.Evaluations(sgs.cases, extra)
    if "G4" not in skip and not gates.g4(base, kb2, sgs, ev, s_d, company=company).passed:
        return False, "G4", kb2, sgs
    if "G5" not in skip and not gates.g5(base, kb2, delta, sgs, ev, starts, rel).passed:
        return False, "G5", kb2, sgs
    return True, None, kb2, sgs


def _first_failed(log):
    for g in ORDER:
        if str(log.get(g, "")).startswith("fail"):
            return g
    return None


VARIANTS = {"full": set(), "no_G2": {"G2"}, "no_G3": {"G3"}, "no_G4": {"G4"}, "no_G6": {"G6"},
            "no_gates": set(ORDER)}


def _ablation_task(args):
    stage, eid = args
    u = pool(STAGES[stage])[eid]
    res = json.loads((MEASURED / stage / "results" / f"{eid}.json").read_text(encoding="utf-8"))
    ev, cfg = u.event, _cfg(u.event)
    set_dictionary(u.extra.get("fields"))
    expected = score.Behaviour(gold.apply(u.base, u.expected, update_id="GOLD"))
    ws = gold.omegas(ev)
    out = {"stage": stage, "event": eid, "variants": {}}
    drafts = sorted(res.get("drafts") or [], key=lambda d: d["order"])
    if res.get("status") == "empty" or not drafts:
        o = score.score_delta(u.base, score.delta_of(res, ev), expected, u.cases, ws).outcome
        for v in list(VARIANTS) + ["no_repair", "full_b2", "no_repair_b2"]:
            out["variants"][v] = {"outcome": o, "unknown_repairs": 0}
        set_dictionary(None)
        return out
    rel = (res.get("relevance") or {}).get("output")
    event = as_pipeline_event(ev)
    judged = {}

    def judge(delta):
        key = json.dumps(delta, sort_keys=True, default=str) if delta is not None else None
        if key not in judged:
            judged[key] = score.score_delta(u.base, delta, expected, u.cases, ws).outcome
        return judged[key]

    for name, skip in list(VARIANTS.items()) + [("no_repair", set())]:
        passing, unknown, first_pass = {}, 0, None
        for d in drafts:
            d0 = _initial(d) if d.get("repaired") else d.get("delta")
            if d0 is None:
                continue
            ok, failed, kb2, sgs = check_without(u.base, d0, event, ev.issued, rel, cfg, u.policies, skip)
            chosen = d0 if ok else None
            if not ok and name != "no_repair" and d.get("repaired"):
                recorded_first = _first_failed(d.get("first_gate_log") or {})
                if recorded_first == failed and d.get("delta") is not None:
                    ok, failed, kb2, sgs = check_without(u.base, d["delta"], event, ev.issued, rel, cfg, u.policies,
                                                         skip)
                    chosen = d["delta"] if ok else None
                else:
                    unknown += 1          # the repair prompt would have carried other gate messages
            if ok:
                passing[d["n"]] = (kb2, sgs.cases, sgs.omegas, chosen)
                first_pass = first_pass or chosen
        sel, _, status = pipeline.choose({n: v[:3] for n, v in passing.items()},
                                         [d["n"] for d in drafts if d["n"] in passing])
        delta = passing[sel][3] if status == "proposed" else None
        out["variants"][name] = {"outcome": judge(delta), "unknown_repairs": unknown}
        if name in ("full", "no_repair"):
            out["variants"][f"{name}_b2"] = {"outcome": judge(first_pass), "unknown_repairs": unknown}
    set_dictionary(None)
    return out


def _ablation_safe(args):
    try:
        return _ablation_task(args)
    except Exception as e:  # noqa: BLE001 - reported, not fatal
        return {"stage": args[0], "event": args[1], "error": repr(e)[:300], "variants": {}}


def ablation(workers):
    path = OUT / "ablation_rows.jsonl"
    done = {}
    if path.exists():
        for x in path.read_text(encoding="utf-8").splitlines():
            if x.strip():
                r = json.loads(x)
                if not r.get("error"):
                    done[(r["stage"], r["event"])] = r
    items = [(st, eid) for st in ("isolated-prospective", "isolated-real-1") for eid in analysis.scores(st)
             if (st, eid) not in done]
    rows = list(done.values())
    with mp.Pool(workers) as p, open(path, "a", encoding="utf-8") as f:
        for r in p.imap_unordered(_ablation_safe, items, chunksize=1):
            f.write(json.dumps(r, ensure_ascii=False, default=str) + "\n")
            f.flush()
            if r.get("error"):
                print("ERROR", r["stage"], r["event"], r["error"], flush=True)
                continue
            rows.append(r)
            print(r["stage"], r["event"], {k: v["outcome"][0] for k, v in r["variants"].items()}, flush=True)
    summary = {}
    for st in ("isolated-prospective", "isolated-real-1"):
        rs = [r for r in rows if r["stage"] == st]
        summary[st] = {v: {**Counter(r["variants"][v]["outcome"] for r in rs),
                           "unknown_repairs": sum(r["variants"][v]["unknown_repairs"] for r in rs)}
                       for v in rs[0]["variants"]}
    save("ablation", {"summary": summary, "rows": rows})
    print(json.dumps(summary, indent=1))


# ============================================================================================ chains
def payslip_rows(system_kb, gold_kb, cases, window_end, members_from):
    """score.payslips with the size of each difference: |PPh 21 due|, |government-borne tax|, |take-home pay|."""
    sys_b, gold_b = score.Behaviour(system_kb), score.Behaviour(gold_kb)
    rows = []
    for case in cases:
        y, final = int(case["tax_year"]), max(p["month"] for p in case["periods"])
        for p in case["periods"]:
            m = p["month"]
            if (y, m) < members_from:
                continue
            row = {"case_id": case["case_id"], "year": y, "month": m}
            for label, w in (("at_payroll", score.payroll_date(y, m)), ("at_end", window_end)):
                a, b = score._slip(sys_b, case, w, m, final), score._slip(gold_b, case, w, m, final)
                row[label] = a == b
                if a != b:
                    row[f"{label}_rp"] = {f: abs(_num(a[0].get((m, f))) - _num(b[0].get((m, f)))) for f in OUTPUT_FACTS}
            rows.append(row)
    return rows


def _num(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return 0


def replay(c, log, condition, approve_days=0, code_days=chain.HR_DAYS):
    """chain.replay with the approval delay of a system update and the delay of code and engineer as parameters."""
    reg = gold.chain().known_on(c.start)
    kbs = {i.id: reg for i in c.members}
    events = {s.event.id: s.event for s in chain.stream(c.members, c.start)}
    for row in log:
        ev = events[row["event"]]
        targets = list(kbs) if row["instance"] is None else [row["instance"]]
        if condition == "code":
            update, how = (chain.shifted(gold.delta(ev.gold), code_days) if ev.gold else None), "code"
        else:
            update, how = ((chain.shifted(row["delta"], approve_days) if approve_days else row["delta"]), "system") \
                if row["delta"] is not None else (None, "none")
            if update is None and condition != "none" and ev.gold:
                update, how = chain.shifted(gold.delta(ev.gold), code_days), "hr"
            if condition == "careful" and how == "system" and ev.gold is not None:
                for t in targets:
                    if chain._caught(kbs[t], row["delta"], ev):
                        update, how = chain.shifted(gold.delta(ev.gold), code_days), "hr-rejected"
                        break
        if update is not None:
            for t in targets:
                kbs[t] = chain.lenient(kbs[t], update, f"{ev.id}-{how}")
    return kbs


def accuracy_rows(c, kbs, panels):
    return {i.id: payslip_rows(kbs[i.id], chain.gold_final(i), panels[i.id], chain.WINDOW_END,
                               (i.installed.year, i.installed.month)) for i in c.members}


def _chain_logs(src):
    return {c.id: chain.load(src, c) for c in chain.chains() if (src / f"{c.id}.jsonl").exists()}


def _cond_task(args):
    cid, cond, src, approve, code_days = args
    t0 = time.time()
    c = next(x for x in chain.chains() if x.id == cid)
    log = chain.load(src, c) if cond != "code" else [
        {"event": s.event.id, "instance": s.instance, "delta": None} for s in chain.stream(c.members, c.start)]
    panels = analysis.panels_of(c)
    rows = accuracy_rows(c, replay(c, log, cond, approve, code_days), panels)
    return {"chain": cid, "condition": cond, "src": str(src), "approve": approve, "code_days": code_days,
            "rows": rows, "seconds": round(time.time() - t0)}


def _summ(rows):
    flat = [r for rs in rows.values() for r in rs]
    out = {"payslips": len(flat)}
    for label in ("at_payroll", "at_end"):
        out[label] = sum(r[label] for r in flat) / len(flat)
        wrong = [r[f"{label}_rp"] for r in flat if not r[label]]
        out[f"{label}_wrong"] = len(wrong)
        out[f"{label}_rp"] = {f: sum(w[f] for w in wrong) for f in OUTPUT_FACTS}
    return out


def _clusters(c, base_rows, code_rows_, wrong, code_days=chain.HR_DAYS):
    """Per event-chain pair: payslips gained (+) or lost (-) against the code scenario at the payroll date,
    attributed as analysis.chains_report attributes them."""
    steps = analysis._steps(c)
    code = {m: {analysis._key(r): r for r in rows} for m, rows in code_rows_.items()}
    contrib, unattributed = Counter(), 0
    for m, rows in base_rows.items():
        for r in rows:
            a, b = r["at_payroll"], code[m][analysis._key(r)]["at_payroll"]
            if a == b:
                continue
            pay = score.payroll_date(r["year"], r["month"])
            if a and not b:
                owner = None
                for ev, targets in steps:
                    if m in targets and ev.gold and ev.issued <= pay < ev.issued + timedelta(days=code_days):
                        owner = ev.id
            else:
                cands = [ev.id for ev, t in steps if m in t and ev.issued <= pay and ev.id in wrong]
                owner = cands[-1] if cands else None
            if owner is None:
                unattributed += 1 if a else -1
            else:
                contrib[owner] += 1 if a else -1
    pairs = [ev.id for ev, _ in steps if (ev.gold and ev.part in ("test", "company")) or contrib[ev.id]]
    return {p: contrib[p] for p in pairs}, unattributed


def h1(cl, slips, boots=10_000, seed=20261116):
    """Pooled difference with the cluster bootstrap of the paper, over {chain: ({pair: gain}, unattributed)}."""
    rng = random.Random(seed)
    clusters = [g for cid in cl for g in cl[cid][0].values()]
    un = sum(cl[cid][1] for cid in cl)
    n = sum(slips[cid] for cid in cl)
    bs = sorted((sum(rng.choice(clusters) for _ in clusters) + un) / n for _ in range(boots))
    return {"pairs": len(clusters), "payslips": n, "diff": (sum(clusters) + un) / n,
            "ci95": (bs[int(0.025 * boots)], bs[int(0.975 * boots) - 1])}


def chains(workers):
    chains_all(workers)


def chains_all(workers, src=None, label="chains"):
    src = src or MEASURED / "chains"
    logs = _chain_logs(src)
    items = [(cid, cond, src, 0, chain.HR_DAYS) for cid in logs for cond in ("base", "none", "careful", "code")]
    results = {}
    for r in _pmap(_cond_task, items, workers):
        results[(r["chain"], r["condition"])] = r["rows"]
        print(label, r["chain"], r["condition"], r["seconds"], "s", flush=True)
    rep = {"chains": {}}
    cl, slips = {}, {}
    iso = {k: (v["outcome"], rescored("isolated-real-2").get(k, {}).get("outcome"))
           for k, v in rescored("isolated-real-1").items()}
    for cid, log in logs.items():
        c = next(x for x in chain.chains() if x.id == cid)
        panels = analysis.panels_of(c)
        wrong = analysis.in_chain_errors(c, log, panels)
        rc = {"steps": len(log), "statuses": dict(Counter(r["status"] for r in log)),
              "in_chain_errors": wrong, "cost_usd": round(sum(r.get("cost_usd") or 0 for r in log), 4),
              "accuracy": {cond: _summ(results[(cid, cond)]) for cond in ("base", "none", "careful", "code")}}
        if cid in REAL:
            cl[cid] = _clusters(c, results[(cid, "base")], results[(cid, "code")], wrong)
            slips[cid] = rc["accuracy"]["base"]["payslips"]
            rc["clusters"] = cl[cid][0]
            rc["unattributed"] = cl[cid][1]
        rep["chains"][cid] = rc
    rep["H1"] = h1(cl, slips)
    prop = defaultdict(list)
    for cid in REAL:
        for ev in rep["chains"][cid]["in_chain_errors"]:
            prop[ev].append(cid)
    rep["H1"]["systematic_propagation"] = [e for e, cs in prop.items()
                                           if len(cs) >= 2 and iso.get(e) == ("correct", "correct")]
    rep["H1"]["a"] = rep["H1"]["ci95"][0] > -0.01
    rep["H1"]["supported"] = rep["H1"]["a"] and not rep["H1"]["systematic_propagation"]
    # robustness of H1: leave one company out, leave one cluster out, per company
    rep["leave_one_company_out"] = {cid: h1({k: v for k, v in cl.items() if k != cid},
                                            {k: v for k, v in slips.items() if k != cid}, boots=2000)
                                    for cid in cl}
    flat = sorted(((cid, p, g) for cid in cl for p, g in cl[cid][0].items()), key=lambda t: t[2])
    rep["largest_clusters"] = flat[:5] + flat[-5:]
    n = sum(slips.values())
    total = sum(g for _, _, g in flat) + sum(v[1] for v in cl.values())
    rep["leave_one_cluster_out_range"] = (min((total - g) / n for _, _, g in flat),
                                          max((total - g) / n for _, _, g in flat))
    rep["per_company"] = {cid: h1({cid: cl[cid]}, {cid: slips[cid]}, boots=2000) for cid in cl}
    save(label, rep)
    # the payslip rows, for the monthly figure and later checks
    rows_out = {f"{cid}|{cond}": rows for (cid, cond), rows in results.items()}
    save(f"{label}_rows", rows_out)
    print(json.dumps({k: v for k, v in rep.items() if k != "chains"}, indent=1, default=str))
    for cid, rc in rep["chains"].items():
        print(cid, {k: round(v["at_payroll"], 3) for k, v in rc["accuracy"].items()})


# ============================================================================================ lag sensitivity
APPROVE = (0, 3, 7, 14)
CODE_DAYS = (7, 14, 26, 60)


def lag(workers):
    src = MEASURED / "chains"
    items = [(cid, "code", src, 0, L) for cid in REAL for L in CODE_DAYS]
    items += [(cid, "base", src, A, L) for cid in REAL for A in APPROVE for L in CODE_DAYS]
    res = defaultdict(dict)
    for r in _pmap(_cond_task, items, workers):
        flat = [x for rs in r["rows"].values() for x in rs]
        key = f"code|{r['code_days']}" if r["condition"] == "code" else f"reviewer|{r['approve']}|{r['code_days']}"
        res[key][r["chain"]] = (sum(x["at_payroll"] for x in flat), len(flat),
                                sum(x["at_end"] for x in flat))
        print(key, r["chain"], r["seconds"], flush=True)
    grid = {}
    for A in APPROVE:
        for L in CODE_DAYS:
            rv, cd = res[f"reviewer|{A}|{L}"], res[f"code|{L}"]
            n = sum(v[1] for v in rv.values())
            grid[f"{A}|{L}"] = {
                "approve_days": A, "code_days": L,
                "reviewer": sum(v[0] for v in rv.values()) / n, "code": sum(v[0] for v in cd.values()) / n,
                "diff": (sum(v[0] for v in rv.values()) - sum(v[0] for v in cd.values())) / n,
                "diff_without_D": (sum(v[0] for k, v in rv.items() if k != "AVCO")
                                   - sum(v[0] for k, v in cd.items() if k != "AVCO"))
                                  / sum(v[1] for k, v in rv.items() if k != "AVCO"),
                "companies_at_or_above": sum(rv[k][0] >= cd[k][0] for k in rv),
                "per_company": {k: (rv[k][0] / rv[k][1], cd[k][0] / cd[k][1]) for k in rv}}
    save("lag", {"grid": grid, "raw": res})
    for k, v in grid.items():
        print(k, round(v["diff"], 4), round(v["diff_without_D"], 4), v["companies_at_or_above"])


# ============================================================================================ late uploads
def _same(a, b):
    return a.periods == b.periods and a.year == b.year


def _late_one(base, gold_delta, system_delta, ev, cases, lag_months, policies=()):
    upload = add_months(ev.issued, lag_months)
    days = (upload - ev.issued).days
    before = upload - timedelta(days=1)
    paid = upload.month - 1 if upload.year == ev.issued.year else 12
    expected = gold.apply(base, chain.shifted(gold_delta, days), update_id="LATE-GOLD")
    years = {ev.issued.year, upload.year}
    year_cases = [c for c in cases if c["tax_year"] in years]
    rep = recalc.report(expected, year_cases, before, upload, paid_through=paid)
    months = sum(len({r["month"] for r in x["differences"] if r["month"]}) for x in rep)
    invariant = all(_same(engine.evaluate_case(expected, c, omega=before), engine.evaluate_case(base, c, omega=before))
                    for c in year_cases)
    row = {"event": ev.id, "lag": lag_months, "upload": upload.isoformat(), "cases": len(year_cases),
           "cases_recalculated": len(rep), "months_recalculated": months, "old_results_reproducible": invariant}
    if system_delta is None:
        row["system"] = "abstain"
    else:
        system = chain.lenient(base, chain.shifted(system_delta, days), "LATE-SYSTEM")
        wrong = [c["case_id"] for c in year_cases
                 if recalc.report(system, [c], before, upload, paid_through=paid)
                 != recalc.report(expected, [c], before, upload, paid_through=paid)]
        row["system"] = "correct" if not wrong else "wrong"
        row["system_wrong_cases"] = len(wrong)
    return row


def _late_task(args):
    kind, eid, lag_months, old_engine = args
    if old_engine:
        _use_old_view()
    if kind == "reg":
        u = pool("real")[eid]
        res = json.loads((MEASURED / "isolated-real-1" / "results" / f"{eid}.json").read_text(encoding="utf-8"))
        row = _late_one(gold.base_before(u.event), gold.delta(u.event.gold), score.delta_of(res, u.event), u.event,
                        u.cases, lag_months)
    elif kind == "pros":
        u = pool("pros")[eid]
        set_dictionary(u.extra.get("fields"))
        res = json.loads((MEASURED / "isolated-prospective" / "results" / f"{eid}.json").read_text(encoding="utf-8"))
        row = _late_one(u.base, u.expected, score.delta_of(res, u.event), u.event, u.cases, lag_months)
        set_dictionary(None)
    else:                                   # the 2024 agreement of Company B, reference update only
        u = pool("real")[eid]
        set_dictionary(u.extra.get("fields"))
        row = _late_one(u.base, u.expected, None, u.event, u.cases, lag_months)
        set_dictionary(None)
    row.update(kind=kind, old_engine=old_engine)
    return row


def _use_old_view():
    """The View of the engine before correction 1: the company layer is not filtered by the knowledge date."""
    def visible(self, r, kb):
        if not hasattr(kb, "_policy_updates"):
            kb._policy_updates = {x.update_id for x in kb.records if getattr(x, "layer", None) == "company"}
        company = getattr(r, "layer", None) == "company" or r.id.startswith("PRS.") or r.update_id in kb._policy_updates
        return company or r.recorded_on <= self.omega
    kbmod.View._visible = visible


def late(workers):
    items = [("reg", e, L, False) for e in RETROACTIVE for L in LAGS]
    rows = _pmap(_late_task, items, workers)
    save("late", {"rows": sorted(rows, key=lambda r: (r["event"], r["lag"])),
                  "summary": {"scenarios": len(rows), "system": dict(Counter(r["system"] for r in rows)),
                              "old_results_reproducible": sum(r["old_results_reproducible"] for r in rows),
                              "months_recalculated": sum(r["months_recalculated"] for r in rows)}})
    print(json.dumps(load("late")["summary"]))


def latecomp(workers):
    from . import prospective
    pol = [s["id"] for s in prospective.specs() if s["layer"] == "company"]
    items = [(k, e, L, old) for old in (False, True) for L in LAGS
             for k, e in [("pros", x) for x in pol] + [("agreement", "PKB-CENTEX-2024")]]
    rows = []
    for r in _pmap(_late_task, items, workers):
        rows.append(r)
        print(r["event"], r["lag"], r["old_engine"], r["old_results_reproducible"], r["system"],
              r["months_recalculated"], flush=True)
    summ = {}
    for old in (False, True):
        rs = [r for r in rows if r["old_engine"] == old]
        summ["before_correction" if old else "corrected"] = {
            "scenarios": len(rs), "old_results_reproducible": sum(r["old_results_reproducible"] for r in rs),
            "with_paid_months": sum(r["months_recalculated"] > 0 for r in rs),
            "months_recalculated": sum(r["months_recalculated"] for r in rs),
            "system": dict(Counter(r["system"] for r in rs))}
    save("latecomp", {"rows": rows, "summary": summ})
    print(json.dumps(summ, indent=1))


# ============================================================================================ completeness gate
def g7(workers):
    from . import posthoc_gate as pg
    pg.OUT = OUT / "posthoc_g7"
    analysis.scores = rescored
    iso = pg.isolated()
    pg.save("isolated", iso)
    pg.save("chain_changes", pg.chain_logs())
    chains_all(workers, src=pg.OUT / "chains", label="chains_g7")


# ============================================================================================ workload
def workload_split(label="chains", src=None):
    """Decision on every document of the five real chains: correct or silently wrong proposal, proposal for a
    document without a reference change, judged not relevant, written by the engineer, abstention without need."""
    src = src or MEASURED / "chains"
    rep = load(label)
    out = {}
    for c in chain.chains():
        if c.id not in REAL:
            continue
        events = {s.event.id: s.event for s in chain.stream(c.members, c.start)}
        wrong = rep["chains"][c.id]["in_chain_errors"]
        cnt = Counter()
        for r in chain.load(src, c):
            ev = events[r["event"]]
            if r["status"] == "empty" and r["delta"] is not None and ev.id not in wrong:
                cnt["judged not relevant"] += 1
            elif r["delta"] is not None:
                cnt["silently wrong proposal" if ev.id in wrong else
                    "correct proposal" if ev.gold else "proposal without effect"] += 1
            else:
                cnt["written by the engineer" if ev.gold else "abstained, no change needed"] += 1
        out[c.id] = dict(cnt)
    save(f"workload_{label}", out)
    return out


# ============================================================================================ monthly
def monthly():
    workload_split("chains")
    workload_split("chains_g7", OUT / "posthoc_g7" / "chains")
    out = {}
    for label in ("chains", "chains_g7"):
        rows = load(f"{label}_rows")
        for key, acc in rows.items():
            cid, cond = key.split("|")
            if cid not in REAL or cond not in ("base", "code"):
                continue
            name = {"base": "reviewer_g7" if label == "chains_g7" else "reviewer", "code": "code"}[cond]
            if label == "chains_g7" and cond == "code":
                continue
            months = defaultdict(lambda: [0, 0])
            for rs in acc.values():
                for r in rs:
                    k = f"{r['year']}-{r['month']:02d}"
                    months[k][0] += bool(r["at_payroll"])
                    months[k][1] += 1
            out.setdefault(cid, {})[name] = dict(months)
    save("monthly", out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("isolated", "report", "ablation", "chains", "lag", "late", "latecomp", "g7",
                                     "monthly"))
    ap.add_argument("--workers", type=int, default=18)
    a = ap.parse_args()
    t = time.time()
    if a.what in ("report", "monthly"):
        globals()[a.what]()
    else:
        globals()[a.what](a.workers)
    print("done in", round(time.time() - t), "s")
