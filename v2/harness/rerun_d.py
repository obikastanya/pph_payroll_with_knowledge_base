"""Rerun of Company D with the output limit raised to 128,000 tokens, as fixed in v2/RERUN_COMPANY_D.md.

    env\\Scripts\\python -m v2.harness.rerun_d mock       chain and isolated unit with the perfect drafter (no cost)
    env\\Scripts\\python -m v2.harness.rerun_d run        the real run (chain of Company D and its isolated unit)
    env\\Scripts\\python -m v2.harness.rerun_d summary    summary.json from the logs (no model calls)
    env\\Scripts\\python -m v2.harness.rerun_d analyze    analysis.json: H1 and accuracy with the rerun chain (no calls)

Everything else equals the measured runs: config_measured() apart from max_tokens, the frozen engine view, direct
calls in background mode. A finished stage is not rerun: the chain is skipped when its log is complete, and the
isolated unit when its score exists. Model answers are recorded (replay store), so an interrupted run resumes
without paying twice."""
import argparse
import hashlib
import json
import threading
from dataclasses import replace

from pph21kbs import draft  # noqa: E402

from . import WORK, chain, dry_chain, rescore
from .isolated import run as run_isolated
from .measure import DRAFTER, MEASURED, Background, config_measured
from .replay import Recorded

MAX_TOKENS = 128_000
STAGE_LIMIT_USD = 15.0
PLAN = WORK.parent / "RERUN_COMPANY_D.md"
OUT = MEASURED / "rerun-d"
CHAIN_ID = "AVCO"
ORIGINAL_CHAIN_STEPS = 25


def pkb_unit():
    from . import instances, units
    inst = next(i for i in instances.REAL if i.id == CHAIN_ID)
    return next(u for u in units.company_units([inst]) if u.event.id == "PKB-AVCO-2024")


def plan_sha():
    return hashlib.sha256(PLAN.read_bytes()).hexdigest()


def cfg():
    c = replace(config_measured(), max_tokens=MAX_TOKENS)
    assert c.max_tokens == MAX_TOKENS and c.m == 3 and c.repair_rounds == 1
    return c


def the_chain():
    return next(x for x in chain.chains() if x.id == CHAIN_ID)


def _budget():
    path = OUT / "budget.json"
    if not path.exists():
        OUT.mkdir(parents=True, exist_ok=True)
        start = draft.spent_total(MEASURED / "calls", "openai")
        path.write_text(json.dumps({"openai_spent_before": start, "stage_limit_usd": STAGE_LIMIT_USD,
                                    "max_tokens": MAX_TOKENS, "plan_sha256": plan_sha()}, indent=1),
                        encoding="utf-8")
    b = json.loads(path.read_text(encoding="utf-8"))
    return b["openai_spent_before"] + b["stage_limit_usd"]


def real_client():
    led = draft.Ledger("rerun-d", root=MEASURED / "calls", total_limit_usd={"openai": _budget()})
    inner = draft.OpenAIClient(led, model=DRAFTER)
    inner.api = Background(inner.api.with_options(timeout=120.0, max_retries=3))
    return Recorded(inner)


class Capture:
    """Records the max_tokens of every call (mock check that the raised limit reaches the client)."""

    def __init__(self, inner, seen):
        self.inner, self.seen = inner, seen

    def complete(self, **kw):
        self.seen.append((kw.get("step"), kw.get("max_tokens")))
        return self.inner.complete(**kw)

    def complete_many(self, requests):
        for r in requests:
            self.seen.append((r.get("step"), r.get("max_tokens")))
        return self.inner.complete_many(requests)

    def __getattr__(self, name):
        return getattr(self.inner, name)


def _chain_done(out):
    path = out / f"{CHAIN_ID}.jsonl"
    return path.exists() and len(path.read_text(encoding="utf-8").splitlines()) == ORIGINAL_CHAIN_STEPS


def _isolated_done(out):
    return (out / "scores.jsonl").exists()


def mock():
    rescore._use_old_view()
    root = OUT.parent / "rerun-d-mock"
    led = draft.Ledger("mock-rerun-d", root=root / "calls")
    seen = []
    c = the_chain()
    chain.run(c, lambda step: Capture(dry_chain.client_for(led)(step), seen), led, cfg(), "mock-rerun-d",
              root / "chains")
    from types import SimpleNamespace
    from . import units
    u = pkb_unit()
    pc = Capture(units.perfect_client(led, SimpleNamespace(event=u.event, expected=u.expected)), seen)
    rows = run_isolated([u], pc, led, cfg(), "mock-rerun-d-iso", root / "isolated")
    log = chain.load(root / "chains", c)
    drafting = [t for s, t in seen if s in ("draft", "repair")]
    print(json.dumps({"chain_steps": len(log), "statuses": [r["status"] for r in log][:5],
                      "isolated": rows[0]["outcome"], "calls_by_step_and_limit": sorted({(s, t) for s, t in seen},
                                                                                       key=str),
                      "drafting_calls": len(drafting)}, indent=1))
    assert len(log) == ORIGINAL_CHAIN_STEPS, "chain length differs from the measured chain"
    assert drafting and set(drafting) == {MAX_TOKENS}, "the raised limit did not reach every draft or repair call"


