import re

from .rules import ORDERS, Rule, applicable, interpret


def resolve(question, clauses, order, minute, seed=""):
    q = question.lower().strip()
    if not q or len(q) > 500:
        raise ValueError("Enter a question of 1–500 characters")
    match = re.search(r"\br\d+\b", q)
    seed = seed or (match[0].upper() if match else "")
    if re.search(r"\b(law|legal|legislation|regulation|statute)\b", q) or (
        not seed and not re.search(r"cancel|dispatch", q)
    ):
        return dict(
            verdict="unsupported",
            reason="Only order cancellation and scheduled dispatch rules are supported.",
        )
    if seed and seed not in clauses:
        return dict(verdict="incomplete", reason="Unknown clause " + seed)
    if seed and clauses[seed]["kind"] == "other" and not clauses[seed].get("flagged"):
        return dict(verdict="unsupported", reason=f"{seed} is outside cancellation and dispatch.")
    scopes = [s for s in ORDERS if re.search(r"\b" + s + r"\b", q)]
    if order and order not in ORDERS:
        raise ValueError("Unknown order type")
    if len(scopes) > 1 or (order and scopes and order != scopes[0]):
        return dict(verdict="clarify", reason="Choose one matching order type.")
    if (
        seed
        and clauses[seed]["order"] != "all"
        and (scopes or order)
        and clauses[seed]["order"] != (order or scopes[0])
    ):
        return dict(verdict="clarify", reason="The selected clause covers a different order type.")
    options = [s for s in ORDERS if applicable(clauses, s)]
    inferred = clauses[seed]["order"] if seed else "all"
    order = order or (scopes[0] if scopes else inferred)
    if order == "all":
        if len(options) != 1:
            return dict(
                verdict="clarify", reason="Which order type should be checked, standard or express?"
            )
        order = options[0]
    m = re.search(r"\bminute\s+(-?\d+|ten)\b", q)
    if m and minute is not None and minute != (10 if m[1] == "ten" else int(m[1])):
        return dict(
            verdict="clarify",
            reason="The question and the selected request minute differ. Which minute should be checked?",
        )
    if m and minute is None:
        minute = 10 if m[1] == "ten" else int(m[1])
    if minute is not None and (type(minute) is not int or not 0 <= minute <= 60):
        raise ValueError("Minute must be 0–60")
    return dict(order=order, minute=minute, seed=seed)


def checked_rules(clauses, ids):
    rules = {}
    for i in ids:
        c = clauses[i]
        r = Rule(**{k: c[k] for k in ("kind", "order", "lo", "hi", "excluded")})
        if c["status"] != "verified" or interpret(c["text"]) != r:
            raise ValueError("Unverified interpretation")
        rules[i] = r
    return rules


def exact(snap, docs, order):
    return all(
        d["revision"] == snap["revision"]
        and ("project" not in snap or snap["project"] == d.get("project"))
        and d["id"] in snap["clauses"]
        and snap["clauses"][d["id"]]["order"] in (order, "all")
        and all(d.get(k) == snap["clauses"][d["id"]][k] for k in ("text", "file", "start", "end"))
        for d in docs
    )


def describe(check, ids):
    cited = " ".join("[" + i + "]" for i in ids)
    if check.get("reason"):
        return check["reason"] + " " + cited
    if check.get("decision") == "schedule":
        return "No scheduled minute satisfies all dispatch windows. " + cited
    text = f"At request minute {check['minute']}, {check['failed']} of {check['total']} legal schedules force both acceptance and rejection."
    if check["failing"] is not None:
        text += f" Dispatch at {check['failing']} fails."
    if check["passing"] is not None:
        text += f" Dispatch at {check['passing']} permits {check['action']}."
    return text + " " + cited


def findings(result):
    ids = result.get("checked", [])
    ranges = result.get("ranges") or [result]
    rows = []
    for c in ranges:
        sources = sorted(set(c.get("core") or ids) | set(result.get("bounds", [])))
        start = c.get("start", c.get("minute"))
        rows.append(
            dict(
                decision=result.get("decision", "cancellation"),
                order=result.get("order", ""),
                sources=sources,
                start=start,
                end=c.get("end", start),
                verdict=c["verdict"],
                summary=describe(c, sources),
            )
        )
    return rows


def scan_jobs(clauses):
    for order in ORDERS:
        relevant = applicable(clauses, order)
        decisions = [i for i in relevant if clauses[i]["kind"] != "schedule"]
        for i in decisions or relevant[:1]:
            yield (f"{i} cancellation for {order} orders", order, None, i)


def compare(before, after):
    def group(run):
        out = {}
        for f in run["findings"]:
            key = (f["decision"], f["order"], tuple(f["sources"]))
            out.setdefault(key, []).append((f["start"], f["end"], f["verdict"]))
        return out

    a, b = group(before), group(after)
    gaps = {
        f["order"]
        for run in (before, after)
        for f in run["findings"]
        if f["verdict"] in ("incomplete", "clarify")
    }
    # Losing a decisive source is not evidence of a successful fix.
    for key in a:
        if set(key[2]).intersection(after.get("excluded", {})):
            gaps.add(key[1])
    result = []
    for key in sorted(a.keys() | b.keys()):
        status = (
            "unassessed"
            if key[1] in gaps
            else (
                "new"
                if key not in a
                else "absent"
                if key not in b
                else "unchanged"
                if a[key] == b[key]
                else "changed"
            )
        )
        result.append(
            dict(
                decision=key[0],
                order=key[1],
                sources=list(key[2]),
                status=status,
                before=a.get(key, []),
                after=b.get(key, []),
            )
        )
    return result
