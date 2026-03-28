# app/services/process_diff.py

import json
import re
import hashlib
import time
from typing import Dict, List
from difflib import SequenceMatcher

from app.database.session import get_session
from app.database.repositories.diff_repo import DiffRepository
from app.services.process_ai_insight import (
    process_ai_insight,
)


def split_into_sections(text: str) -> List[str]:
    text = re.sub(r"\r\n", "\n", text)
    return [s.strip() for s in text.split("\n\n") if s.strip()]


def hash_section(section: str) -> str:
    return hashlib.sha256(section.encode("utf-8")).hexdigest()


def index_sections(sections: List[str]) -> Dict[str, str]:
    return {hash_section(sec): sec for sec in sections}


def diff_sections(old_sections: List[str], new_sections: List[str]) -> dict:
    old_index = index_sections(old_sections)
    new_index = index_sections(new_sections)

    old_hashes = set(old_index.keys())
    new_hashes = set(new_index.keys())

    return {
        "added": [new_index[h] for h in new_hashes - old_hashes],
        "removed": [old_index[h] for h in old_hashes - new_hashes],
    }


def similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, a, b).ratio()


def detect_modified(removed: List[str], added: List[str], threshold: float = 0.55):
    modified = []
    used_added = set()

    for r in removed:
        for a in added:
            if a in used_added:
                continue
            if similarity(r, a) >= threshold:
                modified.append(
                    {
                        "section": r[:120],
                        "before": r,
                        "after": a,
                        "similarity_score": round(similarity(r, a), 3),
                    }
                )
                used_added.add(a)
                break

    remaining_removed = [r for r in removed if r not in [m["before"] for m in modified]]
    remaining_added = [a for a in added if a not in used_added]

    return modified, remaining_added, remaining_removed


CURRENCY_PATTERN = r"(₹|\$|€|£)\s?\d+(?:[.,]\d+)?"
PERCENT_PATTERN = r"\d+(?:\.\d+)?\s?%"

FEATURE_KEYWORDS = [
    "feature",
    "integration",
    "api",
    "dashboard",
    "billing",
    "subscription",
    "checkout",
    "analytics",
    "automation",
    "ai",
    "security",
    "platform",
    "reporting",
]


def detect_pricing_changes(diff: dict):
    pricing_changes = []
    blocks = (
        diff["added"]
        + diff["removed"]
        + [m["before"] + m["after"] for m in diff["modified"]]
    )

    for block in blocks:
        if re.search(CURRENCY_PATTERN, block) or re.search(PERCENT_PATTERN, block):
            pricing_changes.append(block[:300])

    return pricing_changes


def detect_feature_changes(diff: dict):
    detected = []

    for block in diff["added"] + diff["removed"]:
        text = block.lower()
        if any(keyword in text for keyword in FEATURE_KEYWORDS):
            detected.append(block[:300])

    for m in diff["modified"]:
        text = (m["before"] + m["after"]).lower()
        if any(keyword in text for keyword in FEATURE_KEYWORDS):
            detected.append(m["after"][:300])

    return detected


def detect_new_sections(diff: dict):
    return [block[:500] for block in diff["added"] if len(block) > 250]


def detect_messaging_shift(old_text: str, new_text: str):
    old_head = old_text[:1000]
    new_head = new_text[:1000]
    score = similarity(old_head, new_head)

    if score < 0.80:
        return {
            "similarity_score": round(score, 3),
            "message": "Significant messaging shift detected in top section",
        }
    return None


def calculate_significance(diff: dict):
    score = 0

    score += len(diff["pricing_changes"]) * 3
    score += len(diff["feature_changes"]) * 2
    score += len(diff["new_sections"]) * 2
    score += len(diff["modified"]) * 1

    if diff.get("messaging_shift"):
        score += 3

    return min(score, 10)


def compute_diff(old_text: str, new_text: str) -> dict:
    old_sections = split_into_sections(old_text)
    new_sections = split_into_sections(new_text)

    base_diff = diff_sections(old_sections, new_sections)

    modified, added, removed = detect_modified(
        base_diff["removed"],
        base_diff["added"],
    )

    structured_diff = {
        "added": added,
        "removed": removed,
        "modified": modified,
    }

    structured_diff["pricing_changes"] = detect_pricing_changes(structured_diff)
    structured_diff["feature_changes"] = detect_feature_changes(structured_diff)
    structured_diff["new_sections"] = detect_new_sections(structured_diff)
    structured_diff["messaging_shift"] = detect_messaging_shift(old_text, new_text)

    structured_diff["significance_score"] = calculate_significance(structured_diff)

    return structured_diff


