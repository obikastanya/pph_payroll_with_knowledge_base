# v2_archive

Analyses of the v2 study that are not used in the paper, kept for reference. Nothing here is imported by v2.

| File | Content |
|---|---|
| harness/repeat.py | Ten repeated drafts of the Company D labor agreement under the 32,000-token output limit (24 Nov 2026) |
| repeat_PLAN.md, repeat_report.json | The plan and the result of those ten runs |
| harness/two_runs.py | Replay of the Company D chain with the outcome of its isolated run |
| harness/posthoc_gate.py | Completeness gate G7, defined after the measured runs and evaluated by replay |
| harness/rootcause_mech.py | A mechanical root-cause rule that failed in four of five chained cases |

The code is kept as it was. It imports from `v2.harness` and runs only if moved back there.

`work/` holds the raw data of these analyses and the working results that the latest runs replaced
(`work/replaced_by_latest_runs`). Like `v2/work`, it stays local and is not committed.
