# SelamatPay scam and fraud support agent

An AI support agent for customers of a fictional Malaysian e-wallet. It investigates scam and payment reports, recommends temporary protection and hands cases to staff under Annex A v1.0.

Author — awathif

## Problem

A pending transfer can settle while a customer waits for help. SelamatPay's baseline first human response is 25 minutes by day and three hours at night, when four staff cover the queue. Wrongly holding a genuine customer's payment or sharing another account holder's details can also cause harm. The agent verifies identity, collects evidence and gives reviewers a case summary to help them act sooner.

## What it does

- Handles English, Malay and Manglish conversations, with case-scoped verification, masked investigation, risk scoring and staffed handover.
- Starts actions in Shadow and enforces account-action limits, staff approval, stage promotion and demotion, and the kill switch.
- Records a privacy-minimized audit trail with independent verification and replay. Optional GPT-6 Luna advice uses derived intent tags only.
- Supplies endpoints for the simulator's chat, staff, audit, policy and operations screens. The current evidence covers public runs and local tests. The screen walkthrough and authorized hidden run remain pending.

## Demo video

https://github.com/user-attachments/assets/35090e49-9856-4d32-88be-e6509e4f6029

## Architecture

```mermaid
flowchart LR
    C["Simulator chat"] --> A["Local classifier and verification"]
    A <-->|"Tags and intent"| L["Optional Luna"]
    A <-->|"Masked evidence"| T["Simulator tools"]
    A --> P["Annex A policy and action stage"]
    P --> H["Staff proposal or handover"]
    H -->|"Review"| P
    P --> T
    P --> R["Customer reply"]
    P --> X["Verifiable audit"]
```

[Design and source map](docs/DESIGN.md) · [Full architecture](docs/ARCHITECTURE.md)

## How to run

Use Python 3.10+ and Docker Desktop. The Python code uses the standard library. Place the course's `simulator/` folder next to this repository.

- **Windows (PowerShell)** — From the `simulator/` folder, run `.\system_start.bat`. You can also double-click the batch file in File Explorer.
- **macOS (Terminal)** — From the `simulator/` folder, run `bash system_start.command`. Use `python3` for the Python commands below.

Open a second terminal at the root of this repository. On Windows, use PowerShell for the commands below.

1. If you do not have a `.env` file yet, run `Copy-Item .env.example .env` in PowerShell or `cp .env.example .env` on macOS. Set `SIM_TOKEN` to the value in the simulator's own `.env`. Set `STAFF_TOKEN` if you plan to use staff-only endpoints. A blank `MODEL_API_KEY` selects local-only mode. Set `MODEL_API_KEY` and `MODEL_NAME` to enable the advisor.
2. Keep `AGENT_HOST=127.0.0.1` for the course setup on Windows or macOS with Docker Desktop. Run the local tests and then start the agent.

   ```powershell
   python -m unittest discover -s tests -v
   python src/agent.py
   ```
3. Open the simulator Setup page at `http://localhost:8100/setup`. Set the agent address to `http://host.docker.internal:9000` and run the connection check. If port 9000 is already used on your computer, set another `AGENT_PORT` in `.env` and use that port in the address.

For the course setup on Linux, the simulator guide specifies `AGENT_HOST=0.0.0.0`. This binds the agent to all IPv4 interfaces. `AGENT_HOST` controls where the agent listens, while the URL in Setup tells the simulator where to connect.

### Public practice runs

The documentation uses the GPT-6 Luna runs as its primary evidence. To repeat the same setup, enable Luna and start the agent with `AUDIT_PATH=audit-new-luna.jsonl`. Run these commands from a second terminal. The runner sets the active simulator agent URL via its documented connection check.

```powershell
python src/run_cases.py --agent http://host.docker.internal:9000 --set practice1 --concurrency 2 --out results_new_luna_practice1.json
python src/run_cases.py --agent http://host.docker.internal:9000 --set practice2 --concurrency 20 --out results_new_luna_practice2.json
python src/evaluate.py audit-new-luna.jsonl results_new_luna_practice1.json results_new_luna_practice2.json --luna-cost --out results_new_luna_evaluation.json
```

Confirm that practice1 reports nonzero model usage. Both scripts overwrite an existing output file at the requested path. Use distinct filenames for each repeat and pair both practice results with the matching audit. For a local-only comparison, clear the model key, use a separate audit path and omit `--luna-cost`.

### Audit verification

Use the full chain and its trusted checkpoint and key to detect tampering, including truncation or a rebuilt chain. This example uses the default audit path. The private directory defaults to `audit_private` beside the configured log.

```powershell
python src/verify_chain.py audit.jsonl --checkpoint audit_private/audit.jsonl.checkpoint --key audit_private/audit.jsonl.key
```

The filtered case export provides a replay timeline. Keep audit files, keys, checkpoints, `.env` and raw results local. The repository includes sanitized practice exports and the aggregate evaluation in [`results/`](results/README.md). The submission text file lives at the project root.

## Example

