# Rerun of the other documents cut off by the output limit (written before any call of this stage)

Date: 30 November 2026. Decided by the authors after the rerun of Company D (v2/RERUN_COMPANY_D.md), so that every
document whose drafts were cut off by the old output limit of 32,000 tokens is run under the same raised limit.

## Documents

The ledgers of the measured runs show cut-off drafts of gpt-6.1-sol in only three documents. Company D is covered by
the rerun of Company D. The other two are:

1. PKB-CENTEX-2021 (Company B, labor agreement 2021) in the chained mode: step 0 of the chain of Company B, one of
   three drafts cut off, outcome abstention.
2. PKB-SANSAN-2021 (Company A, labor agreement 2021) in the isolated mode: two of three drafts cut off, outcome
   abstention.

No other regulation, distractor, prospective unit, or development draft of gpt-6.1-sol was cut off. The cut-off draft
of Claude Sonnet (PKB-CENTEX-2024, robustness run) is not rerun and is reported as a note.

## What changes

The same single change as in the rerun of Company D: the output limit of draft and repair calls is 128,000 tokens.
Model, prompts, gates G1-G6, consensus, repair round, maps, reviewer condition, and the frozen engine view are as in
the measured runs.

## What is run

1. Step 0 of the chain of Company B on the same base as the measured chain (the reference regulation layer known on
   1 January 2023), with the call ids of a full chain run (run id m-rerun-b), output
   v2/work/measured/rerun-trunc/chains.
   - If the step ends in an abstention, the engineer writes the agreement as in the measured chain, the knowledge base
     after step 0 is the same, and the rest of the chain of Company B stays as measured.
   - If the step ends in a proposal, the whole chain of Company B is run with run id m-rerun-b (step 0 is replayed from
     the recorded answers), and its result replaces the measured chain of Company B.
2. The isolated unit PKB-SANSAN-2021, run id m-rerun-a-iso, output v2/work/measured/rerun-trunc/isolated.

Hard spending limit: USD 14 on OpenAI above the spend before the first call of this stage (ledger rerun-trunc).
The total for this study's reruns then stays under the authors' budget of USD 25.

## Use of the results

The results are used whatever they are. The measured results are reported as well, and the departure is listed in
the table of departures. The paper is not updated until the authors have seen the results.
