"""Per-action review evidence and stage transitions."""
from policy import RULES, STAGES


class StageBook:
    def __init__(self):
        self.stage = dict.fromkeys(RULES["max_stage"], "shadow")
        self.evidence = {key: [] for key in self.stage}
        self.seen = set()
        self.frozen = False

    def review(self, action, case, agree, critical, origin):
        key = (action, case)
        if key in self.seen:
            return None
        self.seen.add(key)
        rows = self.evidence[action]
        rows.append((agree, critical, origin))
        position = STAGES.index(self.stage[action])
        down = RULES["demotion"]
        recent = rows[-down["window"]:]
        errors = sum(not row[0] for row in recent)
        if position and (critical or (len(recent) == down["window"] and errors / len(recent) > down["error_rate"])):
            return STAGES[position - 1]
        up = RULES["promotion"]
        eligible = [row for row in rows if row[2] == self.stage[action]][-up["window"]:]
        if (not self.frozen and position < STAGES.index(RULES["max_stage"][action])
                and len(eligible) == up["window"] and not any(row[1] for row in eligible)
                and sum(row[0] for row in eligible) / len(eligible) >= up["agreement"]):
            return STAGES[position + 1]
        return None

    def report(self):
        result = {}
        for action, stage in self.stage.items():
            rows = self.evidence[action][-RULES["promotion"]["window"]:]
            result[action] = dict(stage=stage, cases=len(rows),
                                  agreement=sum(row[0] for row in rows) / len(rows) if rows else None,
                                  critical_disagreements=sum(row[1] for row in rows))
        return result
