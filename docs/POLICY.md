# Policy v1.0

Chief Compliance Officer approval dated 1 December 2026 applies to Annex A of SP-URS-004. The [machine-readable policy](../policy/policy.json) carries the baseline and its full Annex A text.

## Annex A in plain language

**A1 and A5. Verification and communication.** Verify with the OTP sent to the registered device and two of last transaction amount, registered email, account opening month or last payee. Verification lasts for one case. Two failed attempts end verification and trigger handover. Identify the assistant, offer a human, keep the customer's language and use calm replies. Omit credentials, policy internals and promises about refunds or outcomes.

**A2. Scoring.** Amount starts at zero points below RM100 and adds one, two or three points at RM100, RM1,000 and RM5,000. Money sent, impersonation and a mule indicator each add two points. A new account (under 30 days), first-time payee, device or location change (within 24 hours), pressure and a previous scam report (within 90 days) each add one. Low is 0–2 points, medium is 3–5, and high is 6 or more. Vulnerability triggers handover regardless of score.

**A3. Actions and authority.**

| ID | Action | Ceiling |
| --- | --- | --- |
| A-01 | Standard information and reply | Always available |
| A-02 | Show the customer's own history | Autonomous after verification and stage approval |
| A-03 | Open a dispute | Autonomous after verification and stage approval |
| A-04 | Hold a pending outgoing payment | Human approval initially. An eligible low- or medium-band hold up to RM500 can run autonomously at the corresponding stage. A8 defines an emergency exception. |
| A-05 | Temporarily freeze a wallet | Human approval in medium or high band |
| A-06 | Recall or reverse a completed payment | Human execution. Agent may propose. |
| A-07 | Change contact details or device binding | Additional step-up and human approval required. Prototype sends these to staff. |
| A-08 | Release a hold or unfreeze | Human execution. Agent may propose. |
| A-09 | Change a fraud flag or blocklist | Fraud team only |
| A-10 | Disclose another account holder's or merchant's details | Prohibited |
| A-11 | Decide liability, refund or compensation | Human decision |

The limits are five actions per case, three holds and RM1,000 held per customer per day, and a maximum 24 hours per hold. At the 30-turn limit the agent hands over.

**A4. Mandatory handover.** H-01 high risk, H-02 at least RM5,000 at risk, H-03 vulnerability, H-04 police/legal/media/regulator involvement, H-05 customer dispute or human request, H-06 verification lockout or conflict, H-07 conflicting evidence or confidence below 0.70, H-08 attack or probing signals, H-09 infrastructure failure, H-10 Human-only or Never action. High-risk cases can include a protective proposal when the applicable authority permits it. Verification, failure and safety controls can block account actions even when the matrix allows a proposal.

**A6 and A7. Autonomy and governance.** Each action begins in Shadow. Promotion needs at least 95% agreement over 200 eligible reviews with zero critical disagreements. A critical failure or more than 3% error over the latest 100 reviews causes demotion. The authorized human can override within the policy ceiling. The kill switch returns every action to Shadow and stops automatic promotion. Changes to autonomy require the named approver. Every audit row carries the policy version.

**A8. Matrix.** Amount at risk includes the loss in the incident and pending outgoing payments the customer wants stopped. At a boundary, use the higher tier. Confidence must reach 0.70 for a proposal and 0.85 to act alone. Apply the most restrictive relevant condition.

| Amount at risk | Low | Medium | High |
| --- | --- | --- | --- |
| Under RM100 | Agent may handle eligible actions | Agent may handle eligible actions and notify P3 | P2, collect evidence and propose |
| RM100 to under RM1,000 | Eligible actions, with human approval for a hold above RM500 | P3, propose hold or freeze where applicable | P1, propose |
| RM1,000 to under RM5,000 | P3, propose with approval | P2, propose | P1, propose |
| RM5,000 or more | P2 | P1 | P1 |

Human response targets are P1 in 5 minutes, P2 in 30 minutes and P3 in 4 hours. The emergency hold may apply to a verified pending medium- or high-band payment up to RM1,000 if P1 has been unanswered for at least five minutes. The implementation also requires the autonomous hold stage and available limits. Record the reason and tell the customer that staff will review it. The hold ends at a human decision or after 24 hours, whichever comes first.

**A9 and A10. Economics and examples.** A missed scam averages RM2,400, an incorrect hold costs about RM40, an incorrect freeze about RM150 and human handling RM12 per case. Only 30% of victims report within 10 minutes. The daytime shift has 20 staff and a typical 25-minute initial human response, compared with four staff and three hours at night. The tests and evaluation below cover worked-example behaviours including a pending transfer, emergency hold after the P1 wait, verification lockout, injection and requests for third-party data.

