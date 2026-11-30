"""Repeated drafts of the decisive proposals, as fixed in v2/work/repeat/PLAN.md (added analysis, 24 Nov 2026).

    env\\Scripts\\python -m v2.harness.repeat r1 [--mock] [--n 10]     PKB-AVCO-2024, frozen system
    env\\Scripts\\python -m v2.harness.repeat r2 [--mock] [--n 5]      E06 on the chain states of Company C and D
    env\\Scripts\\python -m v2.harness.repeat r4 [--mock] [--n 3]      PKB-AVCO-2024 with max_tokens 64000
    env\\Scripts\\python -m v2.harness.repeat report                    outcomes and the H1(a) substitution (no calls)

Model stages run the engine with the frozen view of the company layer (rescore._use_old_view), as the measured
runs did. A run whose output file exists is skipped, so a stage can resume. --mock uses the perfect drafter and
writes under repeat/mock (no cost)."""
import argparse
import hashlib
import json
import multiprocessing as mp
from dataclasses import replace
from types import SimpleNamespace

from pph21kbs import draft, pipeline  # noqa: E402

from . import WORK, analysis, chain, gold, instances, rescore, score, units
from . import testspace as ts
from .isolated import as_pipeline_event, run as run_isolated, set_dictionary
from .measure import DRAFTER, MEASURED, Background, _threads, config_measured
from .replay import Recorded

OUT = WORK / "repeat"
PLAN = OUT / "PLAN.md"
STAGE_LIMIT_USD = 14.0
REAL = ["SANSAN", "CENTEX", "TAEKWANG", "AVCO", "WIKA"]
E06_CHAINS = ["TAEKWANG", "AVCO"]


def plan_sha():
    return hashlib.sha256(PLAN.read_bytes()).hexdigest()


def _budget():
    """The OpenAI limit of this stage: the spend before its first call plus STAGE_LIMIT_USD (fixed once)."""
    path = OUT / "budget.json"
    if not path.exists():
        start = draft.spent_total(MEASURED / "calls", "openai")
        path.write_text(json.dumps({"openai_spent_before": start, "stage_limit_usd": STAGE_LIMIT_USD,
                                    "plan_sha256": plan_sha()}, indent=1), encoding="utf-8")
    b = json.loads(path.read_text(encoding="utf-8"))
    return b["openai_spent_before"] + b["stage_limit_usd"]


def real_client():
    led = draft.Ledger("repeat", root=MEASURED / "calls", total_limit_usd={"openai": _budget()})
    inner = draft.OpenAIClient(led, model=DRAFTER)
    inner.api = Background(inner.api.with_options(timeout=120.0, max_retries=3))
    return Recorded(inner)


def pkb_unit():
    inst = next(i for i in instances.REAL if i.id == "AVCO")
    return next(u for u in units.company_units([inst]) if u.event.id == "PKB-AVCO-2024")


def _chain(cid):
    return next(x for x in chain.chains() if x.id == cid)


# ------------------------------------------------------------------------------------------------ model stages
def r1(n, mock=False, tag="r1", max_tokens=None):
    rescore._use_old_view()
    u = pkb_unit()
    c0 = _chain("AVCO")
    assert u.base is not None and c0.start == u.event.issued, "step 0 of the chain must equal the isolated unit"
    root = OUT / ("mock" if mock else "") / tag
    cfg = config_measured() if max_tokens is None else replace(config_measured(), max_tokens=max_tokens)
    todo = [r for r in range(n) if not (root / f"{r:02d}" / "scores.jsonl").exists()]
    if mock:
        led = draft.Ledger(f"mock-{tag}", root=root / "calls")
        client = units.perfect_client(led, SimpleNamespace(event=u.event, expected=u.expected))
        for r in todo:
            run_isolated([u], client, led, cfg, f"mock-{tag}-{r:02d}", root / f"{r:02d}")
        return len(todo)
    client = real_client()
    sha = plan_sha()

    def work(r):
        with client.worker():
            out = root / f"{r:02d}"
            out.mkdir(parents=True, exist_ok=True)
            (out / "plan.sha256").write_text(sha, encoding="utf-8")
            run_isolated([u], client, client.ledger, cfg, f"m-repeat-{tag}-{r:02d}", out)
    _threads(work, todo)
    return len(todo)


