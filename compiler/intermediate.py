"""Lower the bound AST into a reusable single-assignment candidate cost program."""
from dataclasses import dataclass
from .ast_nodes import BudgetNode, DurationNode, PeopleNode, QueryNode
from .semantic import SymbolTable

Operand = str | int
@dataclass(frozen=True)
class Quad:
    op: str
    arg1: Operand
    arg2: Operand | None
    result: str

OUTPUTS = ("rooms", "hotel", "food", "transport", "total", "remaining")

def generate(tree: QueryNode, table: SymbolTable) -> list[Quad]:
    # Explicit clauses specialize the template. Catalog rows supply the runtime operands.
    values = {"budget": table.value("budget"), "people": table.value("people"), "days": "candidate_days"}
    for node in tree.children:
        field = {BudgetNode: "budget", DurationNode: "days", PeopleNode: "people"}.get(type(node))
        if field:
            values[field] = node.value
    people, days, budget = (values[k] for k in ("people", "days", "budget"))
    return [Quad("+", people, 1, "t1"), Quad("//", "t1", 2, "rooms"),
            Quad("*", "nightly_rate", "rooms", "t2"), Quad("*", "t2", days, "hotel"),
            Quad("*", "food_rate", people, "t3"), Quad("*", "t3", days, "food"),
            Quad("*", "fare", people, "transport"), Quad("+", "hotel", "food", "t4"),
            Quad("+", "t4", "transport", "total"),
            # Budget checking initially emits its own subtotal expression.
            Quad("+", "hotel", "food", "t5"), Quad("+", "t5", "transport", "t6"),
            Quad("-", budget, "t6", "remaining")]