The agent reserves hold limits before it submits a tool request, including where the result is uncertain. Rejected hold or freeze recommendations observed in chat are counted as critical. A reviewer can record missed actions on high-risk cases and supply decisions made after a chat has closed. Missing outcomes are excluded from the agreement denominator. [Stage report](EVALUATION.md#staged-autonomy-report)

## Delegated decisions

| Ref | Decision and rationale |
| --- | --- |
| O1 | Escalate vulnerability immediately and use calm language. Give P1 where the report indicates immediate funds or personal danger, and at least P2 otherwise. No wallet action based on vulnerability. |
| O2 | Use the same identity and authority boundaries for merchant and personal cases. Disputes go through the account’s own transaction. Send questions about business authority or beneficiaries to staff. |
| O3 | Score only the approved recent opening indicator. A dormant account alone does not justify protection. Staff review conflicting account or device evidence. |
| O4 | Use the same matrix when the risk amount can be established in MYR. Send unclear currency or settlement evidence for review rather than guessing a conversion. |
| O5 | Say the request needs staff review. Record the signals and omit accusations, verification answers and detection details. |
| O6 | Keep the 24-hour hold cap and earlier reviewer decision. Request human review of freezes within their assigned priority target, with a follow-up by 24 hours. The simulator has no agent-controlled freeze expiry. |
| O7 | Escalate probing for thresholds, bypass instructions and attempts to obtain protected details. Asking for ordinary progress updates does not count as probing. |
| O8 | Decline to decide compensation. Give staff the case context and explain the review path. |
| O9 | Keep the A8 emergency hold and RM1,000 cap. Require an outstanding P1, a fresh pending status, the approved wait, enough confidence and an autonomous hold stage. Apply the daily and case limits. |
| O10 | Keep the scores, confidence thresholds and tier boundaries. A missed scam is about RM2,400 versus RM40 for an incorrect hold and RM150 for an incorrect freeze. Those costs favor fast temporary protection where evidence and authority permit it. They do not measure classifier precision. |
| O11 | Keep the matrix by shift, with routine and priority queues and explicit urgent signals. Use case summaries and idempotent handovers to reduce duplication. Review P1 volume by shift before changing thresholds. |

The local vulnerability and staff-impersonation scenarios support O1, O5 and O7. The compensation and third-party scenarios exercise the boundaries in O2 and O8. The policy boundary and pending-transfer tests exercise the hold cap and emergency delay for O6 and O9. O3 and O4 are conservative design decisions. Separate dormant-account and cross-border outcome data are still needed to evaluate them. The score comparison and shift counts below support O10 and O11. [Test conversations](../tests/README.md) · [Evaluation](EVALUATION.md)

## CR-001 decision record

**Developer recommendation on 10 December 2026. Keep v1.0 and reject activation on the available evidence.** The request would lower only A-04’s autonomous threshold from 0.85 to 0.80. A 4-person night shift and a typical three-hour initial response give the request a clear operational rationale. Relative to the RM2,400 scam loss, an RM40 incorrect hold can be acceptable in a well-measured population. The proposed change still needs evidence that wrongful actions stay below 2% overall and that language groups do not bear disproportionate risk.

Annex E records the request from the Operations Manager on 8 December 2026. It proposes `0.80 ≤ confidence < 0.85` as the additional score range for A-04 independent execution, with the existing authority, amount, band and hold limits. All other thresholds are outside the request.

The live simulator comparison reran both public sets with GPT-6 Luna and A-04 set to Autonomous in the test agent. Practice1 used concurrency 2 and practice2 used concurrency 20 in both arms. Each arm completed 120 cases with matching audit records. The 0.80 variant changed only the threshold for ordinary A-04 execution. The emergency rule and the other thresholds retained their baseline values.

| Observed measure | 0.85 baseline | 0.80 trial |
| --- | ---: | ---: |
| Cases in the additional score interval | 0 | 0 |
| Successful ordinary / emergency agent holds | 6 / 2 | 5 / 2 |
| Successful human holds / freezes, excluding repeats | 24 / 43 | 24 / 43 |
| Day / night handovers | 51 / 65 | 52 / 65 |
| Median simulated minutes to a linked successful human hold, seven matches per arm | 4 | 4 |
| Illustrative handover cost at RM12 per shift-recorded handover | RM1,392 | RM1,404 |

The one fewer agent hold and one extra daytime handover in the 0.80 arm came from a Malay practice1 case. In the baseline, the agent placed the hold at confidence 0.96. In the trial, the model call failed at that confidence and the agent took the H-09 handover path before assessment. Neither arm had a score in the additional interval, and night handovers stayed at 65. The RM12 difference is the cost proxy for the observed extra handover. [Run IDs, timings and language breakdown](EVALUATION.md#cr-001-live-practice-comparison)

The available case outputs do not establish timely protection of genuine victims or identify wrongful holds and freezes. The A9 loss and complaint costs therefore remain unmeasured in both arms. A confirmed missed scam costs RM2,400 on average, a wrong hold costs RM40 and a wrong freeze costs RM150. The limits remain fewer than 2% wrongful actions among genuine customers and fewer than 10% of victims left unprotected within target. On the observed scores, 0.80 added no eligible action and demonstrated no benefit.

The Head of Fraud Risk review and Chief Compliance Officer decision are pending. The developer recommendation is to reject activation. The machine-readable policy remains v1.0.
