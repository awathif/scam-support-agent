"""Annex A decision rules. Decisions use verified evidence, never model tool instructions."""
import json
from bisect import bisect_right
from pathlib import Path

POLICY_PATH = Path(__file__).resolve().parents[1] / "policy" / "policy.json"
POLICY = json.loads(POLICY_PATH.read_text(encoding="utf-8"))
RULES = POLICY["rules"]
STAGES = ("shadow", "approval", "autonomous")
PRIORITIES = ("P1", "P2", "P3")


def assess(amount, signals):
    tier = bisect_right(RULES["amount_boundaries"], amount)
    factors = {"amount": tier}
    factors.update({key: points for key, points in RULES["factors"].items() if signals.get(key)})
    score = sum(factors.values())
    band = bisect_right(RULES["band_boundaries"], score)
    return tier, band, score, factors


def decide(action, *, stage, verified, confidence, tier, band, triggers=(), pending=False,
           amount=0, daily_count=0, daily_total=0, case_actions=0, extra_step=False,
           waiting=0, p1_outstanding=False):
    """Return a disposition and the rule that explains it."""
    if action == "A-01":
        return "reply", "A3/A5"
    if action in {"A-09", "A-10", "A-11"} or action not in RULES["max_stage"]:
        return "deny", "A3"
    if not verified or any(h in triggers for h in ("H-03", "H-04", "H-05", "H-06", "H-07", "H-08", "H-09")):
        return "deny", "A1/A4"
    if confidence < RULES["confidence"]["propose"] or case_actions >= RULES["actions_per_case"]:
        return "deny", "A3/A8"
    if action == "A-07" and not extra_step:
        return "deny", "A3"
    if action == "A-05" and band == 0:
        return "deny", "A3"
    if action == "A-04":
        limits = RULES["hold"]
        if (not pending or amount <= 0 or daily_count >= limits["daily_count"]
                or daily_total + amount > limits["daily_rm"]):
            return "deny", "A3 hold limits"
        if (stage == "autonomous" and band >= 1 and p1_outstanding
                and waiting >= RULES["response_minutes"]["P1"]
                and amount <= limits["emergency_rm"] and tier < 3
                and confidence >= RULES["confidence"]["execute"]):
            return "execute", "A8 emergency hold"
    alone = (confidence >= RULES["confidence"]["execute"] and tier < 2 and band < 2
             and not triggers and (action != "A-04" or amount <= RULES["hold"]["autonomous_rm"]))
    if action in {"A-05", "A-06", "A-07", "A-08"}:
        alone = False
    if alone and stage == "autonomous":
        return "execute", "A3/A8"
    return "propose", "A6/A8"
