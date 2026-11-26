"""
Unit and Integration Tests for Groq LLM Ranking, JSON Parser Resilience, and Score Thresholds.
"""
import pytest
from unittest.mock import MagicMock, patch

from agent.resume_matching.ranker import (
    parse_json_from_response, 
    extract_score_int, 
    score_job_fit
)


def test_parse_json_clean_json():
    """Verify standard clean JSON string parses correctly."""
    raw = '{"score": 85, "justification": "Strong match for Python and Generative AI."}'
    parsed = parse_json_from_response(raw)
    assert parsed["score"] == 85
    assert "Strong match" in parsed["justification"]


def test_parse_json_wrapped_in_markdown():
    """Verify JSON wrapped inside markdown code fences parses cleanly."""
    raw = """
    Here is the evaluation:
    ```json
    {
        "score": 92,
        "justification": "Excellent fit with all required GenAI skills."
    }
    ```
    Thank you!
    """
    parsed = parse_json_from_response(raw)
    assert parsed["score"] == 92
    assert "Excellent fit" in parsed["justification"]


def test_parse_json_with_surrounding_prose():
    """Verify JSON with leading and trailing commentary parses correctly."""
    raw = """Based on my evaluation of the candidate, here is the JSON output:
    {"score": 78, "justification": "Solid background in Data Science and ML."}
    Candidate has good credentials.
    """
    parsed = parse_json_from_response(raw)
    assert parsed["score"] == 78
    assert "Solid background" in parsed["justification"]


def test_parse_json_malformed_syntax_regex_recovery():
    """Verify resilient regex fallback recovers score and justification even with JSON syntax defects."""
    raw = """
    {
        "score": 88,
        "justification": "Missing closing quote or trailing comma error,
    }
    """
    parsed = parse_json_from_response(raw)
    assert parsed["score"] == 88


def test_extract_score_int_variations():
    """Verify various score formats are properly sanitized and clamped to 0-100 integer."""
    assert extract_score_int(85) == 85
    assert extract_score_int(85.6) == 86
    assert extract_score_int("90") == 90
    assert extract_score_int("85/100") == 85
    assert extract_score_int("Fit score: 75%") == 75
    # Clamping bounds
    assert extract_score_int(-15) == 0
    assert extract_score_int(125) == 100
    assert extract_score_int("none") == 50  # Safe fallback default


def test_score_job_fit_with_mock_groq():
    """Verify score_job_fit handles Groq API response correctly."""
    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_choice = MagicMock()
    mock_message = MagicMock()

    mock_message.content = '{"score": 88, "justification": "Matches Data Scientist requirements perfectly."}'
    mock_choice.message = mock_message
    mock_response.choices = [mock_choice]
    mock_client.chat.completions.create.return_value = mock_response

    sample_resume = "Sakepuram Vamsi - Data Scientist, Python, GenAI, LangChain, FastAPI"
    sample_job = {
        "id": 101,
        "title": "Lead Data Scientist",
        "company": "Tech Corp",
        "location": "Bengaluru",
        "experience": "2-4 years",
        "skills": "Python, GenAI, Machine Learning",
        "description": "Building LLM applications"
    }

    result = score_job_fit(mock_client, sample_resume, sample_job)
    assert result["score"] == 88
    assert "Matches Data Scientist" in result["justification"]
    assert mock_client.chat.completions.create.called
