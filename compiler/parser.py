"""Predictive recursive descent over significant tokens."""
# Grammar after removal of FILLER and PREPOSITION. Adjacent places bind greedily.
# <query>       ::= <clause> <tail>
# <tail>        ::= <clause> <tail> | ε
# <clause>      ::= <budget> | <duration> | <people> | <destinations> | CATEGORY | TRIP_VERB
# <budget>      ::= <prefix> NUMBER <scale-opt> | NUMBER <suffix>
# <prefix>      ::= BUDGET_KW_EXCEPT_K
# <scale-opt>   ::= K | ε
# <suffix>      ::= BUDGET_KW_EXCEPT_K | K <marker-opt>
# <marker-opt>  ::= BUDGET_KW_EXCEPT_K | ε
# <duration>    ::= NUMBER DAYS_UNIT
# <people>      ::= NUMBER PEOPLE_UNIT
# <destinations>::= DESTINATION <more-places>
# <more-places> ::= DESTINATION <more-places> | ε
from .ast_nodes import (BudgetNode, CategoryNode, Clause, DestinationNode, DurationNode,
                        IntentNode, PeopleNode, QueryNode)
from .errors import SyntaxError_, UnknownText
from .tokens import Token

class Parser:
    def __init__(self, tokens: list[Token]):
        self.tokens = [t for t in tokens if t.type not in {"FILLER", "PREPOSITION"}]
        self.pos = 0
        self.matches: list[str] = []

    def at(self, kind: str) -> bool:
        return self.pos < len(self.tokens) and self.tokens[self.pos].type == kind

    def take(self) -> Token:
        token = self.tokens[self.pos]
        self.pos += 1
        return token

    def marker(self) -> bool:
        return self.at("BUDGET_KW") and self.tokens[self.pos].value != "k"

    def scale(self) -> bool:
        return self.at("BUDGET_KW") and self.tokens[self.pos].value == "k"

    def parse(self) -> QueryNode:
        if not self.tokens:
            raise SyntaxError_("Enter a destination, budget or trip request to get started.")
        children = []
        while self.pos < len(self.tokens):
            children.append(self.clause())
        return QueryNode(children)

    def clause(self) -> Clause:
        start = self.pos
        first = self.take()
        source = f"line {first.line}, column {first.column}"
        kind, value = first.type, first.value
        if kind == "DESTINATION":
            places = [value]
            while self.at("DESTINATION"):
                places.append(self.take().value)
            node = DestinationNode(places, source)
        elif kind == "NUMBER":
            node = self.number_clause(value, source)
        elif kind == "BUDGET_KW" and value != "k":
            if not self.at("NUMBER"):
                raise SyntaxError_(f"Give a numeric budget after '{first.lexeme}' at {source}.")
            amount = self.take().value
            if self.scale():
                self.take()
                amount *= 1000
            node = BudgetNode(amount, source)
        elif kind in {"TRIP_VERB", "CATEGORY"}:
            node = (IntentNode if kind == "TRIP_VERB" else CategoryNode)(value, source)
        elif kind == "UNKNOWN":
            raise UnknownText(f"I couldn't understand '{first.lexeme}' at {source}. Try a trip request such as 'Hunza budget 60k'.")
        else:
            raise SyntaxError_(f"Unexpected '{first.lexeme}' at {source}. Put a number before a unit.")
        self.matches.append(f"{type(node).__name__} ← " + " ".join(
            t.lexeme for t in self.tokens[start:self.pos]))
        return node

    def number_clause(self, value: int, source: str) -> Clause:
        if self.at("DAYS_UNIT") or self.at("PEOPLE_UNIT"):
            cls = DurationNode if self.take().type == "DAYS_UNIT" else PeopleNode
            return cls(value, source)
        if self.marker():
            self.take()
            return BudgetNode(value, source)
        if self.scale():
            self.take()
            if self.marker():
                self.take()
            return BudgetNode(value * 1000, source)
        error = UnknownText if self.at("UNKNOWN") else SyntaxError_
        raise error(f"The number at {source} needs a unit, such as '3 days' or 'budget 20000'.")
