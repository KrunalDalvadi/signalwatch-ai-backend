# app/services/process_ai_insight.py

import json
import os
from openai import OpenAI

from app.database.models.diff import Diff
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


def truncate(text: str, limit: int = MAX_SECTION_LENGTH) -> str:
    if not text:
        return text
    return text[:limit]


def build_minimal_diff_summary(diff_data: dict) -> str:
    lines = []

    for m in diff_data.get("modified", [])[:2]:
        before = truncate(m.get("before", ""))
        after = truncate(m.get("after", ""))
        lines.append(f"MODIFIED:\nBefore: {before}\nAfter: {after}\n")

    for a in diff_data.get("added", [])[:2]:
        lines.append(f"ADDED:\n{truncate(a)}\n")

    for r in diff_data.get("removed", [])[:2]:
        lines.append(f"REMOVED:\n{truncate(r)}\n")

    return "\n".join(lines)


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
        {"role": "system", "content": AI_INSIGHT_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": f"Here is the detected website change diff:\n{safe_diff}",
        },
    ]

    response = client.chat.completions.create(
        model="openai/gpt-4.1",
        messages=messages,
        temperature=0.2,
        max_tokens=120,
    )

    raw_output = response.choices[0].message.content

    parsed = json.loads(raw_output)
    validated = validate_ai_output(parsed)

    db = get_session()

    try:
        # 1️⃣ Store AI Insight
        insight = AIInsightRepository.create(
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

        # 2️⃣ Get Diff → DataSource → Project → Org dynamically
        diff = db.query(Diff).get(diff_id)
        data_source = diff.new_snapshot.data_source
        project = data_source.project
        org = project.organization

        # 3️⃣ Generate Signal (org-scoped, rule-based)
        generate_signal(
            db=db,
            insight=insight,
            org_id=org.id,
            page_url=data_source.url,
            recipient_email=None,  # can wire later per-user
        )

        return {"status": "ai_insight_created"}

    finally:
        db.close()
