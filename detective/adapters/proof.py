"""Z3 compiler. Each call owns a context, including concurrent UI sessions."""

from time import monotonic

import z3

from detective.domain.rules import classify, merge_minutes


def prove(rules, minute):
    if minute is not None and (type(minute) is not int or not 0 <= minute <= 60):
        raise ValueError("Request outside 0–60")
    if any(r.kind not in ("accept", "reject", "schedule", "trigger") for r in rules.values()):
        raise ValueError("Cannot compile unresolved evidence")
    ctx = z3.Context()
    t, d = z3.Ints("request dispatch", ctx)
    accept = z3.Bool("accept", ctx)
    base = [t >= 0, t <= 60, d >= 0, d <= 60]
    constraints = {}
    schedules = []
    for i, r in sorted(rules.items()):
        if r.kind == "schedule":
            constraints[i] = z3.And(d >= r.lo, d <= r.hi)
            schedules.append(i)
        elif r.kind == "trigger":
            constraints[i] = z3.Implies(t >= d, z3.Not(accept))
        else:
            constraints[i] = z3.Implies(
                z3.And(t >= r.lo, t <= r.hi), accept if r.kind == "accept" else z3.Not(accept)
            )

    def solver(ids):
        s = z3.Solver(ctx=ctx)
        s.set(timeout=2000)
        s.add(*base, *(constraints[k] for k in ids))
        return s

    def sat(s, *assumptions):
        before = monotonic()
        result = s.check(*assumptions)
        if result == z3.unknown or monotonic() - before > 2:
            raise TimeoutError("Solver limit")
        return result == z3.sat

    def reduce(ids, *facts):
        core = sorted(ids)
        if sat(solver(core), *facts):
            raise ValueError("Contradiction not established")
        for i in list(core):
            trial = [k for k in core if k != i]
            # Recompile without that rule. Never inherit its schedule window.
            if not sat(solver(trial), *facts):
                core = trial
        return core

    timetable = solver(schedules)
    values = [d == i for i in range(61)]
    legal = [i for i in range(61) if sat(timetable, values[i])]
    if not legal:
        return dict(
            verdict="conflict",
            decision="schedule",
            core=reduce(schedules),
            checks=[],
            ranges=[],
            bounds=schedules,
            reason="Dispatch windows do not overlap.",
        )
    full = solver(constraints)
    checks = []
    for request in range(61) if minute is None else [minute]:
        fixed = t == request
        failed = []
        good = []
        for i in legal:
            (good if sat(full, fixed, values[i]) else failed).append(i)
        verdict = classify(len(failed), len(legal))
        core = []
        if verdict == "conflict":
            core = reduce(constraints, fixed)
        elif verdict == "conditional":
            core = reduce(constraints, fixed, values[failed[0]])
        passing = good[0] if good else None
        action = "incompatible"
        if good:
            yes = sat(full, fixed, values[passing], accept)
            no = sat(full, fixed, values[passing], z3.Not(accept))
            action = "either" if yes and no else ("accept" if yes else "reject")
        checks.append(
            dict(
                minute=request,
                verdict=verdict,
                core=core,
                total=len(legal),
                failed=len(failed),
                passing=passing,
                failing=failed[0] if failed else None,
                action=action,
                obligations={
                    i: r.obligation(request, (failed or good)[0]) for i, r in rules.items()
                },
            )
        )
    worst = max(checks, key=lambda c: c["failed"])
    return dict(
        **worst,
        decision="cancellation",
        bounds=schedules,
        window=[legal[0], legal[-1]],
        checks=checks,
        ranges=merge_minutes(checks),
    )