def state_before(cid, event_id):
    """The member's knowledge base just before event_id in the measured chain (base condition), and the event."""
    c = _chain(cid)
    log = chain.load(MEASURED / "chains", c)
    k = next(i for i, row in enumerate(log) if row["event"] == event_id)
    kbs = rescore.replay(c, log[:k], "base")
    ev = next(s.event for s in chain.stream(c.members, c.start) if s.event.id == event_id)
    return c, kbs[c.members[0].id], ev


def classify(c, base, delta, ev):
    """The in-chain rule of analysis.in_chain_errors for one update on one state."""
    if delta is None:
        return {"outcome": "abstain"}
    inst = c.members[0]
    panel = analysis.panels_of(c)[inst.id]
    years = set(ts.event_years(ev))
    cases = [x for x in panel if x["tax_year"] in years]
    want = chain.lenient(base, gold.delta(ev.gold), "CHK-GOLD")
    try:
        got = chain.lenient(base, delta, "CHK-SYS")
        s = score.compare(score.Behaviour(got), score.Behaviour(want), cases, gold.omegas(ev))
        return {"outcome": s.outcome, "wrong_tuples": s.wrong_tuples, "tuples": s.tuples, "note": s.note}
    except Exception as e:  # noqa: BLE001 - an update that cannot be applied is an error
        return {"outcome": "silent_error", "note": str(e)[:200]}


def r2(n, mock=False):
    rescore._use_old_view()
    root = OUT / ("mock" if mock else "") / "r2"
    cfg = config_measured()
    jobs = []
    for cid in E06_CHAINS:
        c, base, ev = state_before(cid, "E06")
        jobs += [(cid, c, base, ev, r) for r in range(n) if not (root / cid / f"{r:02d}.json").exists()]
    if not jobs:
        return 0
    if mock:
        led = draft.Ledger("mock-r2", root=root / "calls")
    else:
        client, sha = real_client(), plan_sha()

    def work(job):
        cid, c, base, ev, r = job
        cl = units.perfect_client(led, SimpleNamespace(event=ev, expected=gold.delta(ev.gold))) if mock else client
        lg = led if mock else client.ledger
        ctx = cl.worker() if hasattr(cl, "worker") else _null()
        with ctx:
            set_dictionary(units.fields_of(c.members[0]))
            run_id = f"{'mock' if mock else 'm'}-repeat-r2-{cid}-{r:02d}"
            result = pipeline.run_document(as_pipeline_event(ev), base, cl, lg, cfg, run_id=run_id,
                                           out_dir=root / cid / "results")
            delta = score.delta_of(result, ev)
            row = {"chain": cid, "run": r, "event": ev.id, "status": result.get("status"),
                   "cost_usd": result.get("cost_usd"), **classify(c, base, delta, ev), "delta": delta}
            if not mock:
                row["plan_sha256"] = sha
            (root / cid).mkdir(parents=True, exist_ok=True)
            (root / cid / f"{r:02d}.json").write_text(json.dumps(row, ensure_ascii=False, default=str, indent=1),
                                                     encoding="utf-8")
            set_dictionary(None)
    if mock:
        for j in jobs:
            work(j)
    else:
        _threads(work, jobs)
    return len(jobs)


class _null:
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


# ------------------------------------------------------------------------------------------------ report
def _rows(tag, mock=False):
    root = OUT / ("mock" if mock else "") / tag
    out = []
    for d in sorted(p for p in root.glob("[0-9][0-9]") if (p / "scores.jsonl").exists()):
        row = json.loads((d / "scores.jsonl").read_text(encoding="utf-8").splitlines()[0])
        res = next((d / "results").glob("*.json"), None)
        delta = None
        if res is not None:
            result = json.loads(res.read_text(encoding="utf-8"))
            delta = score.delta_of(result, pkb_unit().event)
        out.append({"run": d.name, "outcome": row["outcome"], "status": row["status"], "cost_usd": row["cost_usd"],
                    "wrong_tuples": row.get("wrong_tuples"), "tuples": row.get("tuples"), "delta": delta})
    return out


