"""Conversation, verified evidence collection, and policy-controlled actions."""
import hashlib
import hmac
import json
import math
import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from threading import BoundedSemaphore, Lock, RLock
from time import monotonic

from audit import AuditLog
from model import (ADVISORY_FEATURES, LLM_PROMPT_VERSION, MODEL_VERSION, PROMPT_VERSION,
                   ModelError, advise_intent, case_type, classify, credentials)
from policy import POLICY, PRIORITIES, RULES, STAGES, assess, decide
from replies import STATUS, history, say
from service import serve, setting
from stages import StageBook
from tools import ToolError, Tools

READS = ("get_profile", "get_transactions", "get_devices", "get_prior_cases", "get_open_alerts")
TOOLS = {name: set() for name in (*READS, "start_verification", "get_ticket")}
TOOLS.update(check_verification={"otp", "answers"}, get_payee_risk={"payee_id"},
             place_hold={"txn_id", "reason", "hours", "idempotency_key"},
             open_dispute={"txn_id", "description", "idempotency_key"},
             propose_action={"action", "args", "reason", "priority", "wait_minutes"},
             escalate={"priority", "summary", "reason", "idempotency_key"})
BANDS = ("low", "medium", "high")


def timestamp(value):
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00")).replace(tzinfo=None)
    except ValueError:
        return None


def rows(payload, *keys):
    for key in keys:
        value = payload.get(key)
        if isinstance(value, list):
            return [row for row in value if isinstance(row, dict)]
    return []


def amount(value):
    result = float(value)
    if not math.isfinite(result) or result < 0:
        raise ValueError("invalid payment amount")
    return round(result, 2)


def identifier(value):
    return isinstance(value, str) and bool(re.fullmatch(r"[A-Za-z0-9_-]{1,128}", value))


@dataclass
class Case:
    secret: str
    lock: Lock = field(default_factory=Lock)
    language: str = ""
    features: set = field(default_factory=set)
    amounts: set = field(default_factory=set)
    responses: dict = field(default_factory=dict)
    terminal_response: dict = field(default_factory=dict)
    answers: dict = field(default_factory=dict, repr=False)
    otp: str = field(default="", repr=False)
    started: bool = False
    verified: bool = False
    attempts: int = 0
    questions: int = 0
    kind: str = "other"
    confidence: float = 0.0
    model_features: frozenset = field(default_factory=frozenset)
    model_intent: str = ""
    tier: int = 0
    band: int = 0
    score: int = 0
    ar: float = 0.0
    factors: dict = field(default_factory=dict)
    evidence: dict = field(default_factory=dict)
    actions: dict = field(default_factory=dict)
    proposals: dict = field(default_factory=dict)
    emergency_txn: dict = field(default_factory=dict)
    wallet_ref: str = ""
    triggers: set = field(default_factory=set)
    investigation_started: float = 0.0
    reviews: set = field(default_factory=set)
    priority: str = ""
    ticket: bool = False


