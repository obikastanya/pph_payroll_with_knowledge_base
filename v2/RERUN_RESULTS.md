# Results of the reruns with the raised output limit (30 November 2026)

Plans: v2/RERUN_COMPANY_D.md and v2/RERUN_TRUNCATED.md, both committed before their first call. Only the output
limit of draft and repair calls changed (32,000 -> 128,000 tokens). Raw data: v2/work/measured/rerun-d,
v2/work/measured/rerun-trunc, v2/work/measured/rerun-d-interrupted-20261130, and the ledgers
v2/work/measured/calls/rerun-d, rerun-trunc, rerun-d-probe.

## Cost

| Stage | Calls | Cut off | Cost (USD) |
|---|---|---|---|
| Probe of the output limit | 1 | 0 | 0.0002 |
| Company D: chain (25 steps) and isolated PKB-AVCO-2024 | 162 (incl. replayed) | 0 | 8.12 |
| Company B step 0 (PKB-CENTEX-2021) and isolated PKB-SANSAN-2021 | 14 | 0 | 3.66 |
| **Total** | | | **11.78** |

OpenAI spend of all measured ledgers: 101.29 before the reruns, 113.07 after.

## Company D

- Chain, step 0 (PKB-AVCO-2024): abstention. Three complete drafts (draft 1: 43,389 output tokens). Final gate
  failures after repair: G6 (inputs absent from the payroll data), G2 (validity date without a supporting quote), G6.
  The engineer writes the agreement 26 days after issue. Steps 1-24 as listed in rerun-d/summary.json.
- Isolated PKB-AVCO-2024: abstention. Three complete drafts (longest 47,485 output tokens). Final gate failures:
  G4 (engine fixed-point error), G1, G1.
- Interruption: four calls lost to a connection error at 16:48 and a power loss at 19:33 (step 22 of 25). Resumed at
  20:26 with all logged answers replayed and the four lost calls sent again. The decisions of steps 0-21 were the same
  before and after the resume.

## H1(a) with the rerun chain of Company D (other four chains as measured)

| Engine | Reviewer condition | Code-based update | Difference, 48 planned pairs [95% interval] |
|---|---|---|---|
| Frozen view | 0.9736 | 0.9511 | +0.0224 [-0.0064, 0.0512] |
| Corrected | 0.9624 | 0.9400 | +0.0224 [-0.0064, 0.0512] |

Company D: reviewer 0.9686, code 0.9686 (corrected engine). The lower bound -0.0064 lies above the margin of -0.01.
The pre-specified comparison rule still counts E10 (153 of 606 tuples) and E11 (305 of 610) as wrong in the chain of
Company D, exactly as in the measured chain, and these updates change no payslip on the payroll date.

Measured result for comparison: -0.109 [-0.168, -0.061] frozen, -0.104 [-0.163, -0.056] corrected.

## Other cut-off documents

- Company B, step 0 (PKB-CENTEX-2021): abstention, as measured. Three complete drafts (longest 31,632 output tokens),
  final gate failures G2, G6, G2. The measured chain of Company B therefore stands unchanged.
- Company A, isolated PKB-SANSAN-2021: abstention, as measured. Three complete drafts (longest 39,708 output tokens),
  final gate failures G2, G2, G6.

## Summary

With the raised limit no draft was cut off. All 12 complete drafts of the three labor agreements failed a gate, mostly
G6 (inputs absent from the payroll data) and G2 (dates without a supporting quote), so the system abstained on all
three. Only the result of Company D changes, from an approved incomplete agreement to an abstention.

## Company A, chain step 0 (PKB-SANSAN-2021), rerun 1 Dec 2026 (plan: RERUN_CHAIN_A.md)

- The measured step had a repair answer cut off at the 32,000-token limit. Rerun with run id m-rerun-a and a limit of
  128,000 output tokens: 7 calls, none cut off, longest 30,676 output tokens, cost USD 1.9455.
- Result: abstention, as measured (final gate failures G1, G1, G6). The engineer writes the agreement, the knowledge
  base after step 0 is the same, and the rest of the chain of Company A stays as measured.
- Applied: the result file and the step-0 cost (1.7165 -> 1.9455) replaced in v2/work/measured/chains; old files in
  v2_archive/work/replaced_by_latest_runs/chains. Chain cost of Company A 8.80, five real chains 33.07, all measured
  runs 90.52. Payslip accuracy and H1 unchanged.
