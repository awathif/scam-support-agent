# Cost estimate

The Luna runs on 10 December 2026 recorded usage on 90 of 120 cases. Total usage was 13,852 input and 1,412 output tokens, giving means of 115.43 input and 11.77 output tokens per case across all 120. The standard uncached rates used in the report were USD 0.10 per million input tokens and USD 0.50 per million output tokens. [Saved Luna evaluation](../results/results_luna_evaluation.json) · [OpenAI GPT-6 Luna pricing](https://developers.openai.com/api/docs/models/gpt-6-luna)

| Provider estimate | Local only | GPT-6 Luna |
| --- | ---: | ---: |
| 120-case sample | USD 0 | USD 0.0020912 |
| Per case | USD 0 | USD 0.00001743 |
| 20,000 cases per month | USD 0 | USD 0.3485 |

The formula is `(input × 0.10 + output × 0.50) / 1,000,000` for the sample and scales from its per-case average. The estimate assumes the same case mix and configuration, and excludes compute, storage, tax and reviewer handling. The bill can differ due to routing and cache pricing.

Both configurations recorded 116 shift-counted handovers out of 120 cases. If one human-handled case costs RM12 (Annex A9) and the same observed rate applies to 20,000 cases, the illustrative cost is RM11.60 per incoming case or RM232,000 monthly. This calculation uses one handling charge per recorded handover and excludes proposal-only reviews. Loss and complaint economics are in [CR-001](POLICY.md#cr-001-decision-record).
