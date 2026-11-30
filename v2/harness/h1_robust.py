"""H1 variants from the stored clusters (no model calls, no rescoring).

    env\\Scripts\\python -m v2.harness.h1_robust

Reads analysis_rev/chains.json (corrected engine) and analysis_rev/frozen_h1.json (frozen view) and writes
analysis_rev/h1_robust.json: the 48 planned pairs (labor agreements as a constant) and the 54 pairs (labor agreements
as pairs of their own) for both engines, a bootstrap over the five companies, and an exact sign test over them."""
import json
import random

from scipy import stats

from .rescore import OUT, REAL

SEED, BOOTS = 20261116, 10_000


def boot(values, fixed, total):
    rng = random.Random(SEED)
    bs = sorted((sum(rng.choice(values) for _ in values) + fixed) / total for _ in range(BOOTS))
    return {"pairs": len(values), "diff": (sum(values) + fixed) / total,
            "ci95": [bs[int(0.025 * BOOTS)], bs[int(0.975 * BOOTS) - 1]]}


def variants(clusters, unattributed, slips):
    total = sum(slips[c] for c in REAL)
    regs = [v for c in REAL for e, v in clusters[c].items() if not e.startswith("PKB")]
    pkb = [v for c in REAL for e, v in clusters[c].items() if e.startswith("PKB")]
    un = sum(unattributed[c] for c in REAL)
    return {"48": boot(regs, sum(pkb) + un, total), "54": boot(regs + pkb, un, total)}


if __name__ == "__main__":
    ch = json.loads((OUT / "chains.json").read_text(encoding="utf-8"))
    fz = json.loads((OUT / "frozen_h1.json").read_text(encoding="utf-8"))
    slips = {c: ch["chains"][c]["accuracy"]["base"]["payslips"] for c in REAL}
    out = {"corrected": variants({c: ch["chains"][c]["clusters"] for c in REAL},
                                 {c: ch["chains"][c]["unattributed"] for c in REAL}, slips),
           "frozen": variants({c: fz["chains"][c]["clusters"] for c in REAL},
                              {c: fz["chains"][c]["unattributed"] for c in REAL}, slips)}
    gain = {c: sum(ch["chains"][c]["clusters"].values()) + ch["chains"][c]["unattributed"] for c in REAL}
    rng = random.Random(SEED)
    bs = []
    for _ in range(BOOTS):
        pick = [rng.choice(REAL) for _ in REAL]
        bs.append(sum(gain[c] for c in pick) / sum(slips[c] for c in pick))
    bs.sort()
    ahead = sum(g > 0 for g in gain.values())
    behind = sum(g < 0 for g in gain.values())
    out["companies"] = {"gain": gain, "ahead": ahead, "behind": behind, "tied": len(REAL) - ahead - behind,
                        "bootstrap_ci95": [bs[int(0.025 * BOOTS)], bs[int(0.975 * BOOTS) - 1]],
                        "sign_test_p_two_sided": float(stats.binomtest(ahead, ahead + behind, 0.5).pvalue)}
    (OUT / "h1_robust.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))
