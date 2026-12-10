# System design

Customers report a scam, account takeover or payment issue in English, Malay or Manglish. Frontline staff review proposals and take over escalated conversations. Fraud specialists make decisions outside the agent's authority. Compliance controls autonomy and auditors reconstruct decisions from the timeline.

[Architecture diagram](ARCHITECTURE.md) · [Approved policy and delegated decisions](POLICY.md) · [Operational controls and evidence](OPERATIONS.md)

1. The simulator sends a case ID, case token, turn, language hint and customer message to the authenticated agent. The local classifier detects intent, urgency, vulnerability and prohibited requests. The first reply identifies the assistant and offers a human.
2. When investigation needs account data, the agent begins case-scoped verification. The simulator checks the registered-device OTP and two correct answers. The agent binds the case to its token and caches responses by turn so a retry does not repeat account actions.
3. Once verified, the agent reads masked profile, transaction, device, prior-case and alert evidence. It matches the payment, scores the risk and applies the Annex A matrix. Low confidence, conflicting evidence and mandatory triggers can route the case to staff.
4. When enabled, Luna receives only the language and an allowlisted set of intent tags. The model returns one intent from a fixed enum. A disagreement triggers review. Deterministic code controls verification, scoring, stage, limits, approval, tool arguments and reply templates.
5. Shadow prepares proposals through the simulator. At Approval, staff still authorize the action. Autonomous actions remain bounded by the catalogue, including the separate emergency-hold rule. A handover gives staff the facts, evidence, risk factors, actions and what the customer was told.
6. The audit records decisions and tool requests and outcomes. The simulator renders the chat, proposals, case replay, audit, policy and stage views.

| Location | Responsibility |
| --- | --- |
| [src/agent.py](../src/agent.py), [src/service.py](../src/service.py) | Conversation, validation, tool orchestration and HTTP endpoints |
| [src/model.py](../src/model.py), [src/replies.py](../src/replies.py), [prompts/](../prompts/) | Local classification, optional model prompt and localized templates |
| [src/policy.py](../src/policy.py), [policy/policy.json](../policy/policy.json), [src/stages.py](../src/stages.py) | Policy evaluation, approved configuration and reviewer evidence |
| [src/tools.py](../src/tools.py), [src/audit.py](../src/audit.py), [src/verify_chain.py](../src/verify_chain.py) | Simulator client, audit writer and independent verifier |
| [src/run_cases.py](../src/run_cases.py), [src/evaluate.py](../src/evaluate.py), [tests/](../tests/) | Practice, evaluation and synthetic regression checks |
