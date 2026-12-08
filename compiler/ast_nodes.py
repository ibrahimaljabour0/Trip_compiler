"""Typed abstract syntax omits punctuation and preserves clause origins."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Clause:
    value: int | str | list[str]
    source: str

class BudgetNode(Clause): pass
class DestinationNode(Clause): pass
class DurationNode(Clause): pass
class PeopleNode(Clause): pass
class CategoryNode(Clause): pass
class IntentNode(Clause): pass

@dataclass
class QueryNode:
    children: list[Clause]

    def as_dict(self) -> dict:
        return {"type": "QueryNode", "children": [
            {"type": type(c).__name__, "value": c.value, "source": c.source} for c in self.children]}
