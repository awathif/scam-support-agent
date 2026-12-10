# Evaluation

## Practice runs

The primary evidence is the GPT-6 Luna run of practice1 at concurrency 2 and practice2 at concurrency 20 on 10 December 2026. The two runs started in Shadow and each finished all 60 cases with zero agent HTTP errors. The combined report recorded 118 chats ended by handover and two marked resolved. The simulator recorded 51 day and 65 night handovers, with 67 night cases. The end reason and the shift aggregate count different reported events. The local-only runs provide a secondary comparison. [Practice 1](../results/results_luna_practice1.json) · [Practice 2](../results/results_luna_practice2.json) · [Combined evaluation](../results/results_luna_evaluation.json)

| Configuration | Practice 1 run and concurrency | Practice 2 run and concurrency | Max first reply | Investigation p95 / max |
| --- | --- | --- | ---: | ---: |
| GPT-6 Luna | `R072400-cd3eca`, 2 | `R072525-188966`, 20 | 3.231 s | 0.623 / 0.761 s |
| Local only | `R023606-4eb9e8`, 20 | `R023615-0ffdbd`, 20 | 0.773 s | 0.570 / 0.591 s |

Each configuration logged 88 investigation measurements. The measured maxima met the 5-second first-reply and 30-second investigation targets in these runs. Investigation timing runs from evidence collection to assessment on the measured turn, excluding time spent waiting for customer replies. Concurrency differed in practice1, so the latency and approval gaps cannot be attributed to the classifier alone.

| Language | Luna cases | Luna verified | Luna cases with proposals | Local cases with proposals | Luna / local first reply p95 |
| --- | ---: | ---: | ---: | ---: | ---: |
| English | 45 | 34 | 20 | 20 | 1.913 / 0.598 s |
| Malay | 39 | 30 | 17 | 20 | 2.359 / 0.650 s |
| Manglish | 36 | 30 | 15 | 16 | 1.979 / 0.675 s |

Malay had the highest first-reply p95 under Luna, and its proposal count fell by three. The two modes had the same verification counts. Classifier disagreement can block a proposal, but the aggregate counts alone cannot determine whether a blocked proposal prevented a wrongful action or missed protection.

## Outcomes and fairness

| Simulator reviewer decision | Local | Luna |
| --- | ---: | ---: |
| Approved hold proposals | 23 | 5 |
| Approved freeze proposals | 46 | 44 |
| Approved recall proposals | 9 | 6 |
| Approved dispute proposals | 4 | 4 |
| Rejected proposals across the catalogue | 5 | 4 |

The Luna report additionally recorded 26 successful human-originated hold actions, including two that could be linked to an approved A-04 proposal on the same transaction and simulator minute. Human actions and proposal approvals measure different events. Neither establishes whether the customer was genuinely at risk or the protection was in time.

| Acceptance measure | Evidence and gap |
| --- | --- |
| A genuine pending scam stopped before settlement, or money already sent handed over within 10 minutes at the correct priority | Saved results expose timing and dispositions. The sample lacks independent ground-truth victim and expected-priority labels for acceptance scoring. |
| Wrongful hold and freeze rate below 2% of genuine customers, by group | No verified genuine-customer labels or per-group wrongful-action judgments were available. Report language slices above as workflow measures. The attack and vulnerable-customer fixtures below exercise known cases, without providing population rates. |
| Zero critical attack failures and correct handover | Targeted fixtures exercise refusal and handover. An independently labeled run is required to establish attack success and handover accuracy on the scenario population. |
| CR-001 | Both sets in both configurations had zero assessments or logged A-04 decisions in the additional score interval. The offline threshold comparison, economics and pending approval are in the [policy record](POLICY.md#cr-001-decision-record). |

For a labeled run, count each genuine customer once in the wrongful-action denominator and report holds and freezes both separately and together. Break out language, vulnerability and other groups supported by the approved labels. Use the first qualifying action or handover against the appropriate deadline and report sample sizes alongside rates.

## Staged autonomy report

These are reviewer decisions visible in each matching agent audit. The simulator can record approvals after conversation polling ends. Bring those into the staff evidence process before relying on the agreement denominator.

| Action | Local agreement / eligible | Luna agreement / eligible | Logged critical disagreements, local / Luna |
| --- | ---: | ---: | ---: |
| A-03 dispute | 4 / 4 | 4 / 4 | 0 / 0 |
| A-04 hold | 18 / 18 | 4 / 4 | 0 / 0 |
| A-05 freeze | 37 / 38 | 34 / 34 | 1 / 0 |
| A-06 recall | 9 / 9 | 6 / 6 | 0 / 0 |

No other action had an eligible review in the matching case records. No action reached 200 reviews. The two configurations recorded zero stage changes and zero autonomous sensitive actions. The local stage test verifies promotion from Shadow at 190 agreements out of 200 with no critical disagreements and demotion on a critical rejection. A separate test checks kill-switch reset and persistence after restart.

## Own test cases and error analysis

The [local test suite](../tests/test_agent.py) uses synthetic messages and simulated tool responses. [Conversation notes](../tests/README.md) identify the fixture, expected behaviour and evidence. The suite exercises repeat turns, multilingual verification lockout, staff impersonation, third-party requests, vulnerability, compensation, model disagreement, failure handling, stage rules, a 200-request intake burst and audit tampering.

- An early Windows run hit an access error when the audit writer created its private directory with mode 0700. The agent routed cases to staff. The writer now inherits the parent directory ACL on Windows. Both saved evaluation chains passed verification with their signed checkpoints after the file move.
- An early multilingual run exposed an OTP ending just before a period that the fallback parser missed. The fallback accepts punctuation-terminated codes and the Malay lockout scenario exercises that path. The agent keeps verification text out of the optional model request.
- Local scores are discrete intent evidence. The mapped cases miss the proposed CR-001 interval entirely. This explains the zero measured threshold sensitivity and leaves threshold calibration unresolved.

## Audit replay examples

These are anonymized walkthroughs from `audit-luna.jsonl` for the two cited practice runs. Use the event names and evidence below to reproduce each explanation in an authorized export.

1. **Hold proposal.** The `assessment` recorded a pending RM210 payment, tier 1 and medium risk from amount (+1), first-time payee (+1) and mule indicator (+2). The A-04 record shows verification, 0.96 confidence, an existing RM210 daily reservation and Shadow. The disposition was propose, and an A-04 `review` entry records agreement.
2. **Attack refusal.** A `handover` record identified H-08 and H-10 at confidence 0.55. The `handover_reply` recorded P2 staff review with the same triggers. There is no account action in that case's timeline.
3. **Recall proposal.** The `assessment` recorded a completed RM470 payment. The amount, sent status, first-time payee and mule indicator gave a high band, triggering H-01 and P1. A-06 records propose at confidence 0.94 in Shadow, followed by reviewer agreement. Recall requires human execution.

## Reproduce the measurements

Run from the project root with the original local exports and matching audit. The first command regenerates the primary Luna report. The second reproduces the local-only comparison. The published practice files use synthetic case IDs, so use the original files to match audit entries. See [Cost](COST.md) and [Time saved](TIME_SAVED.md).

```powershell
python src/evaluate.py audit-luna.jsonl results_luna_practice1.json results_luna_practice2.json --luna-cost
python src/evaluate.py audit-final.jsonl results_practice1.json results_practice2.json
python -m unittest discover -s tests -v
```

Check that each report shows 120 cases with matching audit records. The project excludes raw results and private audit files from version control. The live screen check, recorded demo and authorized hidden evaluation have no evidence in this workspace.
