# app/services/process_ai_insight.py

import json
import os
from openai import OpenAI

from app.database.models.diff import Diff
from app.database.models.user import User
from app.database.models.data_source import DataSource
from app.database.session import get_session
from app.database.repositories.ai_insight_repo import AIInsightRepository
from app.services.prompts.ai_insight_prompt import AI_INSIGHT_SYSTEM_PROMPT
from app.services.signal_engine import generate_signal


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

MAX_SECTION_LENGTH = 500
MAX_TOTAL_DIFF_CHARS = 1200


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


def build_minimal_diff_summary(diff_data: dict) -> str:
    sections = []
    total_length = 0

    def add_block(label, content):
        nonlocal total_length
        if not content:
            return
        block = f"{label}:\n{content[:400]}\n"
        if total_length + len(block) <= MAX_TOTAL_DIFF_CHARS:
            sections.append(block)
            total_length += len(block)

    for m in diff_data.get("modified", [])[:1]:
        combined = f"Before: {m.get('before','')}\nAfter: {m.get('after','')}"
        add_block("MODIFIED", combined)

    for a in diff_data.get("added", [])[:1]:
        add_block("ADDED", a)

    for r in diff_data.get("removed", [])[:1]:
        add_block("REMOVED", r)

    return "\n".join(sections)


def generate_local_insight(diff_data: dict) -> dict:
    # fallback when AI fails
    if diff_data.get("pricing_changes"):
        category = "pricing"
    elif diff_data.get("feature_changes"):
        category = "features"
    elif diff_data.get("messaging_shifts"):
        category = "messaging"
    else:
        category = "other"

    return {
        "summary": "Automated rule-based insight generated due to AI credit limit.",
        "category": category,
        "change_type": "modified",
        "impact_level": "medium",
        "urgency_score": 3,
        "strategic_implication": "Review competitor change and assess strategic alignment.",
        "confidence": 0.6,
    }


def process_ai_insight(diff_id: int, diff_data: dict) -> dict:
    if not diff_data:
        return {"status": "no_diff_data"}

    safe_diff = build_minimal_diff_summary(diff_data)

    client = OpenAI(
        api_key=os.getenv("OPENROUTER_API_KEY"),
        base_url="https://openrouter.ai/api/v1",
        default_headers={
            "HTTP-Referer": "http://localhost",
            "X-Title": "SignalWatch AI",
        },
    )

    messages = [
        {
            "role": "system",
            "content": AI_INSIGHT_SYSTEM_PROMPT[:1200],
        },
        {
            "role": "user",
            "content": f"Website change detected:\n{safe_diff}\n\nReturn JSON only.",
        },
    ]

    try:
        response = client.chat.completions.create(
            model="openai/gpt-4o-mini",
            messages=messages,
            temperature=0.2,
            max_tokens=60,
        )

        raw_output = response.choices[0].message.content
        parsed = json.loads(raw_output)
        validated = validate_ai_output(parsed)

    except Exception as e:
        print("OpenRouter failed, using local fallback:", str(e))
        validated = generate_local_insight(diff_data)
        raw_output = json.dumps(validated)

    db = get_session()

    try:
        diff = db.query(Diff).filter(Diff.id == diff_id).first()
        data_source = (
            db.query(DataSource).filter(DataSource.id == diff.data_source_id).first()
        )
        org = data_source.project.organization
        insight = AIInsightRepository.create(
            db=db,
            diff_id=diff_id,
            org_id=org.id,
            summary=validated["summary"],
            category=validated["category"],
            change_type=validated["change_type"],
            impact_level=validated["impact_level"],
            urgency_score=int(validated["urgency_score"]),
            strategic_implication=validated["strategic_implication"],
            confidence=float(validated["confidence"]),
            raw_ai_output=raw_output,
        )

        if not diff:
            return {"status": "insight_created_no_diff"}

        if not data_source or not data_source.project:
            return {"status": "insight_created_no_project"}

        if not org:
            return {"status": "insight_created_no_org"}

        generate_signal(
            db=db,
            insight=insight,
            page_url=data_source.url,
            org_id=org.id,
        )

        return {"status": "ai_insight_created"}

    finally:
        db.close()
