"""Cursor-based scanner with longest-match lookup for destination names."""
import re
from .catalog import CATALOG
from .tokens import Token, VOCAB

NUMBER = re.compile(r"-?[0-9]+(?:,[0-9]{3}(?![0-9]))*")
WORD = re.compile(r"[^\W\d_]+(?:-[^\W\d_]+)*", re.UNICODE)
PLACES = [(re.compile(r"\s+".join(map(re.escape, name.split())) + r"(?!\w)", re.I), canonical)
          for name, canonical in sorted(CATALOG.aliases.items(), key=lambda item: -len(item[0]))]

def scan(source: str) -> list[Token]:
    tokens = []
    pos, line, column = 0, 1, 1
    while pos < len(source):
        ch = source[pos]
        raw, kind, value = ch, "UNKNOWN", ch
        if ch.isspace():
            kind = "SPACE"
        elif ch.isalpha():
            for pattern, canonical in PLACES:
                if match := pattern.match(source, pos):
                    raw, kind, value = match[0], "DESTINATION", canonical
                    break
            else:
                raw = WORD.match(source, pos)[0]
                value = raw.casefold()
                kind = VOCAB.get(value, "UNKNOWN")
                value = {"budget-friendly": "cheap", "luxury": "expensive"}.get(value, value)
        elif match := NUMBER.match(source, pos):
            raw, kind = match[0], "NUMBER"
            value = int(raw.replace(",", ""))
        elif ch in ",.!?" and not (ch in ",." and pos+1 < len(source) and source[pos+1].isdigit()):
            kind = "FILLER"
        if kind != "SPACE":
            tokens.append(Token(kind, raw, pos, line, column, value))
        line += raw.count("\n")
        column = len(raw.rsplit("\n", 1)[-1])+1 if "\n" in raw else column+len(raw)
        pos += len(raw)
    return tokens
