"""Forward value numbering and a backward liveness sweep over pure SSA."""
from dataclasses import asdict
from operator import add, sub, mul, floordiv
from .intermediate import OUTPUTS, Quad

OPERATIONS = {"+": add, "-": sub, "*": mul, "//": floordiv}

def optimize(program: list[Quad], outputs=OUTPUTS) -> tuple[list[Quad], list[dict]]:
    aliases, expressions, rewritten, log = {}, {}, [], []
    def record(rule, before, after):
        log.append({"rule": rule, "before": asdict(before), "after": asdict(after) if after else None})
    for old in program:
        a, b = aliases.get(old.arg1, old.arg1), aliases.get(old.arg2, old.arg2)
        q = Quad(old.op, a, b, old.result)
        if q != old:
            record("Operand propagation", old, q)
        rule, value = None, None
        key = (q.op, a, b)
        if q.op == "mov":
            value = a
        elif isinstance(a, int) and isinstance(b, int):
            rule, value = "Constant folding", OPERATIONS[q.op](a, b)
        elif (q.op, b) in {("*", 1), ("+", 0), ("-", 0), ("//", 1)}:
            rule, value = "Algebraic simplification", a
        elif (q.op, a) in {("*", 1), ("+", 0)}:
            rule, value = "Algebraic simplification", b
        elif key in expressions:
            rule, value = "Common sub-expression elimination", expressions[key]
        else:
            expressions[key] = q.result
        if value is not None:
            aliases[q.result] = value
            replacement = Quad("mov", value, None, q.result)
            if rule:
                record(rule, q, replacement)
            q = replacement
        rewritten.append(q)
    live, kept = set(outputs), []
    for q in reversed(rewritten):
        if q.result in live:
            live.remove(q.result)
            live.update(v for v in (q.arg1, q.arg2) if isinstance(v, str))
            kept.append(q)
        else:
            record("Dead code elimination", q, None)
    return kept[::-1], log

def best_three(candidates: list[dict]) -> list[dict]:
    """Rank each stay's longest feasible trip by days, total cost, rating and ID."""
    ordered = sorted(candidates, key=lambda c: (-c["days"], c["cost"]["total"],
                     -c["hotel"]["rating"], c["hotel"]["id"]))
    seen, winners = set(), []
    for candidate in ordered:
        if candidate["hotel"]["id"] not in seen:
            winners.append(candidate)
            seen.add(candidate["hotel"]["id"])
        if len(winners) == 3:
            break
    return winners