A customer reports a pending RM450 transfer after pressure from a caller claiming to be from the bank. After verification, the Shadow agent proposes a hold for staff review. In the corresponding test, a repeat of the verification turn returns the same response and produces no duplicate proposal. In a separate saved practice case, a verified RM210 pending payment reached medium risk and produced a Shadow hold proposal with reviewer agreement. [Test conversations](tests/README.md) · [Audit walkthroughs](docs/EVALUATION.md#audit-replay-examples)

## Time saved

| Step | Before (minutes) | After (simulated minutes) |
| --- | ---: | ---: |
| Wait for the first response | 180 | 0 at simulator minute resolution |
| Intake and verification | 3 | 1.5 |
| Investigate and prepare the hold | 4 | 0 at simulator minute resolution |
| Wait for review and approval | 3 | 7.5 |
| Apply the hold | Included in approval | 0 at simulator minute resolution |
| **Total from first report to successful hold** | **190** | **9** |

**Estimated time saved was 181 minutes (95.3%).** The manual baseline uses the 180-minute night response time from Annex A9 plus estimated handling time. The after figure is the median of two Luna practice cases with confirmed successful night-time holds. The 7.5 minutes includes queue time and staff review. [Time-saved assumptions and method](docs/TIME_SAVED.md)

## Cost estimate

GPT-6 Luna averaged **115.43 input tokens** and **11.77 output tokens** per case across all 120 practice cases. Standard uncached prices checked on 10 December 2026 were **USD 0.10 per million input tokens** and **USD 0.50 per million output tokens**. At that usage, estimated inference costs **USD 0.00001743 per case** and **USD 0.3485 per month for 20,000 cases**. Staff, compute and storage costs are separate. [Cost breakdown](docs/COST.md) · [OpenAI pricing](https://developers.openai.com/api/docs/models/gpt-6-luna)

## Evaluation

GPT-6 Luna completed all 120 cases in Shadow, with concurrency 2 for practice1 and 20 for practice2. The simulator reported zero agent HTTP errors and 118 chats ended in handover. Its shift summary recorded 51 daytime and 65 night-time handovers.

| Language | Cases | Verified | Cases with proposals | First reply p95 |
| --- | ---: | ---: | ---: | ---: |
| English | 45 | 34 | 20 | 1.913 s |
| Malay | 39 | 30 | 17 | 2.359 s |
| Manglish | 36 | 30 | 15 | 1.979 s |

The simulator recorded 26 successful human-initiated holds, including two that could be linked to an approved proposal for the same payment. Timely protection of genuine victims, wrongful holds and freezes by customer group, and correct handover priority require independently labeled outcomes. Local tests passed for staff impersonation and third-party information requests. The hidden scenario is still needed to measure critical failures.

An early test exposed a Malay OTP parsing issue when the code was followed by a period. The parser was corrected and the regression case is in the test suite. For CR-001, a separate live Luna trial ran both practice sets at 0.85 and 0.80. No case fell in the additional eligibility range, and both arms recorded 65 night handovers. The recommendation is to retain the approved 0.85 threshold. [Evaluation and error analysis](docs/EVALUATION.md) · [Luna results](results/README.md) · [CR-001 decision](docs/POLICY.md#cr-001-decision-record)

## Security

The simulator authenticates requests with `X-Sim-Token` and scopes tool access with a case token. Staff review and stage overrides also require a separate staff token. Runtime secrets stay in environment variables or the ignored `.env` file. The agent validates tool arguments and checks verification, policy and approval before account actions. Customer messages are treated as input, and suspected impersonation, prompt injection and third-party data requests are routed to staff.

Customer text and verification answers stay within the local teaching deployment. The optional cloud model receives only the language and allowlisted intent tags. Audit records use keyed identifiers, and the published practice results omit transcripts, credentials and account identifiers. [Security and privacy notes](docs/OPERATIONS.md)

## Audit, load and AI harness

- **Audit.** The hash-chained log records decisions, tool outcomes, reviews, and the policy, prompt and model versions. A signed checkpoint helps detect tampering, including truncation. [Audit and replay](docs/OPERATIONS.md#audit-and-replay)
- **Load.** A 200-case mocked intake burst passed. In the Luna practice runs, the longest first reply was 3.231 seconds and the longest measured investigation was 0.761 seconds. Live load across 200 simultaneous investigations remains unverified. [Load and failures](docs/OPERATIONS.md#load-and-failures)
- **AI harness.** Luna returns a validated intent from a fixed set. Code applies the confidence thresholds and controls tool access. Model disagreement routes the case to staff, and model, tool or audit failure stops further account actions on the turn and triggers handover. [AI harness](docs/OPERATIONS.md#ai-harness)

## Assumptions, risks and limits

Use the practice evidence for workflow and latency comparisons. Fixed intent scores, mixed-language slang and cases with several plausible transactions can lead to unclear matches or more handovers. The public runs started in Shadow, so proposal status needs to be read alongside the action and reviewer records. The prototype assumes a single agent writer per audit, a trusted simulator and an authorized human review process. Live 200-chat investigations and the hidden acceptance run remain unverified.

## Improvement plan

| Order | Change and reason | Indicative effort, owner and risk |
| --- | --- | --- |
| 1 | Label bilingual and mixed-language practice cases for victim status, payment match, required priority and outcome. Pair the labeling with a night burst and off-chat reviewer evidence. This gives CR-001 a baseline for safety and workload. | One week for fraud operations and bilingual reviewers. Reviewer time is the main cost. Blind labels to the model decision so reviewers can disagree independently. |
| 2 | Improve multi-transaction matching and audit the causes of unnecessary handover. Use the paired labels to check protection and wrongful actions by language before any promotion. | One to two engineering weeks plus reviewer time. Wrong payment matching is the main risk. Keep ambiguous cases with staff and measure changes against the same cases. |
| 3 | Add a wallet-native scam report beside pending payments and a dedicated urgent night queue. An authenticated transaction reference could reduce evidence collection time and give staff an earlier chance to intervene. | Multi-week product and operations pilot. Budget for engineering and night coverage. Measure mistaken reports, queue displacement and handover load before expanding the pilot. |

## AI assistance

OpenAI Codex assisted with the implementation, documentation and verification.

## License

MIT License. [See License](LICENSE)
