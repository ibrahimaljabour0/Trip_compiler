"""Read and index the immutable planning catalog at startup."""
import json
from pathlib import Path

class Catalog:
    def __init__(self, root: Path):
        places = json.loads((root / "destinations.json").read_text(encoding="utf8"))
        self.places = {p["name"]: p for p in places}
        self.aliases = {a.casefold(): p["name"] for p in places for a in [p["name"], *p["aliases"]]}
        self.hotels = {name: [] for name in self.places}
        for path in sorted((root / "hotels").glob("*.json")):
            for hotel in json.loads(path.read_text(encoding="utf8")):
                self.hotels[hotel["destination"]].append(hotel)

CATALOG = Catalog(Path(__file__).resolve().parents[1] / "data")
