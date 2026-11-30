# Rerun of Company D with a raised output limit (written before any call of this stage)

Date: 30 November 2026. Decided by the authors with their supervisor after the measured runs.

## Reason

In the measured chain of Company D (AVCO), the drafts that encoded the whole labor agreement PKB-AVCO-2024 stopped at
the output limit of 32,000 tokens (a default of the API client, never reached on development data). Only a short,
incomplete draft finished, passed the gates, and was approved. Ten repeated runs with the same limit (24 Nov 2026,
v2/work/repeat) cut off 22 of 30 drafts. The output limit is a technical resource setting and not a rule of the
system, so the authors treat this failure as technical.

## What changes

Only the output limit of the draft and repair calls (pipeline Config.max_tokens): 32,000 -> 128,000 tokens, four
times the old limit. The API accepted a limit of 10,000,000 in the probe of 30 Nov 2026, so the limit is a client
parameter. The relevance call keeps the client default of 32,000, which no relevance answer came near. The limit only cuts answers that reach it, so every
document of the other four companies, which finished below 32,000 tokens, would give the same answers under the new
limit. No other change: same model (gpt-6.1-sol), prompts, gates G1-G6, consensus, repair round, document maps,
reviewer condition, and the frozen engine view (rescore._use_old_view), as in the measured runs and in R1.

No rule that abstains on cut-off drafts is added.

## What is run (once each, no reruns of a finished stage)

1. The whole chain of Company D (25 documents from its installation on 1 April 2024), base condition, direct calls in
   background mode, run id m-rerun-d, output v2/work/measured/rerun-d/chains.
2. The isolated unit PKB-AVCO-2024, run id m-rerun-d-iso, output v2/work/measured/rerun-d/isolated.

Hard spending limit: USD 15 on OpenAI above the spend before the first call of this stage (ledger rerun-d).

## Use of the results

The results are used whatever they are, including a silent error or an abstention. The original chain of Company D,
the ten repeated runs, and this rerun are all reported, and the departure is listed in the table of departures with
its reason. The paper is not updated until the authors have seen the results.

## Interruption and resume (30 November 2026)

The run started at 16:04. At 16:48 four calls failed with a network connection error (drafts 2 and 3 of
PKB-AVCO-2024 in the chain, and the repairs of drafts 2 and 3 of the isolated unit). The laptop then lost power at
about 19:33, when the chain had finished 22 of its 25 steps and USD 5.52 had been spent. The state at that moment is
kept unchanged in v2/work/measured/rerun-d-interrupted-20261130 (logs, results, isolated score, and the ledger).
At that moment the chain had abstained on the agreement at step 0 (draft 1 complete at 43,389 output tokens but
failing G6 after repair, drafts 2 and 3 lost to the connection error), and the isolated unit had abstained (three
complete drafts, the longest 47,485 output tokens, none cut off, all failing a gate).

The run was resumed at 20:26 in the same way as the measured runs after network failures: every logged model answer
is replayed unchanged, and every call without a logged answer, including the four calls lost to the connection error,
is sent again. Both outcomes, before and after the resume, are reported.

## Recorded numbers

Every call is in v2/work/measured/calls/rerun-d/calls.jsonl. The script writes v2/work/measured/rerun-d/summary.json
(per step: event, status, decision, cost, cut-off drafts; isolated outcome; totals) and, without model calls,
v2/work/measured/rerun-d/analysis.json (H1 with the rerun chain for the frozen and the corrected engine, per-company
accuracy, wrong events in the chain).
