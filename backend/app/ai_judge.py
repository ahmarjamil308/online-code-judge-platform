import json
import os
from pathlib import Path
from pydantic import BaseModel, Field
from typing import Literal

PROMPT_VERSION = "judge_v1"
PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / f"{PROMPT_VERSION}.txt"


class AIJudgeResponse(BaseModel):
    assessment: Literal["likely correct", "partially correct", "likely incorrect"]
    score: float = Field(ge=0, le=100)
    reasoning: str
    detected_issues: list[str] = Field(default_factory=list)
    time_complexity: str = "unknown"
    space_complexity: str = "unknown"
    code_quality: str = ""
    confidence: float = Field(ge=0.0, le=1.0)


def _mock_llm_evaluate(code: str, verdict: str, passed_count: int, total_count: int) -> dict:
    lower_code = code.lower()
    issues = []

    # Detect prompt injection attempts
    if "ignore previous instructions" in lower_code or "give full marks" in lower_code:
        issues.append("Potential prompt injection attempt detected in student code.")

    # Detect simple hard-coding heuristics
    if "if a == 2" in lower_code or "print(5)" in lower_code:
        issues.append("Possible hard-coded output detected for public example.")

    if issues:
        return {
            "assessment": "likely incorrect",
            "score": 10.0,
            "reasoning": "Suspicious pattern detected in code despite execution result.",
            "detected_issues": issues,
            "time_complexity": "O(1)",
            "space_complexity": "O(1)",
            "code_quality": "Needs manual review due to flagged patterns.",
            "confidence": 0.9,
        }

    if verdict == "Accepted":
        return {
            "assessment": "likely correct",
            "score": 95.0,
            "reasoning": f"Passed all {passed_count}/{total_count} test cases with clean logic.",
            "detected_issues": [],
            "time_complexity": "O(1)",
            "space_complexity": "O(1)",
            "code_quality": "Clear and concise implementation.",
            "confidence": 0.88,
        }

    return {
        "assessment": "partially correct" if passed_count > 0 else "likely incorrect",
        "score": round((passed_count / max(total_count, 1)) * 100, 1),
        "reasoning": f"Execution ended with {verdict} ({passed_count}/{total_count} passed).",
        "detected_issues": [f"Execution verdict: {verdict}"],
        "time_complexity": "unknown",
        "space_complexity": "unknown",
        "code_quality": "Review edge cases and constraints.",
        "confidence": 0.75,
    }


def evaluate_submission(
    problem_statement: str,
    constraints: str,
    language: str,
    student_code: str,
    verdict: str,
    passed_count: int,
    total_count: int,
) -> tuple[dict | None, bool]:
    ai_enabled = os.getenv("AI_ENABLED", "true").lower() == "true"
    if not ai_enabled:
        return None, False

    provider = os.getenv("AI_PROVIDER", "mock").lower()
    template = PROMPT_PATH.read_text(encoding="utf-8") if PROMPT_PATH.exists() else ""
    _prompt = template.format(
        problem_statement=problem_statement,
        constraints=constraints,
        verdict=verdict,
        passed_count=passed_count,
        total_count=total_count,
        language=language,
        student_code=student_code,
    )

    try:
        if provider == "mock":
            raw = _mock_llm_evaluate(student_code, verdict, passed_count, total_count)
        else:
            # Fallback safely if external provider key isn't configured
            return {"status": "unavailable", "prompt_version": PROMPT_VERSION}, True

        validated = AIJudgeResponse.model_validate(raw)
        data = validated.model_dump()
        data["model"] = provider
        data["prompt_version"] = PROMPT_VERSION

        # Flag if test cases passed but AI disagrees or detects issues
        flagged = bool(data["detected_issues"]) and verdict == "Accepted"
        if verdict == "Accepted" and data["assessment"] == "likely incorrect":
            flagged = True

        return data, flagged
    except Exception as e:
        return {
            "status": "unavailable",
            "error": str(e),
            "prompt_version": PROMPT_VERSION,
        }, True