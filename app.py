"""Flask entry point for the Northern Pakistan Trip Planner Compiler."""
import os
from pathlib import Path
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request
from compiler.pipeline import compile_query

load_dotenv(Path(__file__).with_name(".env"))
app = Flask(__name__)

@app.get("/")
def home():
    return render_template("index.html", gemini_enabled=bool(os.getenv("GEMINI_API_KEY")))

@app.post("/api/compile")
def compile_trip():
    body = request.get_json(silent=True)
    if not isinstance(body, dict) or not isinstance(body.get("query"), str):
        return jsonify(ok=False, failed_phase="input", message="Send a JSON object with a text query."), 400
    result = compile_query(body["query"])
    return jsonify(result), 200 if result["ok"] else 422

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
