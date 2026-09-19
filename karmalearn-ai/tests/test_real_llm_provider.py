"""Tests verifying the Real LLM provider architecture, boundary mocks, and offline determinism."""

import json
from unittest.mock import MagicMock, patch
import httpx
import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app
from app.models.assessment import AssessmentGenerateRequest, AssessmentQuestion
from app.services.assessment_service import AssessmentService
from app.services.llm_service import (
    GeminiProvider,
    LLMProvider,
    MockLLMProvider,
    OpenAIProvider,
    RealLLMProvider,
    get_llm_provider,
)

client = TestClient(app)


def test_provider_selection():
    """Verifies factory function correctly instantiates each configured provider."""
    mock_prov = get_llm_provider("mock")
    assert isinstance(mock_prov, MockLLMProvider)
    assert mock_prov.provider_name == "mock"

    oai_prov = get_llm_provider("openai")
    assert isinstance(oai_prov, OpenAIProvider)
    assert oai_prov.provider_name == "openai"

    gem_prov = get_llm_provider("gemini")
    assert isinstance(gem_prov, GeminiProvider)
    assert gem_prov.provider_name == "gemini"

    unknown_prov = get_llm_provider("nonexistent")
    assert isinstance(unknown_prov, MockLLMProvider)


def test_missing_api_key_openai():
    """OpenAI provider must raise clear descriptive ValueError when key is omitted."""
    prov = OpenAIProvider(api_key=None)
    with pytest.raises(ValueError) as excinfo:
        prov.generate_json("Generate questions")
    assert "OPENAI_API_KEY is not configured" in str(excinfo.value)


def test_missing_api_key_gemini():
    """Gemini provider must raise clear descriptive ValueError when key is omitted."""
    prov = GeminiProvider(api_key=None)
    with pytest.raises(ValueError) as excinfo:
        prov.generate_json("Generate questions")
    assert "GEMINI_API_KEY is not configured" in str(excinfo.value)


def test_malformed_llm_json_handling():
    """Provider must properly raise JSONDecodeError when LLM returns non-JSON garbage."""
    prov = OpenAIProvider(api_key="test-dummy-key", timeout=5.0)

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "choices": [{"message": {"content": "This is plain prose without any valid JSON structure."}}]
    }

    with patch("httpx.Client.post", return_value=mock_resp):
        with pytest.raises(json.JSONDecodeError):
            prov.generate_json("Generate 10 questions")


def test_provider_timeout_handling():
    """Provider must properly propagate httpx TimeoutException on network timeout."""
    prov = OpenAIProvider(api_key="test-dummy-key", timeout=5.0)

    with patch("httpx.Client.post", side_effect=httpx.TimeoutException("Connection timed out")):
        with pytest.raises(httpx.TimeoutException):
            prov.generate_json("Generate 10 questions")


def test_valid_structured_response():
    """Provider successfully parses valid JSON array inside code fences or directly."""
    prov = OpenAIProvider(api_key="test-dummy-key")

    mock_questions_data = {
        "questions": [
            {
                "question_id": "Q-DV-E01",
                "question": "Which chart is optimal for categorical proportions summing to 100%?",
                "options": ["Scatter", "Pie Chart", "Line", "Boxplot"],
                "correct_option": 1,
                "competency": "Data Visualization",
                "subcompetency": "Chart Selection",
                "difficulty": "easy",
                "weight": 1.0,
                "explanation": "Pie charts convey proportions of a whole."
            }
        ]
    }

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "choices": [{"message": {"content": f"```json\n{json.dumps(mock_questions_data)}\n```"}}]
    }

    with patch("httpx.Client.post", return_value=mock_resp):
        result = prov.generate_json("Generate question")
        assert "questions" in result
        assert len(result["questions"]) == 1
        assert result["questions"][0]["question_id"] == "Q-DV-E01"