def run():
    rescore._use_old_view()
    assert PLAN.exists()
    client = real_client()
    sha = plan_sha()
    c = the_chain()
    out_chain, out_iso = OUT / "chains", OUT / "isolated"
    (OUT / "plan.sha256").write_text(sha, encoding="utf-8")

    def do_chain():
        if _chain_done(out_chain):
            return
        with client.worker():
            chain.run(c, lambda step: client, client.ledger, cfg(), "m-rerun-d", out_chain)

    def do_isolated():
        if _isolated_done(out_iso):
            return
        with client.worker():
            run_isolated([pkb_unit()], client, client.ledger, cfg(), "m-rerun-d-iso", out_iso)

    ts = [threading.Thread(target=do_chain), threading.Thread(target=do_isolated)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    summary()


def summary(root=OUT, ledger_path=None):
    ledger_path = ledger_path or MEASURED / "calls" / "rerun-d" / "calls.jsonl"
    calls = []
    if ledger_path.exists():
        calls = [json.loads(line) for line in ledger_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    per_event = {}
    for r in calls:
        e = per_event.setdefault((r.get("event"), "isolated" if "rerun-d-iso" in r["call_id"] else "chain"),
                                 {"calls": 0, "cut_off": 0, "errors": 0, "cost_usd": 0.0, "max_output": 0})
        e["calls"] += 1
        e["cut_off"] += r.get("stop_reason") == "incomplete"
        e["errors"] += bool(r.get("error")) and r.get("stop_reason") != "incomplete"
        e["cost_usd"] = round(e["cost_usd"] + (r.get("cost_usd") or 0), 6)
        e["max_output"] = max(e["max_output"], (r.get("usage") or {}).get("output", 0) or 0)
    out = {"plan_sha256": plan_sha(), "max_tokens": MAX_TOKENS,
           "budget": json.loads((root / "budget.json").read_text(encoding="utf-8")) if (root / "budget.json").exists() else None,
           "total_cost_usd": round(sum(r.get("cost_usd") or 0 for r in calls), 4),
           "calls": len(calls), "cut_off": sum(r.get("stop_reason") == "incomplete" for r in calls)}
    c = the_chain()
    if (root / "chains" / f"{CHAIN_ID}.jsonl").exists():
        log = chain.load(root / "chains", c)
        out["chain"] = [{"k": r["k"], "event": r["event"], "status": r["status"], "how": r["how"],
                         "has_delta": r["delta"] is not None, "cost_usd": r["cost_usd"],
                         **{k: v for k, v in per_event.get((r["event"], "chain"), {}).items() if k != "cost_usd"}}
                        for r in log]
    if (root / "isolated" / "scores.jsonl").exists():
        row = json.loads((root / "isolated" / "scores.jsonl").read_text(encoding="utf-8").splitlines()[0])
        out["isolated"] = {k: row.get(k) for k in ("event", "status", "outcome", "tuples", "wrong_tuples", "note",
                                                    "cost_usd")}
        out["isolated"].update(per_event.get(("PKB-AVCO-2024", "isolated"), {}))
    (root / "summary.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "chain"}, indent=1, default=str))
    return out


def analyze(root=OUT):
    """H1 over the 48 planned pairs with the rerun chain of Company D in place of the measured one (the other four
    chains as measured), for the frozen view and the corrected engine, and the wrong events of the rerun chain."""
    from . import analysis, h1
    src = MEASURED / "chains"
    logs = {cid: chain.load(src, next(x for x in chain.chains() if x.id == cid)) for cid in h1.REAL}
    logs[CHAIN_ID] = chain.load(root / "chains", the_chain())
    res = {"frozen": h1.h1(logs, True), "corrected": h1.h1(logs, False)}
    rescore.kbmod.View._visible = h1._CORRECTED_VIEW
    c = the_chain()
    res["wrong_events_corrected"] = analysis.in_chain_errors(c, logs[CHAIN_ID], analysis.panels_of(c))
    (root / "analysis.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(json.dumps({v: {k: res[v][k] for k in ("diff", "ci95", "base", "code")} for v in ("frozen", "corrected")},
                     indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["mock", "run", "summary", "analyze"])
    ap.add_argument("--mock-data", action="store_true", help="summary/analyze on the mock output")
    a = ap.parse_args()
    mroot = OUT.parent / "rerun-d-mock"
    if a.stage == "summary" and a.mock_data:
        summary(mroot, mroot / "calls" / "mock-rerun-d" / "calls.jsonl")
    elif a.stage == "analyze" and a.mock_data:
        analyze(mroot)
    else:
        {"mock": mock, "run": run, "summary": summary, "analyze": analyze}[a.stage]()
