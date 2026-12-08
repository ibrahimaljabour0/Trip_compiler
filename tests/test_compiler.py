"""Regression tests for language recognition, typed constraints and VM equivalence."""
import pytest
from compiler.ast_nodes import BudgetNode, DestinationNode
from compiler.catalog import CATALOG
from compiler.codegen import execute
from compiler.errors import SyntaxError_
from compiler.intermediate import generate
from compiler.lexer import scan
from compiler.optimizer import optimize
from compiler.parser import Parser
from compiler.pipeline import compile_query
from compiler.semantic import analyze

def parse(text):
    return Parser(scan(text)).parse()

def test_positions_and_aliases():
    token = scan("trip\n  fairy   meadow")[1]
    assert (token.type, token.value, token.line, token.column, token.position) == (
        "DESTINATION", "Fairy Meadows", 2, 3, 7)

@pytest.mark.parametrize("text", ["20,000 budget","rs 20000","20k","budget 20k","20k pkr"])
def test_money_forms(text):
    node, = parse(text).children
    assert isinstance(node, BudgetNode) and node.value == 20000

def test_unknown_word_survives_scanner():
    assert scan("dayz")[0].type == "UNKNOWN"

def test_unsupported_destination_does_not_become_an_unconstrained_trip(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    result = compile_query("plan a trip to Lahore with budget 60000")
    assert result["failed_phase"] == "syntax" and result["plans"] == []

def test_destination_sequence():
    node, = parse("Naran and Kaghan").children
    assert isinstance(node, DestinationNode) and node.value == ["Naran","Kaghan"]

def test_any_clause_order():
    a = analyze(parse("mid hunza 4 days 2 people budget 60000"), CATALOG)
    b = analyze(parse("2 people 60k 4 days hunza mid"), CATALOG)
    assert {k:a.value(k) for k in a} == {k:b.value(k) for k in b}

def test_bare_number():
    with pytest.raises(SyntaxError_, match="unit"):
        parse("plan 22000")

@pytest.mark.parametrize("text,detail", [
    ("0 days","1 and 15"), ("16 people","1 and 15"), ("budget 0","positive"), ("-20k","positive"),
    ("budget 12000 budget 21000","one budget"), ("Hunza hunzaa","twice"),
    ("cheap luxury","one category"), ("Skardu 5 days budget 5000","36,250")])
def test_semantic_errors(text, detail):
    result = compile_query(text, lambda *_: pytest.fail("Unexpected fallback"))
    assert result["failed_phase"] == "semantic" and detail in result["message"]

def test_explicit_defaults():
    result = compile_query("Naran cheap hotel")
    assert result["symbol_table"]["budget"] == {"value":30000, "type":"int", "source":"default"}
    assert result["plans"][0]["days"] == 5

def test_generated_tac_and_all_optimizations():
    result = compile_query("20000 budget trip")
    assert result["tac_before"][0] == {"op":"+","arg1":1,"arg2":1,"result":"t1"}
    assert {"Constant folding","Common sub-expression elimination","Dead code elimination",
            "Algebraic simplification"} <= {e["rule"] for e in result["optimization_log"]}
    assert len(result["tac_before"]) > len(result["tac_after"])

@pytest.mark.parametrize("people", [1,2,3,8,15])
def test_vm_equivalence_and_cost(people):
    tree = parse(f"budget 500000 {people} people")
    program = generate(tree, analyze(tree,CATALOG))
    optimized, _ = optimize(program)
    for day in (1, 3, 15):
        inputs = dict(candidate_days=day, nightly_rate=4300, food_rate=1250, fare=4000)
        before, after = execute(program,inputs), execute(optimized,inputs)
        assert before == after
        assert after["rooms"] == (people+1)//2
        assert after["total"] == (4300*after["rooms"]+1250*people)*day + 4000*people
        assert after["remaining"] == 500000-after["total"]

def test_top_three_and_itinerary():
    result = compile_query("naran kaghan cheap hotel 3 days budget 25000")
    plans = result["plans"]
    assert len(plans) == 3 and result["selection"]["evaluated"] == 4
    assert [p["cost"]["total"] for p in plans] == sorted(p["cost"]["total"] for p in plans)
    for plan in plans:
        assert len(plan["itinerary"]) == 3 and plan["hotel"]["category"] == "cheap"
        assert plan["cost"]["remaining"] >= 0

def test_catalog_integrity():
    ids = set()
    for name, hotels in CATALOG.hotels.items():
        assert len(CATALOG.places[name]["attractions"]) >= 5
        for h in hotels:
            assert h["id"] not in ids and h["destination"] == name
            ids.add(h["id"])
    assert len(ids) >= 40

def test_normalized_recompilation():
    clean = "plan trip to Hunza for 3 days for 2 people budget 50000"
    result = compile_query("hunzaa 3 dayz 2 bnde 50k budjet",lambda *_: clean)
    assert result["ok"] and result["gemini_used"] and result["normalized_query"] == clean
    assert result["raw_attempt"]["failed_phase"] == "syntax"
    assert result["plans"][0]["cost"]["total"] == 36200

def test_invalid_normalization():
    result = compile_query("hello how are you",lambda *_: "INVALID_QUERY")
    assert not result["ok"] and not result["plans"] and "request" in result["message"]

def test_bad_normalization_stops():
    result = compile_query("dayz",lambda *_: "dayz")
    assert result["failed_phase"] == "syntax" and result["normalized_query"] == "dayz"

def test_api_timeout():
    def timeout(*_):
        raise TimeoutError()
    assert "unavailable" in compile_query("dayz",timeout)["message"]

def test_keyless(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY",raising=False)
    result = compile_query("hunzaa 3 dayz")
    assert not result["gemini_used"] and "GEMINI_API_KEY" in result["message"]