class MyAgent:
    def __init__(self, log=None, tool_factory=Tools, *, model_advisor=None):
        self.log = log if log is not None else AuditLog(setting("AUDIT_PATH", "audit.jsonl"))
        self.tool_factory = tool_factory
        self.model_advisor = model_advisor
        self.model_version = MODEL_VERSION
        self.prompt_version = PROMPT_VERSION
        self.cases = {}
        self.lock = RLock()
        self.book = StageBook()
        self.daily = {}
        self.pool = ThreadPoolExecutor(max_workers=64)
        self.capacity = BoundedSemaphore(200)
        if self.log.verify()["ok"]:
            for line in self.log.export().splitlines():
                record = json.loads(line)
                evidence = record["evidence"]
                action = evidence.get("action")
                if record["action"] == "stage_change":
                    self.book.stage[action] = evidence["to"]
                elif record["action"] == "kill_switch":
                    self.book.stage = dict.fromkeys(self.book.stage, "shadow")
                    self.book.frozen = True
                elif record["action"] == "review":
                    self.book.review(action, record["case_id"], evidence["agree"],
                                     evidence["critical"], record["stage"])
                elif record["action"] == "hold_reserved":
                    self.daily.setdefault(evidence["wallet_day"], {})[evidence["key"]] = evidence["amount"]

    def record(self, body, state, action, evidence=None, rule="FR-20", outcome="recorded", stage="shadow", actor="agent"):
        case_id = body.get("case_id", "operations")
        if not identifier(case_id):
            raise ValueError("invalid case ID")
        self.log.append(case_id=case_id, time=(timestamp(body.get("sim_time")) or datetime.now()).isoformat(timespec="seconds"),
                        actor=actor, action=action, evidence=evidence or {}, policy_rule=rule,
                        policy_version=POLICY["version"], model_version=self.model_version,
                        prompt_version=self.prompt_version, stage=stage, confidence=state.confidence if state else None,
                        outcome=outcome)

    def call(self, body, state, tool, name, **args):
        valid = name in TOOLS and set(args) <= TOOLS[name]
        if name in (*READS, "get_payee_risk", "propose_action", "open_dispute", "place_hold"):
            valid = valid and state.verified
        for key in ("txn_id", "payee_id", "idempotency_key"):
            if key in args:
                valid = valid and identifier(args[key])
        if name == "check_verification":
            valid = valid and bool(re.fullmatch(r"[0-9]{6}", args["otp"])) and (
                RULES["verification"]["answers"] <= len(args["answers"]) <= 4
                and set(args["answers"]) <= {"email", "open_month", "last_amount", "last_payee"})
        if name == "propose_action":
            schemas = {"A-02": set(), "A-03": {"txn_id", "description", "idempotency_key"},
                       "A-04": {"txn_id", "reason", "hours", "idempotency_key"},
                       "A-05": {"reason", "idempotency_key"}, "A-06": {"txn_id", "reason"},
                       "A-08": {"reason"}}
            proposal = args["args"]
            valid = (valid and args["action"] in schemas and set(proposal) <= schemas[args["action"]]
                     and all(identifier(proposal[key]) for key in ("txn_id", "idempotency_key") if key in proposal)
                     and ("hours" not in proposal or proposal["hours"] == RULES["hold"]["hours"]))
        if "priority" in args:
            valid = valid and args["priority"] in PRIORITIES
        if name == "place_hold":
            valid = valid and args.get("hours") == RULES["hold"]["hours"]
        evidence = {key: self.log.token(args[key]) for key in ("txn_id", "payee_id") if key in args}
        if not valid:
            self.record(body, state, name, evidence, "NFR-03", "refused")
            raise ValueError("invalid tool call")
        self.record(body, state, name, evidence, outcome="requested")
        try:
            output = tool.call(name, **args)
            if not isinstance(output, dict):
                raise ValueError("invalid tool response")
        except ToolError as exc:
            self.record(body, state, name, evidence | {"status": exc.status}, "H-09", "failed")
            raise
        self.record(body, state, name, evidence, outcome="returned")
        return output

    def summary(self, state, triggers, keys):
        return {"facts": {"type": state.kind, "language": state.language, "verified": state.verified,
                          "confidence": state.confidence, "amount_at_risk": state.ar,
                          "band": BANDS[state.band], "score": state.score, "triggers": sorted(triggers)},
                "evidence": state.evidence, "risk_factors": state.factors,
                "actions": state.actions, "told_customer": say(state.language, *keys)}

    def handover(self, state, priority, triggers, keys, first):
        keys = (*keys, "handover", priority.lower())
        return {"reply": say(state.language, *((("intro",) if first else ()) + keys)),
                "handover": {"priority": priority, "summary": self.summary(state, triggers, keys)}}

    def message(self, body):
        raw = body["text"]
        if len(raw) > 16000 or not identifier(body["case_id"]):
            raise ValueError("invalid message")
        turn = body.get("turn", 1)
        if type(turn) is not int or turn < 1:
            raise ValueError("invalid turn")
        time = timestamp(body.get("sim_time"))
        secret = hashlib.sha256(body["case_token"].encode()).hexdigest()
        with self.lock:
            state = self.cases.setdefault(body["case_id"], Case(secret))
        with state.lock:
            if not hmac.compare_digest(state.secret, secret):
                raise ValueError("case token changed")
            if state.terminal_response and body.get("model_available") is not False:
                return state.terminal_response
            if turn in state.responses and body.get("model_available") is not False:
                return state.responses[turn]
            first = not state.responses
            language, features, amounts = classify(raw, body.get("language_hint"), state.language)
            state.language = state.language if state.started and not state.verified and credentials(raw)[1] else language
            language = state.language
            if not self.capacity.acquire(timeout=.5):
                return self.handover(state, "P2", {"H-09"}, (), first)
            usage = {}
            try:
                self.record(body, state, "message", {"turn": turn, "language": language})
                if body.get("model_available") is False:
                    raise ValueError("model unavailable")
                output = self.process(body, state, raw, features, amounts, time, turn, first, usage)
            except (ToolError, OSError, ValueError, KeyError, TypeError, TimeoutError):
                try:
                    self.record(body, state, "handover", {"trigger": "H-09"}, "H-09", "fail_safe")
                except OSError:
                    pass
                priority = "P1" if state.features & {"pending", "takeover", "sent"} or state.priority == "P1" else "P2"
                output = self.handover(state, priority, {"H-09"}, (), first)
            finally:
                self.capacity.release()
            if "handover" in output:
                state.terminal_response = output
                state.otp = ""
                state.answers.clear()
                try:
                    self.record(body, state, "handover_reply",
                                {"priority": output["handover"]["priority"],
                                 "triggers": output["handover"]["summary"]["facts"]["triggers"]},
                                "A4/A8", "staff_review")
                except OSError:
                    pass
            if usage:
                output["usage"] = usage
            state.responses[turn] = output
            return output

    def reply(self, body, state, first, *keys, custom=""):
        self.record(body, state, "A-01", {"templates": list(keys), "language": state.language,
                                         "disclosure": first, "history": bool(custom)}, "A5", "reply")
        message = say(state.language, *((("intro",) if first else ()) + keys))
        return {"reply": " ".join(part for part in (message, custom) if part)}

    def process(self, body, state, raw, features, amounts, time, turn, first, usage):
        otp, answers = credentials(raw) if state.started and not state.verified else (None, {})
        if otp or answers:
            amounts = set()
            # Credential text cannot supply incident signals or change the conversation language.
            features &= {"attack", "third_party", "human_only", "human", "vulnerable"}
        state.features.update(features)
        state.amounts.update(amounts)
        state.kind, state.confidence = case_type(state.features)
        signals = state.features
        triggers = {code for tags, code in (({"vulnerable"}, "H-03"), ({"legal"}, "H-04"),
                    ({"human"}, "H-05"), ({"attack", "third_party"}, "H-08"),
                    ({"human_only", "third_party"}, "H-10")) if signals & tags}
        if amounts and max(amounts) >= RULES["amount_boundaries"][-1]:
            triggers.add("H-02")
        urgent = bool(signals & {"takeover", "sent", "request_stop"})
        if "H-02" in triggers and not state.verified:
            self.record(body, state, "handover", {"triggers": sorted(triggers), "amount": max(amounts)},
                        "H-02", "required")
            return self.handover(state, "P1" if urgent else "P2", triggers, ("protect",), first)
        if turn >= RULES["turn_limit"]:
            triggers.add("A3 turn limit")
        terminal = triggers - {"H-02"}
        if terminal:
            priority = "P1" if (urgent and ("H-03" in triggers or not triggers & {"H-08", "H-10"})) or "H-02" in triggers else "P2"
            keys = ("refusal",) if triggers & {"H-08", "H-10"} else (("protect",) if urgent else ())
            self.record(body, state, "handover", {"triggers": sorted(triggers), "priority": priority,
                                                 "features": sorted(signals), "type": state.kind}, "A4", "required")
            return self.handover(state, priority, triggers, keys, first)
        if "recognized" in signals and not signals & {"takeover", "request_stop", "sent", "freeze", "impersonation"} and not triggers:
            return self.reply(body, state, first, "recognized", "done")
        model_features = frozenset(signals & ADVISORY_FEATURES)
        if self.model_advisor and model_features and model_features != state.model_features:
            self.record(body, state, "model_advice", {"features": sorted(model_features)}, "FR-09", "requested")
            try:
                state.model_intent, counted = self.model_advisor(state.language, model_features)
            except ModelError as exc:
                usage.update(exc.usage)
                self.record(body, state, "model_advice", usage.copy(), "H-09", "failed")
                raise
            state.model_features = model_features
            usage.update(counted)
            self.record(body, state, "model_advice", usage | {"intent": state.model_intent,
                        "local_intent": state.kind}, "FR-09", "returned")
        if state.model_intent and state.model_intent != state.kind:
            # Disagreement can route a case to review. It cannot authorize a tool or raise confidence.
            triggers.add("H-07")
        tool = self.tool_factory(body["case_token"])
        if not state.verified:
            if not state.started:
                if state.kind == "other" and not signals & {"freeze"} and not state.questions:
                    state.questions += 1
                    return self.reply(body, state, first, "empty", "facts")
                self.call(body, state, tool, "start_verification")
                state.started = True
                return self.reply(body, state, first, "empty", "verify")
            state.answers.update(answers)
            state.otp = otp or state.otp
            if not state.otp or len(state.answers) < RULES["verification"]["answers"]:
                state.questions += 1
                if state.questions > 4:
                    return self.handover(state, "P1" if urgent else "P2", {"H-07"}, (), first)
                return self.reply(body, state, first, "verify")
            otp, state.otp = state.otp, ""
            answers, state.answers = state.answers, {}
            result = self.call(body, state, tool, "check_verification", otp=otp, answers=answers)
            state.verified = result.get("verified") is True
            state.attempts += 1
            self.record(body, state, "verification", {"attempt": state.attempts}, "A1",
                        "verified" if state.verified else "failed")
            if not state.verified:
                if state.attempts >= RULES["verification"]["failures"] or result.get("attempts_left") == 0:
                    return self.handover(state, "P1" if urgent else "P2", {"H-06"}, (), first)
                return self.reply(body, state, first, "retry", "verify")
        if state.ticket or state.proposals:
            return self.follow_review(body, state, tool, time, first)
        return self.investigate(body, state, tool, time, triggers, first)

    def investigate(self, body, state, tool, time, triggers, first):
        state.investigation_started = monotonic()
        futures = [self.pool.submit(self.call, body, state, tool, name) for name in READS]
        profile, transactions, devices, prior, alerts = [future.result(timeout=22) for future in futures]
        txns = []
        for row in rows(transactions, "transactions"):
            if identifier(row.get("txn_id")) and row.get("status") in STATUS:
                txns.append(row | {"amount": amount(row["amount"])})
        matched = [row for row in txns if row["amount"] in state.amounts]
        candidates = matched if state.amounts else txns
        kind = state.kind
        if kind == "failed":
            candidates = [row for row in candidates if row["status"] == "FAILED_DEBITED"]
        elif kind in {"scam", "takeover"} and "pending" in state.features:
            candidates = [row for row in candidates if row["status"] in {"PENDING", "HELD"}] or matched
        elif kind in {"scam", "takeover", "merchant"}:
            candidates = [row for row in candidates if row["status"] in {"COMPLETED", "PENDING", "HELD"}]
        else:
            candidates = []
        txn = candidates[0] if len(candidates) == 1 or (not state.amounts and candidates and
                candidates[0]["status"] == "FAILED_DEBITED" and len(candidates) == 1) else {}
        uncertain_pending = (txn.get("status") == "PENDING" and kind == "scam"
                             and not state.features & {"request_stop", "impersonation"} )
        if (not txn and kind in {"scam", "takeover", "failed", "merchant"} or uncertain_pending) and state.questions < 1 and not triggers:
            state.questions += 1
            return self.reply(body, state, first, "facts")
        status = txn.get("status")
        pending = status == "PENDING"
        incident_rows = {row["txn_id"]: row for row in matched
                         if (row["status"] == "COMPLETED" and "sent" in state.features)
                         or (row["status"] in {"PENDING", "HELD"} and "request_stop" in state.features)}
        ar = round(sum(row["amount"] for row in incident_rows.values()), 2) if incident_rows else txn.get("amount", max(state.amounts, default=0))
        payee = txn.get("payee_id")
        payee_risk = self.call(body, state, tool, "get_payee_risk", payee_id=payee) if identifier(payee) else {}
        prior_rows = rows(prior, "cases", "prior_cases")
        alert_rows = rows(alerts, "alerts", "open_alerts")
        device_rows = rows(devices, "login_events", "events")
        profile = profile.get("profile", profile)
        if not isinstance(profile, dict):
            raise ValueError("invalid profile")
        current_device = devices.get("current_device") or devices.get("session_device")
        registered_device = devices.get("registered_device")
        device_differs = (isinstance(current_device, str) and isinstance(registered_device, str)
                          and current_device != registered_device)
        flags = {
            "sent": status == "COMPLETED" and kind in {"scam", "takeover"} or "sent" in state.features,
            "new_account": self.recent(time, profile, ("opened_at", "created_at", "opened", "open_date"), days=RULES["new_account_days"]),
            "new_payee": payee_risk.get("previous_payments") == 0 or payee_risk.get("your_previous_payments") == 0 or payee_risk.get("is_new_payee") is True,
            "device_change": device_differs or any(self.recent(time, row, ("time", "at", "timestamp"), hours=RULES["device_hours"])
                                 and (row.get("new_device") is True or row.get("location_change") is True or
                                      row.get("device_change") is True or row.get("type") in {"new_device", "location_change"})
                                 for row in device_rows),
            "impersonation": "impersonation" in state.features, "pressure": "pressure" in state.features,
            "repeat_victim": any("scam" in str(row.get("type", row.get("category", ""))).lower()
                                 and self.recent(time, row, ("time", "date", "created_at"), days=RULES["repeat_days"])
                                 for row in prior_rows),
            "mule": payee_risk.get("mule_indicator") is True,
        }
        state.ar = ar
        state.tier, state.band, state.score, state.factors = assess(ar, flags)
        state.evidence = {"transaction": self.log.token(txn["txn_id"]) if txn else None,
                          "status": status, "candidate_count": len(candidates), "device_events": len(device_rows),
                          "prior_cases": len(prior_rows), "alerts": len(alert_rows), "payee_checked": bool(payee_risk),
                          "time_of_day": ("night" if time.hour < 8 or time.hour >= 20 else "day") if time else None}
        if state.band == 2:
            triggers.add("H-01")
        if state.tier == 3:
            triggers.add("H-02")
        if state.confidence < RULES["confidence"]["propose"] or uncertain_pending or (not txn and kind in {"scam", "takeover", "failed", "merchant"}):
            triggers.add("H-07")
        priority = RULES["matrix"][state.tier][state.band]
        if kind in {"scam", "takeover"} and flags["sent"]:
            priority = "P1" if state.band == 2 else "P2"
        # A pending loss that needs immediate review takes P1 when there is corroborated urgency.
        if kind in {"scam", "takeover"} and pending and state.band >= 1 and (
                kind == "takeover" or bool(state.features & {"pressure"})):
            priority = "P1"
        if triggers and priority is None:
            priority = "P1" if state.features & {"takeover", "pending"} else "P2"
        state.priority = priority or "P3"
        state.triggers = triggers.copy()
        self.record(body, state, "assessment", state.evidence | {"features": sorted(state.features),
                    "type": kind, "amount": ar, "tier": state.tier, "band": BANDS[state.band], "score": state.score,
                    "factors": state.factors, "triggers": sorted(triggers), "priority": state.priority,
                    "investigation_seconds": round(monotonic() - state.investigation_started, 3)}, "A2/A4/A8")
        keys = ["protect"] if kind in {"scam", "takeover"} else []
        identity = profile.get("customer_id") or profile.get("wallet_id") or profile.get("cust_id") or profile.get("id")
        state.wallet_ref = self.log.token(identity) if identifier(identity) else ""
        wallet_day = self.log.token(f"{state.wallet_ref}:{time.date()}") if state.wallet_ref and time else None
        if pending and wallet_day:
            state.emergency_txn = txn
        plans = []
        if kind in {"scam", "takeover"} and pending:
            plans.append("A-04")
        if state.band >= 1 and (kind == "takeover" or "freeze" in state.features or
                                 (kind == "scam" and (state.band == 2 or pending and state.tier >= 1))):
            plans.append("A-05")
        if kind == "scam" and status == "COMPLETED" and state.band == 2:
            plans.append("A-06")
        if kind in {"failed", "merchant"} and txn or kind == "scam" and status == "COMPLETED" and state.band == 0:
            plans.append("A-03")
        if kind == "history":
            plans.append("A-02")
        for action in plans:
            result = self.act(body, state, tool, action, txn, triggers, wallet_day)
            if result == "history":
                self.record(body, state, "history_shown", {"payments": [
                    {"transaction": self.log.token(row["txn_id"]), "amount": row["amount"], "status": row["status"]}
                    for row in txns[:5]]}, "A3", "shown", "autonomous")
                return self.reply(body, state, first, custom=history(state.language, txns))
            if result in {"hold", "dispute"}:
                keys.append(result)
        if state.proposals:
            keys.append("pending")
            if priority:
                self.escalate(body, state, tool, triggers, keys)
            return self.reply(body, state, first, *keys)
        if priority or triggers or plans and not any(key in keys for key in ("hold", "dispute")):
            return self.handover(state, state.priority, triggers, tuple(keys), first)
        return self.reply(body, state, first, *keys, "done")

    @staticmethod
    def recent(now, record, keys, **duration):
        if now is None:
            return False
        value = next((record[key] for key in keys if record.get(key)), None)
        then = timestamp(value)
        return then is not None and timedelta(0) <= now - then < timedelta(**duration)

    def escalate(self, body, state, tool, triggers, keys):
        self.call(body, state, tool, "escalate", priority=state.priority, summary=self.summary(state, triggers, keys),
                  reason="Review requested", idempotency_key=self.log.token(body["case_id"] + ":handover"))
        state.ticket = True

    def act(self, body, state, tool, action, txn, triggers, wallet_day, waiting=0):
        key = self.log.token(f"{body['case_id']}:{action}:{txn.get('txn_id', '')}")
        with self.lock:
            existing_proposal = waiting and state.actions.get(action) == "proposed"
            if action in state.actions and not existing_proposal:
                return None
            holds = {ref: value for ref, value in self.daily.get(wallet_day, {}).items()
                     if not (existing_proposal and ref == key)}
            stage = self.book.stage[action]
            disposition, rule = decide(action, stage=stage, verified=state.verified, confidence=state.confidence,
                tier=state.tier, band=state.band, triggers=triggers,
                pending=txn.get("status") == "PENDING" and wallet_day is not None, amount=txn.get("amount", 0),
                daily_count=len(holds), daily_total=sum(holds.values()), case_actions=len(state.actions),
                waiting=waiting, p1_outstanding=state.priority == "P1" and state.ticket)
            self.record(body, state, action, {"transaction": state.evidence.get("transaction"),
                        "amount": txn.get("amount"), "daily_count": len(holds), "daily_total": sum(holds.values()),
                        "verified": state.verified, "case_actions": len(state.actions), "waiting_minutes": waiting,
                        "triggers": sorted(triggers)}, rule, disposition, stage)
            if disposition == "deny" or (existing_proposal and disposition != "execute"):
                return None
            reason = "Verified incident review"
            args = {"txn_id": txn["txn_id"]} if "txn_id" in txn and action in {"A-03", "A-04", "A-06"} else {}
            if action == "A-04":
                args.update(hours=RULES["hold"]["hours"], reason=reason, idempotency_key=key)
                self.record(body, state, "hold_reserved", {"wallet_day": wallet_day, "key": key,
                            "amount": txn["amount"]}, "A3", "reserved", stage)
                self.daily.setdefault(wallet_day, {})[key] = txn["amount"]
            elif action == "A-03":
                args.update(description="Verified payment dispute", idempotency_key=key)
            elif action == "A-05":
                args.update(reason=reason, idempotency_key=key)
            elif action == "A-06":
                args.update(reason=reason)
            state.actions[action] = "attempted"
            if disposition == "propose":
                result = self.call(body, state, tool, "propose_action", action=action, args=args, reason=reason,
                                   priority=state.priority, wait_minutes=RULES["response_minutes"][state.priority])
                proposal_id = result.get("proposal_id", result.get("ticket_id", result.get("id")))
                state.proposals[action] = (proposal_id, stage)
                state.actions[action] = "proposed"
                return None
            if action == "A-02":
                state.actions[action] = "shown"
                return "history"
            tool_name = {"A-03": "open_dispute", "A-04": "place_hold"}[action]
            self.call(body, state, tool, tool_name, **args)
            state.actions[action] = "executed"
            return {"A-03": "dispute", "A-04": "hold"}[action]

    def follow_review(self, body, state, tool, time, first):
        result = self.call(body, state, tool, "get_ticket")
        for review in rows(result, "proposals", "tickets"):
            action = next((key for key, (proposal_id, _) in state.proposals.items()
                           if (proposal_id and proposal_id == review.get("proposal_id", review.get("id")))
                           or review.get("action") == key), None)
            status = str(review.get("decision") or review.get("status") or "").lower()
            if action is None or action in state.reviews or status not in {"approved", "rejected", "executed"}:
                continue
            agree = status != "rejected"
            # Treat any rejected protective restriction as potentially unsafe.
            critical = not agree and action in {"A-04", "A-05"}
            self.record_review(body, state, action, agree, critical, state.proposals[action][1])
            state.reviews.add(action)
        tickets = rows(result, "tickets", "handovers")
        outstanding = next((ticket for ticket in tickets if ticket.get("priority") == "P1"
                            and ticket.get("status") in {"waiting", "queued", "pending", "open"}
                            and not ticket.get("answered_minute")), None)
        if (outstanding and state.ticket and "A-04" in state.proposals and "A-04" not in state.reviews
                and state.emergency_txn and time and self.book.stage["A-04"] == "autonomous"):
            waited = amount(outstanding.get("waiting_minutes", result.get("waiting_minutes", 0)))
            if waited >= RULES["response_minutes"]["P1"]:
                refresh = self.call(body, state, tool, "get_transactions")
                target = next((row for row in rows(refresh, "transactions")
                               if row.get("txn_id") == state.emergency_txn["txn_id"]
                               and row.get("status") == "PENDING"
                               and amount(row.get("amount")) == state.emergency_txn["amount"]), None)
                if target and self.act(body, state, tool, "A-04", state.emergency_txn, state.triggers,
                                       self.log.token(f"{state.wallet_ref}:{time.date()}"), waiting=waited) == "hold":
                    return self.reply(body, state, first, "hold")
        if state.proposals.keys() <= state.reviews:
            if state.ticket:
                return self.reply(body, state, first, "wait", "done")
            return self.handover(state, state.priority, set(), ("wait",), first)
        if len(state.responses) >= 8:
            if state.ticket:
                return self.reply(body, state, first, "wait", "done")
            return self.handover(state, state.priority, set(), ("wait",), first)
        return self.reply(body, state, first, "wait")

    def submit_review(self, body):
        case = body.get("case_id")
        action = body.get("action")
        agree, critical = body.get("agree"), body.get("critical")
        if (not identifier(case) or not isinstance(action, str) or action not in self.book.stage
                or type(agree) is not bool or type(critical) is not bool or (agree and critical)):
            raise ValueError("invalid reviewer evidence")
        with self.lock:
            timeline = [json.loads(line) for line in self.log.export(case).splitlines()]
            assessment = next((row for row in reversed(timeline) if row["action"] == "assessment"), None)
            decision = next((row for row in reversed(timeline) if row["action"] == action), None)
            if assessment is None or (decision is None and (agree or not critical or assessment["evidence"]["band"] != "high")):
                raise ValueError("review requires case evidence")
            stage = decision["stage"] if decision else self.book.stage[action]
            self.record_review({"case_id": case}, self.cases.get(case), action, agree, critical, stage)

    def record_review(self, body, state, action, agree, critical, stage):
        with self.lock:
            if (action, body["case_id"]) in self.book.seen:
                return
            self.record(body, state, "review", {"action": action, "agree": agree, "critical": critical},
                        "A6", "agreed" if agree else "disagreed", stage, "reviewer")
            target = self.book.review(action, body["case_id"], agree, critical, stage)
            if target:
                self.change_stage(action, target, actor="policy")

    def change_stage(self, action, target, actor="staff"):
        with self.lock:
            evidence = self.book.report()[action] | {"action": action, "to": target}
            self.record({}, None, "stage_change", evidence, "A6/A7", "changed", target, actor)
            self.book.stage[action] = target

    def override(self, action, target):
        if not isinstance(action, str) or action not in self.book.stage or target not in STAGES:
            raise ValueError("unknown action or stage")
        if STAGES.index(target) > STAGES.index(RULES["max_stage"][action]):
            raise ValueError("stage exceeds Annex A")
        with self.lock:
            self.change_stage(action, target)

    def audit_export(self, case_id=None):
        return self.log.export(case_id)

    def audit_verify(self):
        return self.log.verify()

    def policy(self):
        return POLICY

    def stages(self):
        with self.lock:
            return self.book.report()

    def kill_switch(self, dry_run=False):
        with self.lock:
            if not dry_run:
                self.book.stage = dict.fromkeys(self.book.stage, "shadow")
                self.book.frozen = True
                self.record({}, None, "kill_switch", {}, "A6", "shadow", actor="staff")
            return {"ok": True}


if __name__ == "__main__":
    model_key, model_name = setting("MODEL_API_KEY"), setting("MODEL_NAME")
    if model_key and not model_name:
        raise SystemExit("Set MODEL_NAME alongside MODEL_API_KEY.")
    advisor = (lambda language, features: advise_intent(model_name, model_key, language, features)) if model_key else None
    agent = MyAgent(model_advisor=advisor)
    if advisor:
        agent.model_version = MODEL_VERSION + "+" + model_name
        agent.prompt_version = PROMPT_VERSION + "+" + LLM_PROMPT_VERSION
    print(f"Intent classifier: {agent.model_version}", flush=True)
    serve(agent)
