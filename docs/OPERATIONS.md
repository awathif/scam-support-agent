# Security, audit, load and AI harness

## Access and validation

The teaching deployment uses `X-Sim-Token` on all agent endpoints and binds each conversation to its simulator case token. Use a separate `STAFF_TOKEN` for the two staff-only endpoints. The simulator uses its shared credential for the kill switch. The staff token represents an authorized reviewer or stage approver in this prototype. Individual staff identity and separate reviewer, approver and auditor permissions require production identity controls.

| Interface | Purpose |
| --- | --- |
| `POST /message` | Case-scoped conversation, reply and handover |
| `GET /policy` and `GET /stages` | Approved policy and per-action stage metrics |
| `GET /audit/export?case_id=…` and `GET /audit/verify` | Timeline export and complete-chain integrity verification |
| `POST /kill_switch` | Reset all actions to Shadow and suspend automatic promotion |
| `POST /stages/review` | With both headers, record `case_id`, `action`, `agree` and `critical` for an existing decision or a missed action on a logged high-risk case |
| `POST /stages/override` | With both headers, set `action` and `stage` within the policy ceiling |

The agent validates tool names, argument names, case verification, identifiers, proposal shape and selected values such as hold expiry and priority before a call. Case tokens authorize tools in the simulator. Local attack and third-party signals are routed to staff. Customer text has no direct tool invocation path. Keep the service on a private teaching network and store keys in environment variables or the ignored `.env`.

## Privacy

Verification details go to the simulator for the challenged case. Audit entries use structured evidence, keep the amount and policy reasons needed for review, and use keyed tokens for wallet and transaction identifiers. Raw chats, verification answers and OTPs are excluded from audit exports. Restrict raw practice results and audit key access to the teaching team. Windows audit storage inherits the parent directory ACL.

The optional cloud path sends the language and derived feature tags to the OpenAI API together with the fixed prompt and response schema. Tags describe the issue and could still be sensitive in context. The request uses `store: false` and carries no raw customer text, OTP, case or account identifiers, amounts or tool payloads. The cloud run uses fictional teaching data. The configuration does not pin processing to Malaysia. Leave the model key blank if the data must stay local.

For a real rollout, the data controller should approve the processing purpose and customer notice, limit disclosure and access, set retention and deletion periods, ensure evidence is accurate, and provide an access and correction process. The privacy owner should assess the actual provider, processing location and lawful transfer conditions before sending any personal data overseas. [Malaysia Personal Data Protection Act 2010](https://www.pdp.gov.my/en/akta/pdp-act-2010-en/) · [Cross-border transfer guidance](https://www.pdp.gov.my/en/akta/personal-data-protection-guidelines-on-cross-border-transfer-of-personal-data-cbpdt/)

## Audit and replay

The timeline logs the case, time, actor, action, evidence, decision rule, policy, model and prompt versions, stage, confidence, outcome, predecessor hash and record hash. Audit calls record both request and result. If the audit cannot be written, the agent returns a human handover. A failed audit can leave gaps in the timeline during that outage.

Open **Case Replay** for the conversation or export one case from **Audit Viewer**. In its timeline, find the `assessment` and action decision, match the transaction token, and read the resulting tool call, review or handover entry. For integrity verification use the whole log with its signed checkpoint and key. This detects removal at the tail and a rebuilt hash chain as long as the trusted checkpoint and key are protected. Use one writer process per file. See the [verification commands](../README.md#audit-verification) and [three replay examples](EVALUATION.md#audit-replay-examples).

## Load and failures

The HTTP service handles requests in threads. Conversation work is capped at 200 simultaneous turns with a 0.5-second wait for capacity. A busy turn returns a human handover. Case locks serialize turns, and a shared worker pool performs independent investigation reads. Simulator tool calls have a 10-second client timeout, investigation futures have a bounded wait, and the model call has a 3.5-second timeout. Tool, model or audit failure produces an H-09 handover and stops further account actions on that turn. A remote call that times out can leave an uncertain result. The hold reservation is kept conservatively and direct sensitive writes include idempotency keys.

The 200-case mocked intake burst passed, and the saved Luna practice runs recorded a maximum first reply of 3.231 seconds and a maximum measured investigation of 0.761 seconds. The measured investigation interval covers evidence collection and assessment, and the 200-case fixture covers concurrent intake with human requests. Full concurrent live investigations, overload behaviour with the simulator, and combined timeout budgets remain to be measured. [Evaluation](EVALUATION.md)

## AI harness

The enabled advisor runs when the set of eligible tags changes. The Responses request uses a strict one-property schema and code checks completion, intent membership and nonnegative integer token counts. Invalid outputs and provider failures go directly to H-09 without a provider retry. Unchanged evidence reuses the prior advice and a repeated turn reuses the same reply. In local-only mode the classifier and templates run without provider calls.

Prompt and model identifiers appear on decision records. Usage comes from provider-reported input and output tokens. Confidence is a fixed score from local intent rules, with 0.70 required for proposing and 0.85 for autonomous action under v1.0. Model disagreement can trigger H-07, and the model cannot increase these scores. [Prompt inventory](../prompts/README.md)
