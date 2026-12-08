"""Execute optimized arithmetic and emit day-by-day plans for winning stays."""
from .catalog import Catalog
from .intermediate import OUTPUTS, Quad
from .optimizer import OPERATIONS, best_three
from .semantic import SymbolTable, eligible

def execute(program: list[Quad], inputs: dict) -> dict:
    memory = inputs.copy()
    def read(value):
        return memory[value] if isinstance(value, str) else value
    for q in program:
        a = read(q.arg1)
        memory[q.result] = a if q.op == "mov" else OPERATIONS[q.op](a, read(q.arg2))
    return {k: memory[k] for k in OUTPUTS}

def emit(program: list[Quad], table: SymbolTable, catalog: Catalog) -> tuple[list, dict]:
    candidates, evaluated = [], 0
    duration = table.value("days")
    for place, hotel in eligible(table, catalog):
        for days in ([duration] if duration else range(1, 16)):
            cost = execute(program, {"candidate_days": days, "nightly_rate": hotel["price_per_night"],
                           "food_rate": place["food_per_day_per_person"], "fare": place["transport_cost_per_person"]})
            evaluated += 1
            if cost["remaining"] >= 0:
                candidates.append({"destination": place["name"], "region": place["region"], "days": days,
                    "people": table.value("people"), "rooms": cost.pop("rooms"), "hotel": hotel, "cost": cost})
    winners = best_three(candidates)
    for plan in winners:
        attractions = catalog.places[plan["destination"]]["attractions"]
        plan["itinerary"] = [{"day": i+1, "activity": ("Explore " if i < len(attractions) else "Free time at ")
                             + attractions[i % len(attractions)]} for i in range(plan["days"])]
    return winners, {"evaluated": evaluated, "affordable": len(candidates), "selected": len(winners)}
