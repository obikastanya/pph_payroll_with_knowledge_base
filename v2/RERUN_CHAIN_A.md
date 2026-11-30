# Rerun of step 0 of the chain of Company A (written before any call of this stage)

Date: 1 December 2026. Decided by the authors after the recomputation of the chain analyses, when a check of all
ledgers found one more call of gpt-6.1-sol cut off by the old output limit of 32,000 tokens that
v2/RERUN_TRUNCATED.md had missed:

- PKB-SANSAN-2021 (Company A, labor agreement 2021) in the chained mode, step 0 of the chain of Company A:
  the repair call of draft 3 stopped at 32,000 output tokens (call m-chain-SANSAN-00-PKB-SANSAN-2021-draft3-repair1),
  outcome abstention.

The check covered every ledger under v2/work/measured/calls. Apart from the documents already rerun (Company D, step 0
of Company B, isolated PKB-SANSAN-2021), no other call of gpt-6.1-sol was cut off. The cut-off draft of Claude Sonnet
(PKB-CENTEX-2024, robustness run) is not rerun, by decision of the authors.

## What changes

The same single change as in the earlier reruns: the output limit of draft and repair calls is 128,000 tokens. Model,
prompts, gates G1-G6, consensus, repair round, maps, reviewer condition, and the frozen engine view are as in the
measured runs.

## What is run

1. Step 0 of the chain of Company A on the same base as the measured chain, with the call ids of a full chain run
   (run id m-rerun-a), output v2/work/measured/rerun-a/chains.
   - If the step ends in an abstention, the engineer writes the agreement as in the measured chain, the knowledge base
     after step 0 is the same, and the rest of the chain of Company A stays as measured.
   - If the step ends in a proposal, the whole chain of Company A is run with run id m-rerun-a (step 0 is replayed from
     the recorded answers), and its result replaces the measured chain of Company A.

Hard spending limit: USD 13 on OpenAI above the spend before the first call of this stage (ledger rerun-a), which
keeps the total of the reruns within the authors' budget of USD 25.

## Use of the results

The results are used whatever they are, as for the earlier reruns.
