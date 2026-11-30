"""Probe the largest output limit that gpt-6.1-sol accepts (for the Company D rerun, 30 Nov 2026).

A request with an output limit above the model's maximum is rejected before generation, at no cost, and the error
names the maximum. A second tiny request at that maximum confirms it. Both calls are logged in the ledger
"rerun-d-probe".

    env\\Scripts\\python -m v2.harness.rerun_d_probe
"""
import json

from pph21kbs import draft  # noqa: E402

from .measure import DRAFTER, MEASURED

SCHEMA = {"type": "object", "properties": {"ok": {"type": "boolean"}}, "required": ["ok"],
          "additionalProperties": False}


def call(client, limit, tag):
    _, parsed, entry = client.complete(system="Return JSON.", prefix=[], user="Return ok = true.", schema=SCHEMA,
                                       schema_name="probe", effort="low", step="probe", call_id=f"rerun-d-probe-{tag}",
                                       max_tokens=limit)
    return {"limit": limit, "error": entry.get("error"), "cost_usd": entry.get("cost_usd"), "parsed": parsed,
            "model_reported": entry.get("model_reported")}


if __name__ == "__main__":
    led = draft.Ledger("rerun-d-probe", root=MEASURED / "calls", total_limit_usd={"openai": 1000.0})
    c = draft.OpenAIClient(led, model=DRAFTER)
    print(json.dumps(call(c, 10_000_000, "too-large"), indent=1, default=str))
