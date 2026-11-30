# Repeated drafts of the decisive proposals (added analysis, written before any call of this stage)

Written 2026-11-24, after the measured runs and their analysis, in response to the review finding that the
Company D result rests on one stochastic proposal. The analysis is an addition to the plan of 16 Nov 2026 and is
reported as such (Table of deviations). Its SHA-256 is written in the first line of every output of this stage.

Log finding that motivated R1 and R4 (no model calls): every draft of the Company D labor agreement
(PKB-AVCO-2024) that tried to encode the whole agreement stopped at the output limit of 32,000 tokens
(chain: 3 of 4 answered drafts, isolated run 1: 2 of 2), and the one draft that finished was short.

## Fixed design (no stopping rule, no reruns of a failed call beyond the client's own retries)

R1. Frozen system, PKB-AVCO-2024, 10 independent pipeline runs. Base, dictionary, configuration, and model
    are those of chain step 0 of Company D (config_measured, gpt-6.1-sol, max_tokens 32000, direct calls in
    background mode), the engine with the frozen view of the company layer (rescore._use_old_view).
    Outcome per run: correct, silent error, or abstention, scored as the isolated unit is scored.
    Report: counts with Clopper-Pearson 95% intervals; the pooled H1(a) difference over the five real chains
    when each run's decision replaces step 0 of the Company D chain and all other logged steps stay as they
    are (frozen and corrected engine).

R2. Frozen system, E06 (PMK 10/2025) on the chain states of Company C (TAEKWANG) and Company D (AVCO) just
    before E06, rebuilt from the logged steps. 5 runs each. Outcome against the reference update applied to
    the same state (analysis.in_chain_errors rule).

R4. Sensitivity, not the frozen system: R1 with max_tokens 64000, 3 runs. Same outcome and report.

Order: R1, R2, R4. Hard spending limit of this stage: USD 22 on the OpenAI ledgers. If the limit is reached,
the stage stops and the completed runs are reported with the number that did not run.

## Known approximation

Later steps of the Company D chain keep their logged drafts, which were written on the knowledge base that held
the original proposal. A different step-0 decision could have changed those drafts. The report says so.
