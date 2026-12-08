"""Scanner vocabulary. K is a distinguished lexeme of BUDGET_KW."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Token:
    type: str
    lexeme: str
    position: int
    line: int
    column: int
    value: str | int

VOCAB = {word: kind for kind, words in {
    "TRIP_VERB": "plan trip travel recommend suggest visit go",
    "DAYS_UNIT": "day days din",
    "PEOPLE_UNIT": "person persons people members friends",
    "BUDGET_KW": "budget rupees rs pkr k",
    "CATEGORY": "cheap budget-friendly mid expensive luxury",
    "PREPOSITION": "to for from of in with at",
    "FILLER": "i have me a an the hotel hotels please want my is and around",
}.items() for word in words.split()}
