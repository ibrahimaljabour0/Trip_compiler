"""Bind clause values, supply defaults and check catalog feasibility."""
from .ast_nodes import BudgetNode, CategoryNode, DestinationNode, DurationNode, PeopleNode, QueryNode
from .catalog import Catalog
from .errors import SemanticError

class SymbolTable(dict):
    def bind(self, key: str, value, source: str) -> None:
        self[key] = {"type": type(value).__name__, "value": value, "source": source}

    def value(self, name: str):
        return self[name]["value"]

FIELDS = {BudgetNode: "budget", DestinationNode: "destinations", DurationNode: "days",
          PeopleNode: "people", CategoryNode: "category"}
DEFAULTS = {"budget": 30000, "destinations": [], "days": None, "people": 1, "category": "any"}

def eligible(table: SymbolTable, catalog: Catalog):
    for name in table.value("destinations") or catalog.places:
        for hotel in catalog.hotels[name]:
            if table.value("category") in ("any", hotel["category"]):
                yield catalog.places[name], hotel

def analyze(tree: QueryNode, catalog: Catalog) -> SymbolTable:
    table = SymbolTable()
    for node in tree.children:
        key = FIELDS.get(type(node))
        if key is None:
            continue
        value = node.value
        if key == "destinations":
            previous = table.get(key, {})
            value = previous.get("value", []) + value
            if len(set(value)) != len(value):
                raise SemanticError("A destination appears twice. List each place once.")
            if any(name not in catalog.places for name in value):
                raise SemanticError("Choose a destination from the northern travel catalog.")
        elif key in table:
            raise SemanticError(f"Specify one {key}. Found {table.value(key)} and {value}.")
        table.bind(key, value, node.source)
    for key, value in DEFAULTS.items():
        if key not in table:
            table.bind(key, value, "default")
    people, days, budget = (table.value(k) for k in ("people", "days", "budget"))
    for key, value in (("days", days), ("people", people)):
        if value is not None and not 1 <= value <= 15:
            raise SemanticError(f"Choose between 1 and 15 {key}.")
    if budget <= 0:
        raise SemanticError("Budget must be positive.")
    rooms = (people + 1) // 2
    minimum = min((p["transport_cost_per_person"] * people + (days or 1) *
                   (h["price_per_night"] * rooms + p["food_per_day_per_person"] * people)
                   for p, h in eligible(table, catalog)), default=None)
    if minimum is None:
        raise SemanticError("There are no stays in the chosen category for these places.")
    if budget < minimum:
        where = " or ".join(table.value("destinations")) or "the available destinations"
        raise SemanticError(f"For {where}, the minimum is PKR {minimum:,} for {days or 1} day(s) and {people} guest(s). Your budget is PKR {budget:,}.")
    return table
