"""A closed grammar. Unknown qualifiers never silently drop out."""

import re
from dataclasses import dataclass

ORDERS = ("standard", "express")
KINDS = ("accept", "reject", "schedule", "trigger")
LABELS = {
    "conflict": "Conflict under stated rules",
    "conditional": "Conditional conflict",
    "clear": "No conflict found in checked cases",
    "clarify": "Needs clarification",
    "incomplete": "Incomplete review",
    "unsupported": "Outside review scope",
}


@dataclass(frozen=True)
class Rule:
    kind: str
    order: str
    lo: int = 0
    hi: int = 60
    excluded: str = ""

    def __post_init__(self):
        if self.order not in (*ORDERS, "all") or self.kind not in (*KINDS, "unclear", "other"):
            raise ValueError("Unknown order or rule")
        if not (type(self.lo) is type(self.hi) is int and 0 <= self.lo <= self.hi <= 60):
            raise ValueError("Invalid inclusive minute range")
        if self.excluded and (self.excluded not in ORDERS or self.order in ("all", self.excluded)):
            raise ValueError("Contradictory exclusion")
        if self.kind == "trigger" and (self.lo, self.hi) != (0, 60):
            raise ValueError("Unexpected bounds on dispatch trigger")

    def status(self, proposal):
        if self.kind == "other":
            return "excluded"
        if self.kind == "unclear":
            return "unclear"
        expected = {k: v for k, v in self.fields().items() if k != "excluded"}
        return "verified" if proposal == expected else "model disagreement"

    def obligation(self, t, d):
        if self.kind == "trigger":
            return "reject" if t >= d else None
        if self.kind == "schedule":
            return "allowed" if self.lo <= d <= self.hi else "excluded"
        return self.kind if self.lo <= t <= self.hi else None

    def fields(self):
        return dict(
            kind=self.kind, order=self.order, lo=self.lo, hi=self.hi, excluded=self.excluded
        )


def interpret(text):
    s = " ".join(text.lower().split()).rstrip(".")
    s = re.sub(r"\. see r\d+$", "", s)
    scope = r"(standard|express|all|all orders except (?:standard|express))"
    m = re.fullmatch(
        "for "
        + scope
        + r" orders, (accept|reject|do not accept) cancellation requests from minute (\d+) through minute (\d+) inclusive",
        s,
    )
    if m:
        group, verb, a, b = m.groups()
        excluded = group.split()[-1] if "except" in group else ""
        order = next(o for o in ORDERS if o != excluded) if excluded else group
        if 0 <= int(a) <= int(b) <= 60:
            return Rule("accept" if verb == "accept" else "reject", order, int(a), int(b), excluded)
    m = re.fullmatch(
        r"schedule every (standard|express) order for dispatch between minutes (\d+) and (\d+) inclusive, measured from placement",
        s,
    )
    if m and 0 <= int(m[2]) <= int(m[3]) <= 60:
        return Rule("schedule", m[1], int(m[2]), int(m[3]))
    for pattern in (
        r"reject a cancellation requested at or after the scheduled dispatch minute for an? (standard|express) order",
        r"for (standard|express) orders, (?:reject|do not accept) cancellation requests at or after the scheduled dispatch minute",
    ):
        m = re.fullmatch(pattern, s)
        if m:
            return Rule("trigger", m[1])
    names = [o for o in ORDERS if re.search(r"\b" + o + r"\b", s)]
    order = names[0] if len(names) == 1 and not re.search(r"except|unless|excluding", s) else "all"
    relevant = re.search(r"cancel|dispatch|exception to|\br\d+\b", s)
    receipt = re.fullmatch(
        r"(?:show|print|display) (?:a |the )?(?:cancellation receipt|scheduled dispatch minute)(?: (?:in|on) (?:the )?(?:order history|invoice|receipt|label))?",
        s,
    )
    return Rule("unclear" if relevant and not receipt else "other", order)


def classify(failed, total):
    if failed == total:
        return "conflict"
    return "conditional" if failed else "clear"


def references(text):
    return list(dict.fromkeys(re.findall(r"\bR\d+\b", text)))


def applicable(clauses, order):
    return [
        i
        for i, c in clauses.items()
        if (c["kind"] != "other" or c.get("flagged")) and c["order"] in (order, "all")
    ]


def gaps(clauses, order, ids):
    required = applicable(clauses, order)
    missing = [i for i in required if i not in ids]
    for i in required:
        for ref in clauses[i]["refs"]:
            if ref not in clauses or (clauses[ref]["order"] in (order, "all") and ref not in ids):
                missing.append(ref)
    return sorted(set(missing))


def assess(clauses, order, ids):
    relevant = applicable(clauses, order)
    missing = gaps(clauses, order, ids)
    if missing:
        return "incomplete", "Missing dependencies or 12-clause cap: " + ", ".join(missing)
    for i in relevant:
        c = clauses[i]
        if c["status"] != "verified":
            return (
                "clarify",
                f"{i} ({c['status']}) — Which order type, action and minute condition does this clause require?",
            )
    kinds = {clauses[i]["kind"] for i in relevant}
    if "trigger" in kinds and "schedule" not in kinds:
        return "incomplete", "Missing scheduled dispatch bounds"
    if kinds == {"schedule"}:
        bounds = [clauses[i] for i in relevant]
        if max(c["lo"] for c in bounds) > min(c["hi"] for c in bounds):
            return None, ""
    if not kinds.intersection(("accept", "reject", "trigger")):
        return "incomplete", "No supported cancellation decision for this order"
    return None, ""


def merge_minutes(checks):
    ranges = []
    for c in checks:
        key = (c["verdict"], tuple(c["core"]), c["action"])
        if ranges and ranges[-1]["key"] == key and ranges[-1]["end"] + 1 == c["minute"]:
            ranges[-1]["end"] = c["minute"]
        else:
            ranges.append(dict(key=key, start=c["minute"], end=c["minute"], **c))
    for item in ranges:
        del item["key"]
    return ranges