def generate_local_ai_like_insight(diff_data: dict) -> dict:
    """
    Generate deterministic insight when external AI fails.
    Ensures the pipeline always produces an insight.
    """

    if diff_data.get("pricing_changes"):
        category = "pricing"
        summary = "Competitor pricing related content changed."
        implication = "Competitor may be adjusting pricing strategy."
    elif diff_data.get("feature_changes"):
        category = "features"
        summary = "Competitor feature related content changed."
        implication = "Possible product capability update."
    elif diff_data.get("messaging_shift"):
        category = "messaging"
        summary = "Competitor messaging appears to have changed."
        implication = "Possible repositioning or marketing change."
    elif diff_data.get("added"):
        category = "features"
        summary = "New section added on competitor page."
        implication = "Competitor may be introducing new capabilities."
    elif diff_data.get("removed"):
        category = "other"
        summary = "Content removed from competitor page."
        implication = "Competitor may be discontinuing messaging or features."
    else:
        category = "other"
        summary = "Minor competitor website change detected."
        implication = "Monitor competitor activity for future updates."

    return {
        "summary": summary,
        "category": category,
        "change_type": "modified",
        "impact_level": "medium",
        "urgency_score": 3,
        "strategic_implication": implication,
        "confidence": 0.7,
    }


def process_and_store_diff(old_snapshot, new_snapshot) -> dict:
    start = time.time()

    diff = compute_diff(
        old_snapshot.content,
        new_snapshot.content,
    )
    print(
        "🔍 Diff summary:",
        {
            "added": len(diff.get("added", [])),
            "removed": len(diff.get("removed", [])),
            "modified": len(diff.get("modified", [])),
            "significance_score": diff.get("significance_score"),
        },
    )

    print("⏱ Diff computation time:", time.time() - start)

    if not diff["added"] and not diff["removed"] and not diff["modified"]:
        print("ℹ️ No meaningful diff detected")
        return {"status": "no_diff"}

    db = get_session()
    try:
        db_start = time.time()

        diff_record = DiffRepository.create(
            db=db,
            old_snapshot_id=old_snapshot.id,
            new_snapshot_id=new_snapshot.id,
            data_source_id=new_snapshot.data_source_id,
            diff_data=diff,
        )
        # return {"status": "diff_created", "diff_id": diff_record.id}

        print("⏱ DB store time:", time.time() - db_start)

    finally:
        db.close()

    try:
        ai_result = process_ai_insight(
            diff_id=diff_record.id,
            diff_data=diff_record.diff_data,
        )
        print("🤖 AI Insight result:", ai_result)
    except Exception as e:
        print("⚠️ AI failed but system continues:", str(e))
        # print("⚠️ External AI failed. Using local insight generator:", str(e))

        # from app.database.repositories.ai_insight_repo import AIInsightRepository
        # from app.database.models.data_source import DataSource
        # from app.services.signal_engine import generate_signal

        # db = get_session()

        # try:
        #     data_source = (
        #         db.query(DataSource)
        #         .filter(DataSource.id == new_snapshot.data_source_id)
        #         .first()
        #     )

        #     org = data_source.project.organization

        #     validated = generate_local_ai_like_insight(diff_record.diff_data)

        #     insight = AIInsightRepository.create(
        #         db=db,
        #         diff_id=diff_record.id,
        #         org_id=org.id,
        #         summary=validated["summary"],
        #         category=validated["category"],
        #         change_type=validated["change_type"],
        #         impact_level=validated["impact_level"],
        #         urgency_score=int(validated["urgency_score"]),
        #         strategic_implication=validated["strategic_implication"],
        #         confidence=float(validated["confidence"]),
        #         raw_ai_output=json.dumps(validated),
        #     )

        #     generate_signal(
        #         db=db,
        #         insight=insight,
        #         page_url=data_source.url,
        #         org_id=org.id,
        #     )

        #     print("🤖 Local insight stored successfully")

        # finally:
        #     db.close()

    return {"status": "diff_created"}