def _chain_correct(args):
    """Payslips correct on the payroll date in one chain under a log (base) or under the code scenario."""
    cid, log, cond, frozen = args
    if frozen:
        rescore._use_old_view()
    c = _chain(cid)
    if cond == "code":
        log = [{"event": s.event.id, "instance": s.instance, "delta": None} for s in chain.stream(c.members, c.start)]
    rows = rescore.accuracy_rows(c, rescore.replay(c, log, cond), analysis.panels_of(c))
    flat = [r for rs in rows.values() for r in rs]
    return cid, cond, sum(r["at_payroll"] for r in flat), len(flat)


def substitution(decisions, frozen):
    """Pooled H1(a) difference for each step-0 decision of the Company D chain (None = abstention, the engineer
    writes the reference 26 days after issue), the other chains as logged."""
    logs = {cid: chain.load(MEASURED / "chains", _chain(cid)) for cid in REAL}
    items = [(cid, logs[cid], cond, frozen) for cid in REAL for cond in ("base", "code") if cid != "AVCO"]
    items.append(("AVCO", None, "code", frozen))
    variants = []
    for d in decisions:
        log = json.loads(json.dumps(logs["AVCO"]))
        log[0]["delta"] = d
        variants.append(log)
    items += [("AVCO", v, "base", frozen) for v in variants]
    with mp.Pool(min(10, len(items))) as p:
        res = p.map(_chain_correct, items)
    fixed = {(cid, cond): (k, n) for cid, cond, k, n in res[:9]}
    total = sum(n for (cid, cond), (k, n) in fixed.items() if cond == "code")
    other = sum(fixed[(cid, "base")][0] - fixed[(cid, "code")][0] for cid in REAL if cid != "AVCO")
    avco_code = fixed[("AVCO", "code")][0]
    return [round((other + k - avco_code) / total, 4) for _, _, k, _ in res[9:]]


def clopper_pearson(k, n):
    from math import comb

    def cdf(x, p):
        return sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(x + 1))

    def solve(f):
        lo, hi = 0.0, 1.0
        for _ in range(60):
            m = (lo + hi) / 2
            lo, hi = (m, hi) if f(m) else (lo, m)
        return round((lo + hi) / 2, 3)
    lower = 0.0 if k == 0 else solve(lambda p: 1 - cdf(k - 1, p) < 0.025)
    upper = 1.0 if k == n else solve(lambda p: cdf(k, p) > 0.025)
    return [lower, upper]


def report(mock=False):
    out = {"plan_sha256": plan_sha()}
    for tag in ("r1", "r4"):
        rows = _rows(tag, mock)
        if not rows:
            continue
        n = len(rows)
        counts = {o: sum(r["outcome"] == o for r in rows) for o in ("correct", "silent_error", "abstain")}
        decisions = [r["delta"] for r in rows]
        out[tag] = {"runs": n, "counts": counts,
                    "ci95": {o: clopper_pearson(k, n) for o, k in counts.items()},
                    "cost_usd": round(sum(r["cost_usd"] or 0 for r in rows), 4),
                    "rows": [{k: v for k, v in r.items() if k != "delta"} for r in rows]}
        if not mock:
            out[tag]["h1_frozen"] = substitution(decisions, True)
            out[tag]["h1_corrected"] = substitution(decisions, False)
    r2rows = [json.loads(p.read_text(encoding="utf-8"))
              for p in sorted((OUT / ("mock" if mock else "") / "r2").glob("*/[0-9][0-9].json"))]
    if r2rows:
        out["r2"] = {cid: {"runs": sum(r["chain"] == cid for r in r2rows),
                           "counts": {o: sum(r["chain"] == cid and r["outcome"] == o for r in r2rows)
                                      for o in ("correct", "silent_error", "abstain")},
                           "cost_usd": round(sum(r["cost_usd"] or 0 for r in r2rows if r["chain"] == cid), 4)}
                     for cid in E06_CHAINS}
    path = OUT / ("mock" if mock else "") / "report.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["r1", "r2", "r4", "report"])
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--n", type=int)
    a = ap.parse_args()
    if a.stage == "r1":
        print(r1(a.n or 10, a.mock))
    elif a.stage == "r4":
        print(r1(a.n or 3, a.mock, tag="r4", max_tokens=64000))
    elif a.stage == "r2":
        print(r2(a.n or 5, a.mock))
    else:
        print(json.dumps(report(a.mock), indent=1, default=str))
    if not a.mock and a.stage != "report":
        print("OpenAI spent, all measured ledgers: USD", draft.spent_total(MEASURED / "calls", "openai"))
