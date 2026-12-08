# Northern Pakistan Trip Planner Compiler

Northbound is a Flask web application for a Compiler Construction viva. A controlled natural-language query compiles to an arithmetic program. A small virtual machine executes that program against a local catalog of 14 destinations and 56 illustrative hotels. The Planning desk presents affordable stays and lets you inspect the computation behind each recommendation.

## Run locally

Use Python 3.10 or later. In PowerShell, from the project workspace:

```powershell
cd trip_compiler
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe app.py
```

Open http://127.0.0.1:5000. The local compiler works without credentials. To enable language normalization, add your key as `GEMINI_API_KEY` in `.env`, select an available model with `GEMINI_MODEL`, and restart Flask. The default is `gemini-3.5-flash-lite`. Only a recoverable language error sends the original query to Google. The request timeout is ten seconds per attempt with at most one retry. Never commit a populated environment file.

With an active environment, the equivalent commands are `pip install -r requirements.txt` and `python app.py`. Run `python -m pytest -q` in this directory for the tests. Run `python scripts/download_placeholder_images.py` to retrieve missing illustrative hotel photos. The UI supplies a gradient if a file is unavailable.

## Queries to try

- `I have 20000 budget, recommend me a trip` searches the entire catalog.
- `Hunza 4 days 2 people 60k` restricts the search to Hunza.
- `naran kaghan cheap hotel 3 days budget 25000` compares cheap stays in either place.
- `Naran cheap hotel` uses the displayed PKR 30,000 demo budget.
- `hunzaa 3 dayz 2 bnde 50k budjet` exercises optional normalization.
- `hello how are you` produces a language diagnostic.
- `Skardu 5 days budget 5000` reports the required minimum of PKR 36,250.

## Grammar (BNF)

The parser skips PREPOSITION and FILLER tokens, including harmless punctuation. They remain visible in the token table. K is the “k” lexeme of BUDGET_KW. BUDGET_KW_EXCEPT_K denotes budget, rs, pkr or rupees. A suffixed number such as 60k scans as NUMBER followed by K. Destination lists and suffix markers consume the longest applicable match. A bare number requires a budget marker or a days/people unit.

```bnf
<query>       ::= <clause> <tail>
<tail>        ::= <clause> <tail> | ε
<clause>      ::= <budget> | <duration> | <people> | <destinations> | CATEGORY | TRIP_VERB
<budget>      ::= <prefix> NUMBER <scale-opt> | NUMBER <suffix>
<prefix>      ::= BUDGET_KW_EXCEPT_K
<scale-opt>   ::= K | ε
<suffix>      ::= BUDGET_KW_EXCEPT_K | K <marker-opt>
<marker-opt>  ::= BUDGET_KW_EXCEPT_K | ε
<duration>    ::= NUMBER DAYS_UNIT
<people>      ::= NUMBER PEOPLE_UNIT
<destinations>::= DESTINATION <more-places>
<more-places> ::= DESTINATION <more-places> | ε
```

## How this maps to Compiler Construction theory

1. **Lexical analysis.** A cursor advances through the source, recognizing numbers, words and the longest matching destination alias. For `Hunza 4 days 2 people 60k`, it emits seven tokens. Each includes its original text, normalized value, zero-based offset and one-based line and column.
2. **Syntax analysis.** Recursive descent dispatches clauses by lookahead, then uses the unit following a number to select its production. `4 days` becomes a DurationNode. The AST retains source locations and the parser records successful matches.
3. **Semantic analysis.** The analyzer binds AST values to typed symbol-table entries with their origin. It enforces uniqueness, catalog membership, affordability, and the range 1–15 for both days and people. For a missing duration, the VM explores the full range. Defaults are one traveler, any hotel category, all destinations and a PKR 30,000 demo budget.
4. **Intermediate code.** The generator walks the bound AST and specializes a single-assignment arithmetic template. Hotel, food and transport rates remain runtime operands. For two people, the room calculation starts with `t1 = 2 + 1` and `rooms = t1 // 2`. The same quadruples can execute against many hotel rows.
5. **Optimization.** Forward propagation folds constant operations, simplifies identities and replaces repeated expressions with an earlier result. A backward liveness pass removes dead definitions while retaining the six observable outputs. Each rewrite has a before/after record. For the Hunza example the program shrinks from 12 instructions to 8.
6. **Execution and selection.** A register-based interpreter reads inputs and executes optimized quadruples. For every affordable candidate, it retains the hotel, duration and VM costs. Rank by longest stay, lowest total, highest rating, then stable hotel ID. Return up to three distinct hotels. The itinerary draws from each selected destination's attraction list.

### Cost model and scope

- Transport is a round trip from Islamabad per traveler. The gateway itself has zero intercity fare.
- Each modeled day includes a hotel night and a day of food. A room holds two people, rounded up. All costs are integer PKR.
- Each named place is an alternative destination. Multi-stop routing, seasonal closures, admission fees and booking availability are outside the model.
- Attraction suggestions cycle for longer stays. Verify access and conditions separately before travel.
- Hotel records, ratings and prices are fictional. Unsplash photographs illustrate the interface and hotels. Add catalog rows to the region files and restart the app to rebuild the in-memory index.

### Inspect a run

Submit a query, switch the Planning desk to **Compiler view**, then expand a phase. For normalized input you can also inspect the original attempt. To compare the extracted constraints with an itinerary, return to **Trip plans**. The category selector filters the current recommendations. Include a category in your query to rank all hotels in that category.

`POST /api/compile` accepts a JSON object such as `{"query":"Hunza 4 days 2 people 60k"}`. Successful compilation returns HTTP 200. Language and semantic diagnostics return 422 with the failed phase and all completed phase outputs. Invalid request envelopes return 400. No API key goes to the browser.
