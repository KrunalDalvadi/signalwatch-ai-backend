# app/services/process_ai_insight.py
import json
import os
from app.database.models.diff import Diff
from openai import OpenAI
from app.services.process_alert import send_email_alert
from app.services.signal_engine import generate_signal


from app.database.session import get_session
from app.database.repositories.ai_insight_repo import AIInsightRepository
from app.services.prompts.ai_insight_prompt import AI_INSIGHT_SYSTEM_PROMPT

ALLOWED_CATEGORIES = {
    "pricing",
    "features",
    "messaging",
    "integration",
    "policy",
    "other",
}
ALLOWED_CHANGE_TYPES = {"added", "removed", "modified"}
ALLOWED_IMPACT = {"low", "medium", "high"}


def validate_ai_output(data: dict) -> dict:
    required_fields = {
        "summary",
        "category",
        "change_type",
        "impact_level",
        "urgency_score",
        "strategic_implication",
        "confidence",
    }

    missing = required_fields - data.keys()
    if missing:
        raise ValueError(f"Missing fields in AI output: {missing}")

    if data["category"] not in ALLOWED_CATEGORIES:
        raise ValueError("Invalid category")

    if data["change_type"] not in ALLOWED_CHANGE_TYPES:
        raise ValueError("Invalid change_type")

    if data["impact_level"] not in ALLOWED_IMPACT:
        raise ValueError("Invalid impact_level")

    if not (1 <= int(data["urgency_score"]) <= 5):
        raise ValueError("Invalid urgency_score")

    if not (0.0 <= float(data["confidence"]) <= 1.0):
        raise ValueError("Invalid confidence")

    return data


def process_ai_insight(diff_id: int, diff_data: dict) -> dict:
    if not diff_data:
        return {"status": "no_diff_data"}
    client = OpenAI(
        api_key=os.getenv("OPENROUTER_API_KEY"),
        base_url="https://openrouter.ai/api/v1",
        default_headers={
            "HTTP-Referer": "http://localhost",
            "X-Title": "SignalWatch AI",
        },
    )

    messages = [
        {"role": "system", "content": AI_INSIGHT_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": f"Here is the detected website change diff:\n{json.dumps(diff_data, indent=2)}",
        },
    ]

    response = client.chat.completions.create(
        model="openai/gpt-4.1",
        messages=messages,
        temperature=0.2,
        max_tokens=500,
    )

    raw_output = response.choices[0].message.content

    try:
        parsed = json.loads(raw_output)
        validated = validate_ai_output(parsed)
    except Exception as e:
        raise RuntimeError(
            f"AI output validation failed: {e}\nRaw output:\n{raw_output}"
        )

    db = get_session()
    try:
        AIInsightRepository.create(
            db=db,
            diff_id=diff_id,
            summary=validated["summary"],
            category=validated["category"],
            change_type=validated["change_type"],
            impact_level=validated["impact_level"],
            urgency_score=int(validated["urgency_score"]),
            strategic_implication=validated["strategic_implication"],
            confidence=float(validated["confidence"]),
            raw_ai_output=raw_output,
        )
        send_email_alert(validated)
        return {"status": "ai_insight_created"}
    finally:
        db.close()


if __name__ == "__main__":
    db = get_session()
    diff = db.query(Diff).order_by(Diff.created_at.desc()).first()
    db.close()

    if not diff:
        print("ℹ️ No diff found — skipping AI insight generation")
    else:
        result = process_ai_insight(diff.id, diff.diff_data)
        print(result)
