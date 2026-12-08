"""Compile locally first and preserve diagnostics across one normalization attempt."""
import os
from dataclasses import asdict
from .catalog import CATALOG
from .lexer import scan
from .parser import Parser
from .semantic import analyze
from .intermediate import generate
from .optimizer import optimize
from .codegen import emit
from .errors import CompileError, SyntaxError_

def attempt(query: str) -> dict:
    out = {"query": query, "ok": False, "tokens": [], "grammar_matches": [], "ast": None,
           "symbol_table": None, "tac_before": [], "optimization_log": [], "tac_after": [],
           "plans": [], "selection": None, "failed_phase": None, "message": ""}
    try:
        if not query.strip() or len(query) > 1000:
            raise SyntaxError_("Enter a trip request between 1 and 1,000 characters.")
        tokens = scan(query)
        out["tokens"] = [asdict(t) for t in tokens]
        parser = Parser(tokens)
        out["grammar_matches"] = parser.matches
        tree = parser.parse()
        out["ast"] = tree.as_dict()
        table = analyze(tree, CATALOG)
        out["symbol_table"] = table
        program = generate(tree, table)
        out["tac_before"] = [asdict(q) for q in program]
        optimized, out["optimization_log"] = optimize(program)
        out["tac_after"] = [asdict(q) for q in optimized]
        out["plans"], out["selection"] = emit(optimized, table, CATALOG)
        out["ok"] = True
    except CompileError as exc:
        out.update(failed_phase=exc.phase, message=str(exc), recoverable=exc.recoverable)
    return out

def compile_query(query: str, normalizer=None) -> dict:
    raw = attempt(query)
    result = dict(raw, gemini_used=False, normalized_query=None)
    if not raw.get("recoverable"):
        return result
    if normalizer is None and not os.getenv("GEMINI_API_KEY"):
        result["message"] += " Gemini language help is off because GEMINI_API_KEY is missing."
        return result
    if normalizer is None:
        from llm.gemini_normalizer import normalize as normalizer
    result.update(gemini_used=True, raw_attempt=raw)
    try:
        clean = normalizer(query, list(CATALOG.places))
    except Exception:
        result["message"] = "Gemini language help is unavailable. Try 'Hunza 3 days budget 60000'."
        return result
    if not clean or clean == "INVALID_QUERY":
        result["message"] = "Please enter a Northern Pakistan travel request, such as 'Hunza 3 days budget 60000'."
        return result
    result.update(attempt(clean), normalized_query=clean)
    if not result["ok"]:
        result["message"] += " Try 'Naran 3 days budget 25000'."
    return result