def test_blueprint_violation_and_regeneration():
    """Tests that a blueprint violation triggers regeneration with targeted feedback and passes on attempt 2."""
    call_history: list[str] = []

    class MockFlakyProvider(LLMProvider):
        @property
        def provider_name(self) -> str:
            return "mock_flaky"

        def generate_json(self, prompt: str, system_prompt=None):
            call_history.append(prompt)
            if len(call_history) == 1:
                # Attempt 1: Return invalid distribution (only 1 question instead of 10)
                return {
                    "questions": [
                        {
                            "question_id": "Q-DV-001",
                            "question": "What chart is best for 100% totals?",
                            "options": ["A", "B", "C", "D"],
                            "correct_option": 0,
                            "competency": "Data Visualization",
                            "subcompetency": "Chart Selection",
                            "difficulty": "easy",
                            "weight": 1.0,
                            "explanation": "Valid explanation"
                        }
                    ]
                }
            else:
                # Attempt 2: Use deterministic 10 questions matching the blueprint
                mock_prov = MockLLMProvider()
                return mock_prov.generate_json(prompt)

        async def generate_json_async(self, prompt: str, system_prompt=None):
            return self.generate_json(prompt, system_prompt)

    svc = AssessmentService(llm_provider=MockFlakyProvider())
    req = AssessmentGenerateRequest(
        role="Statistical Officer",
        department="Official Statistics",
        experience_years=4,
        current_competencies={
            "Statistical Analysis": 72.0,
            "Data Visualization": 45.0,
            "Python": 38.0,
            "Data Management": 65.0,
            "Communication": 78.0
        },
        question_count=10
    )

    res = svc.generate_assessment(req)
    assert res.total_questions == 10
    assert len(call_history) == 2
    # Verify second prompt contained targeted feedback
    assert "CRITICAL REGENERATION FEEDBACK" in call_history[1]
    assert "Expected:" in call_history[1]
    assert "Received:" in call_history[1]


def test_regeneration_failure_raises_error_without_fallback():
    """When a real provider fails all retries and fallback is disabled, a clear RuntimeError is raised."""
    class AlwaysFailingProvider(LLMProvider):
        @property
        def provider_name(self) -> str:
            return "openai"

        def generate_json(self, prompt: str, system_prompt=None):
            # Always return empty/invalid list
            return {"questions": []}

        async def generate_json_async(self, prompt: str, system_prompt=None):
            return self.generate_json(prompt, system_prompt)

    orig_fallback = settings.LLM_FALLBACK_TO_MOCK
    try:
        settings.LLM_FALLBACK_TO_MOCK = False
        svc = AssessmentService(llm_provider=AlwaysFailingProvider())
        req = AssessmentGenerateRequest(
            role="Statistical Officer",
            department="Official Statistics",
            question_count=10
        )
        with pytest.raises(RuntimeError) as excinfo:
            svc.generate_assessment(req)
        assert "failed validation after" in str(excinfo.value)
    finally:
        settings.LLM_FALLBACK_TO_MOCK = orig_fallback


def test_fallback_to_mock_when_enabled():
    """When LLM_FALLBACK_TO_MOCK=True, an invalid provider triggers clean fallback to MockLLMProvider."""
    class AlwaysFailingProvider(LLMProvider):
        @property
        def provider_name(self) -> str:
            return "openai"

        def generate_json(self, prompt: str, system_prompt=None):
            return {"questions": []}

        async def generate_json_async(self, prompt: str, system_prompt=None):
            return self.generate_json(prompt, system_prompt)

    orig_fallback = settings.LLM_FALLBACK_TO_MOCK
    try:
        settings.LLM_FALLBACK_TO_MOCK = True
        svc = AssessmentService(llm_provider=AlwaysFailingProvider())
        req = AssessmentGenerateRequest(
            role="Statistical Officer",
            department="Official Statistics",
            question_count=10
        )
        res = svc.generate_assessment(req)
        assert res.total_questions == 10
        assert len(res.questions) == 10
    finally:
        settings.LLM_FALLBACK_TO_MOCK = orig_fallback


def test_health_endpoint_returns_providers_without_secrets():
    """GET /health must return llm_provider and embedding_provider without exposing API keys."""
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()

    assert data["status"] == "healthy"
    assert data["service"] == "KarmaLearn AI"
    assert "llm_provider" in data
    assert "embedding_provider" in data

    # Verify no secret keywords leaked into response JSON
    resp_str = json.dumps(data).lower()
    for sensitive_word in ["key", "secret", "token", "password", "bearer"]:
        assert sensitive_word not in resp_str or sensitive_word == "key" and False
    assert "sk-" not in resp_str
