"""Rerun of the other cut-off documents with the output limit raised to 128,000 tokens (v2/RERUN_TRUNCATED.md).

    env\\Scripts\\python -m v2.harness.rerun_trunc mock      step 0 of Company B and isolated PKB-SANSAN-2021, perfect drafter
    env\\Scripts\\python -m v2.harness.rerun_trunc run       the real run of both
    env\\Scripts\\python -m v2.harness.rerun_trunc full_b    the whole chain of Company B (only if step 0 proposed)
    env\\Scripts\\python -m v2.harness.rerun_trunc summary   summary.json from the logs (no model calls)
"""
import argparse
import hashlib
import json
import threading
from types import SimpleNamespace

from pph21kbs import draft, pipeline  # noqa: E402

from . import WORK, chain, dry_chain, gold, instances, rescore, units
from .isolated import as_pipeline_event, run as run_isolated, set_dictionary
from .measure import DRAFTER, MEASURED, Background
from .replay import Recorded
from .rerun_d import MAX_TOKENS, Capture, cfg

STAGE_LIMIT_USD = 14.0
PLAN = WORK.parent / "RERUN_TRUNCATED.md"
OUT = MEASURED / "rerun-trunc"
CHAIN_B, PKB_B = "CENTEX", "PKB-CENTEX-2021"
INST_A, PKB_A = "SANSAN", "PKB-SANSAN-2021"


def plan_sha():
    return hashlib.sha256(PLAN.read_bytes()).hexdigest()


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
    led = draft.Ledger("rerun-trunc", root=MEASURED / "calls", total_limit_usd={"openai": _budget()})
    inner = draft.OpenAIClient(led, model=DRAFTER)
    inner.api = Background(inner.api.with_options(timeout=120.0, max_retries=3))
    return Recorded(inner)


def chain_b():
    return next(x for x in chain.chains() if x.id == CHAIN_B)


def unit_a():
    inst = next(i for i in instances.REAL if i.id == INST_A)
    return next(u for u in units.company_units([inst]) if u.event.id == PKB_A)


def step0_b(client_for_step, ledger, out_root, run_id):
    """Step 0 of the chain of Company B exactly as chain.run executes it (same base, config, and call ids)."""
    c = chain_b()
    step = chain.stream(c.members, c.start)[0]
    ev = step.event
    assert ev.id == PKB_B and step.instance == c.members[0].id
    base = gold.chain().known_on(c.start)
    set_dictionary(units.fields_of(c.members[0]))
    ucfg = pipeline.Config(**{**cfg().__dict__, "policy_omega": ev.issued})
    result = pipeline.run_document(as_pipeline_event(ev), base, client_for_step(step), ledger, ucfg,
                                   run_id=f"{run_id}-{c.id}-00", out_dir=out_root / "chains" / "results" / c.id,
                                   policies=(ev.document,))
    set_dictionary(None)
    update, how = chain._decision(ev, result)
    row = {"k": 0, "event": ev.id, "status": result.get("status"), "how": how, "has_delta": how == "system",
           "cost_usd": result.get("cost_usd")}
    (out_root / "chains").mkdir(parents=True, exist_ok=True)
    (out_root / "chains" / "step0.json").write_text(json.dumps(row, indent=1, default=str), encoding="utf-8")
    return row


def mock():
    rescore._use_old_view()
    root = OUT.parent / "rerun-trunc-mock"
    led = draft.Ledger("mock-rerun-trunc", root=root / "calls")
    seen = []
    row = step0_b(lambda step: Capture(dry_chain.client_for(led)(step), seen), led, root, "mock-rerun-b")
    u = unit_a()
    pc = Capture(units.perfect_client(led, SimpleNamespace(event=u.event, expected=u.expected)), seen)
    iso = run_isolated([u], pc, led, cfg(), "mock-rerun-a-iso", root / "isolated")
    drafting = [t for s, t in seen if s in ("draft", "repair")]
    print(json.dumps({"step0_b": row, "isolated_a": iso[0]["outcome"], "drafting_calls": len(drafting),
                      "limits": sorted({(s, t) for s, t in seen}, key=str)}, indent=1, default=str))
    assert drafting and set(drafting) == {MAX_TOKENS}


def run():
    rescore._use_old_view()
    client = real_client()
    (OUT / "plan.sha256").write_text(plan_sha(), encoding="utf-8")

    def do_b():
        if (OUT / "chains" / "step0.json").exists():
            return
        with client.worker():
            step0_b(lambda step: client, client.ledger, OUT, "m-rerun-b")

    def do_a():
        if (OUT / "isolated" / "scores.jsonl").exists():
            return
        with client.worker():
            run_isolated([unit_a()], client, client.ledger, cfg(), "m-rerun-a-iso", OUT / "isolated")

    ts = [threading.Thread(target=do_b), threading.Thread(target=do_a)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    summary()


def full_b():
    """Only when step 0 proposed: the whole chain of Company B; step 0 replays from the recorded answers."""
    row = json.loads((OUT / "chains" / "step0.json").read_text(encoding="utf-8"))
    assert row["how"] == "system", "step 0 abstained, so the measured chain of Company B stands"
    rescore._use_old_view()
    client = real_client()
    with client.worker():
        chain.run(chain_b(), lambda step: client, client.ledger, cfg(), "m-rerun-b", OUT / "chains")
    summary()


def summary():
    path = MEASURED / "calls" / "rerun-trunc" / "calls.jsonl"
    calls = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()] if path.exists() else []
    out = {"plan_sha256": plan_sha(), "max_tokens": MAX_TOKENS,
           "budget": json.loads((OUT / "budget.json").read_text(encoding="utf-8")) if (OUT / "budget.json").exists()
           else None,
           "total_cost_usd": round(sum(r.get("cost_usd") or 0 for r in calls), 4), "calls": len(calls),
           "cut_off": sum(r.get("stop_reason") == "incomplete" for r in calls),
           "errors": sum(bool(r.get("error")) and r.get("stop_reason") != "incomplete" for r in calls),
           "max_output": max([(r.get("usage") or {}).get("output", 0) or 0 for r in calls] or [0])}
    if (OUT / "chains" / "step0.json").exists():
        out["step0_company_b"] = json.loads((OUT / "chains" / "step0.json").read_text(encoding="utf-8"))
    if (OUT / "chains" / f"{CHAIN_B}.jsonl").exists():
        out["chain_company_b"] = [{k: r[k] for k in ("k", "event", "status", "how")}
                                  for r in chain.load(OUT / "chains", chain_b())]
    if (OUT / "isolated" / "scores.jsonl").exists():
        row = json.loads((OUT / "isolated" / "scores.jsonl").read_text(encoding="utf-8").splitlines()[0])
        out["isolated_company_a"] = {k: row.get(k) for k in ("event", "status", "outcome", "tuples", "wrong_tuples",
                                                               "note", "cost_usd")}
    out["drafts"] = [{"call_id": r["call_id"], "step": r["step"], "stop_reason": r.get("stop_reason"),
                      "error": str(r.get("error") or "")[:80], "output": (r.get("usage") or {}).get("output"),
                      "cost_usd": r.get("cost_usd")} for r in calls if r["step"] in ("draft", "repair")]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "summary.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "drafts"}, indent=1, default=str))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["mock", "run", "full_b", "summary"])
    {"mock": mock, "run": run, "full_b": full_b, "summary": summary}[ap.parse_args().stage]()
