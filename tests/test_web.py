"""Exercise the same Flask endpoints as the browser."""
import pytest
from app import app

def test_home():
    response = app.test_client().get("/")
    assert response.status_code == 200 and b"Compiler view" in response.data

@pytest.mark.parametrize("body,status", [({"query":"Hunza 4 days 2 people 60k"},200),
    ({"query":"Skardu 5 days budget 5000"},422), ({"query":12},400), ({},400)])
def test_compile_endpoint(body,status):
    response = app.test_client().post("/api/compile", json=body)
    assert response.status_code == status
    assert response.json["ok"] == (status == 200)

def test_sdk_normalizer_configuration(monkeypatch):
    """Build a real SDK client and intercept generation before any network request."""
    from google.genai import models, types
    from llm.gemini_normalizer import normalize

    sent = {}
    def reply(self, **kwargs):
        sent.update(kwargs)
        return types.GenerateContentResponse(candidates=[types.Candidate(
            content=types.Content(parts=[types.Part(text="plan trip to Hunza")]))])

    monkeypatch.setenv("GEMINI_API_KEY", "unit-test")
    monkeypatch.setenv("GEMINI_MODEL", "test-model")
    monkeypatch.setattr(models.Models, "generate_content", reply)
    assert normalize("hunza jana hai", ["Hunza", "Kaghan"]) == "plan trip to Hunza"
    assert sent["model"] == "test-model" and sent["contents"] == "hunza jana hai"
    assert "Hunza, Kaghan" in sent["config"].system_instruction
