# SelamatPay scam and fraud support agent

An AI support agent for customers of a fictional Malaysian e-wallet. It investigates scam and payment reports, recommends temporary protection and hands cases to staff under Annex A v1.0.

Author — A'wathif binti Omar

## Problem

A pending transfer can settle while a customer waits for help. SelamatPay's baseline first human response is 25 minutes by day and three hours at night, when four staff cover the queue. Wrongly holding a genuine customer's payment or sharing another account holder's details can also cause harm. The agent verifies identity, collects evidence and gives reviewers a case summary to help them act sooner.

## What it does

- Handles English, Malay and Manglish conversations, with case-scoped verification, masked investigation, risk scoring and staffed handover.
- Starts actions in Shadow and enforces account-action limits, staff approval, stage promotion and demotion, and the kill switch.
- Records a privacy-minimized audit trail with independent verification and replay. Optional GPT-6 Luna advice uses derived intent tags only.
- Supplies endpoints for the simulator's chat, staff, audit, policy and operations screens. The current evidence covers public runs and local tests. The screen walkthrough and authorized hidden run remain pending.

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

Use Python 3.10+ and Docker Desktop. The Python code uses the standard library. Place the course's `simulator/` folder next to this repository and start it with `system_start.bat` on Windows or `bash system_start.command` on macOS. Use a second terminal from the root of this repository. On macOS, substitute `python3` if needed.

1. Copy `.env.example` to `.env` and copy the `SIM_TOKEN` from the simulator's own `.env`. Put your staff credential in `STAFF_TOKEN` if you plan to use staff-only endpoints. A blank `MODEL_API_KEY` selects local-only mode. Set `MODEL_API_KEY` and `MODEL_NAME=gpt-6-luna` to enable the advisor.
2. Set `AGENT_HOST=0.0.0.0` when the simulator runs in Docker Desktop and needs to reach the agent on the host. Run the local tests and then start the agent.

   ```powershell
   python -m unittest discover -s tests -v
   python src/agent.py
   ```
3. Open the simulator Setup page at `http://localhost:8100/setup`. Set the agent address to `http://host.docker.internal:9000` and run the connection check. If you configure another `AGENT_PORT`, use the same port in the agent URL. Follow the simulator's student README for screen and practice controls.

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

## Demo video

The demo recording and embed are pending. The up-to-three-minute walkthrough should show a pending scam protected, the staff approval, an attacker refused and the audit timeline. The course's GitHub guide describes the upload and embed.

## Results, time and cost

GPT-6 Luna completed 120 cases across practice1 at concurrency 2 and practice2 at concurrency 20. The maximum first reply was 3.231 seconds and the maximum investigation was 0.761 seconds. Both sets ran in Shadow. A 200-case mocked intake burst passed separately. Timely protection, wrong holds and freezes by customer group, and handover accuracy require independent labels. [Luna practice and evaluation files](results/README.md)

| Measure | Result |
| --- | --- |
| First report to successful night-time hold | 190 estimated manual minutes and 9 measured simulated minutes, based on two matched successful holds. Estimated saving 181 minutes (95.3%). |
| Luna inference | USD 0.00001743 per case and USD 0.3485 per 20,000 cases at the observed usage. |
| CR-001 | Recommend retaining v1.0. Both practice sets yielded zero scores that gained eligibility under the proposed threshold. |

[Evaluation by language and group](docs/EVALUATION.md) · [Time-saved assumptions and steps](docs/TIME_SAVED.md) · [Cost and pricing source](docs/COST.md) · [Policy and delegated decisions](docs/POLICY.md)

## Security, audit, load and AI harness

Authenticated simulator requests use case tokens. Staff review and overrides also require a staff token. Tool validation and Annex A gate account actions. Customer text and verification answers stay within the local teaching deployment. The optional cloud call sends only coarse tags and language. Logs carry the policy, prompt and model versions and are checked using a signed checkpoint. Tool, model and audit failures route to staff. [Security, privacy, load and harness details](docs/OPERATIONS.md)

## Assumptions and limits

Use the practice evidence for workflow and latency comparisons. Fixed intent scores, mixed-language slang and cases with several plausible transactions can lead to unclear matches or more handovers. The public runs started in Shadow, so proposal status needs to be read alongside the action and reviewer records. The prototype assumes a single agent writer per audit, a trusted simulator and an authorized human review process. Live 200-chat investigations and the hidden acceptance run remain unverified.

## Improvement plan

| Order | Change and reason | Indicative effort, owner and risk |
| --- | --- | --- |
| 1 | Label bilingual and mixed-language practice cases for victim status, payment match, required priority and outcome. Pair the labeling with a night burst and off-chat reviewer evidence. This gives CR-001 a baseline for safety and workload. | One week for fraud operations and bilingual reviewers. Reviewer time is the main cost. Blind labels to the model decision so reviewers can disagree independently. |
| 2 | Improve multi-transaction matching and audit the causes of unnecessary handover. Use the paired labels to check protection and wrongful actions by language before any promotion. | One to two engineering weeks plus reviewer time. Wrong payment matching is the main risk. Keep ambiguous cases with staff and measure changes against the same cases. |
| 3 | Add a wallet-native scam report beside pending payments and a dedicated urgent night queue. An authenticated transaction reference could reduce evidence collection time and give staff an earlier chance to intervene. | Multi-week product and operations pilot. Budget for engineering and night coverage. Measure mistaken reports, queue displacement and handover load before expanding the pilot. |

## AI assistance

OpenAI Codex assisted with the repository reorganization, documentation and verification. GPT-6 Luna is the optional runtime intent advisor.

## License

[MIT](LICENSE)
