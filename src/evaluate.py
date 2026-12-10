"""Report observable metrics from public practice results and the agent audit."""
import argparse
import collections
import json
import math
from pathlib import Path
from statistics import median


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def percentile(values, fraction):
    if not values:
        return None
    return sorted(values)[math.ceil(fraction * len(values)) - 1]


def hold_timing(cases):
    """Measure confirmed approval-to-action links in simulator minutes."""
    review_times = []
    confirmed = []
    for case in cases:
        for proposal in case["proposals"]:
            if proposal["action"] != "A-04" or proposal["status"] != "approved":
                continue
            created, decided = proposal["created_minute"], proposal["decided_minute"]
            if created is None or decided is None or decided < created:
                continue
            review_times.append(decided - created)
            start, verified = case.get("start"), case["verification"].get("verified_minute")
            target = proposal["args"].get("txn_id")
            if (start is None or verified is None or not start <= verified <= created
                    or not target):
                continue
            if any(action["action"] == "A-04" and action["by"] == "human" and action["ok"]
                   and not action["repeated"] and action["target"] == target and action["minute"] == decided
                   for action in case["actions"]):
                confirmed.append((verified - start, created - verified, decided - created, decided - start))
    return {
        "timed_approvals": len(review_times),
        "approval_wait_median": median(review_times) if review_times else None,
        "approval_wait_max": max(review_times, default=None),
        "approvals_with_matching_successful_hold": len(confirmed),
        "confirmed_median_by_step": dict(zip(
            ("start_to_verified", "verified_to_proposal", "proposal_to_decision", "start_to_hold"),
            map(median, zip(*confirmed)),
        )) if confirmed else None,
    }


def evaluate(audit, results, *, luna_cost=False):
    cases = [case for run in results for case in run["cases"]]
    case_ids = {case["case_id"] for case in cases}
    records = [row for row in audit if row["case_id"] in case_ids]
    assessed = [row for row in records if row["action"] == "assessment"]
    # Only scores in this interval can gain autonomous hold eligibility under CR-001.
    cr001_candidates = {row["case_id"] for row in assessed if .80 <= row["confidence"] < .85}
    languages = {}
    for language in sorted({case["language"] for case in cases}):
        group = [case for case in cases if case["language"] == language]
        languages[language] = {
            "cases": len(group),
            "verified": sum(case["verification"]["verified"] for case in group),
            "with_proposals": sum(bool(case["proposals"]) for case in group),
            "with_reported_handover": sum(bool(case["handover"]) for case in group),
            "cr001_candidate_cases": sum(case["case_id"] in cr001_candidates for case in group),
            "first_reply_p95_seconds": percentile([case["latency"][0] for case in group if case["latency"]], .95),
        }
    assessments = [row["evidence"]["investigation_seconds"] for row in assessed]
    reviews = collections.Counter(f"{row['evidence']['action']} {row['outcome']}" for row in records
                                 if row["action"] == "review")
    proposals = collections.Counter(f"{proposal['action']} {proposal['status']}"
                                   for case in cases for proposal in case["proposals"])
    input_tokens = sum(case["usage"].get("input_tokens", 0) for case in cases)
    output_tokens = sum(case["usage"].get("output_tokens", 0) for case in cases)
    report = {
        "runs": [run["run"]["run_id"] for run in results],
        "cases_with_matching_audit": len({row["case_id"] for row in records}),
        "agent_errors": sum(run["summary"]["agent_errors"] for run in results),
        "end_reasons": collections.Counter(case["end_reason"] for case in cases),
        "handover_by_shift": [run["summary"]["handovers_by_shift"] for run in results],
        "first_reply_max_seconds": max((case["latency"][0] for case in cases if case["latency"]), default=None),
        "investigations_measured": len(assessments),
        "investigation_p95_seconds": percentile(assessments, .95),
        "investigation_max_seconds": max(assessments, default=None),
        "model_tokens": input_tokens + output_tokens,
        "model_input_tokens": input_tokens,
        "model_output_tokens": output_tokens,
        "cases_with_model_usage": sum(any(case["usage"].get(key, 0) for key in
                                          ("input_tokens", "output_tokens")) for case in cases),
        "hold_decisions_in_CR001_score_range": sum(row["action"] == "A-04" and .80 <= row["confidence"] < .85
                                                  for row in records),
        "hold_timing_simulator_minutes": hold_timing(cases),
        "proposals": proposals,
        "logged_reviews": reviews,
        "stage_changes": sum(row["action"] == "stage_change" for row in audit),
        "autonomous_sensitive_actions": sum(row["action"] in {"A-04", "A-05", "A-06", "A-07", "A-08"}
                                            and row["outcome"] == "execute" for row in records),
        "languages": languages,
    }

    if luna_cost:
        total = (input_tokens * .10 + output_tokens * .50) / 1_000_000
        average = total / len(cases) if cases else None
        report["gpt_6_luna_estimate_usd"] = {
            "input_per_million": .10, "output_per_million": .50,
            "total_sample": round(total, 8),
            "per_case": round(average, 8) if average is not None else None,
            "per_20000_cases": round(average * 20_000, 4) if average is not None else None,
        }
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("audit", type=Path)
    parser.add_argument("results", type=Path, nargs="+")
    parser.add_argument("--luna-cost", action="store_true",
                        help="apply GPT-6 Luna standard uncached rates to Luna-only runs")
    parser.add_argument("--out", type=Path, help="also save the JSON evaluation to this file")
    args = parser.parse_args()
    if args.out and args.out.resolve() in {path.resolve() for path in [args.audit, *args.results]}:
        parser.error("--out must be separate from the audit and results inputs")
    rows = [json.loads(line) for line in args.audit.read_text(encoding="utf-8").splitlines()]
    report = evaluate(rows, [load(path) for path in args.results], luna_cost=args.luna_cost)
    output = json.dumps(report, indent=2)
    if args.out:
        args.out.write_text(output + "\n", encoding="utf-8")
    print(output)
