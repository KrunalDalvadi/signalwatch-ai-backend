# app/services/process_diff.py
import re
from typing import Dict, List
import hashlib
from app.database.session import get_session
from app.database.repositories.diff_repo import DiffRepository
from app.services.process_ai_insight import process_ai_insight


def split_into_sections(text: str) -> List[str]:
    """
    Splits text into logical sections using blank lines and heading cues.
    """

    text = re.sub(r"\r\n", "\n", text)

    raw_sections = [s.strip() for s in text.split("\n\n") if s.strip()]

    return raw_sections


def hash_section(section: str) -> str:
    return hashlib.sha256(section.encode("utf-8")).hexdigest()


def index_sections(sections: List[str]) -> Dict[str, str]:
    """
    Returns {hash: section_text}
    """
    return {hash_section(sec): sec for sec in sections}


def diff_sections(old_sections: List[str], new_sections: List[str]) -> dict:
    old_index = index_sections(old_sections)
    new_index = index_sections(new_sections)

    old_hashes = set(old_index.keys())
    new_hashes = set(new_index.keys())

    added_hashes = new_hashes - old_hashes
    removed_hashes = old_hashes - new_hashes
    common_hashes = old_hashes & new_hashes

    return {
        "added": [new_index[h] for h in added_hashes],
        "removed": [old_index[h] for h in removed_hashes],
        "common": [(old_index[h], new_index[h]) for h in common_hashes],
    }


def similarity(a: str, b: str) -> float:
    a_words = set(a.split())
    b_words = set(b.split())
    if not a_words or not b_words:
        return 0.0
    return len(a_words & b_words) / len(a_words | b_words)


def detect_modified(removed: List[str], added: List[str], threshold: float = 0.6):
    modified = []
    used_added = set()

    for r in removed:
        for a in added:
            if a in used_added:
                continue
            if similarity(r, a) >= threshold:
                modified.append(
                    {
                        "section": r.split("\n")[0][:80],
                        "before": r,
                        "after": a,
                    }
                )
                used_added.add(a)
                break

    remaining_removed = [r for r in removed if r not in [m["before"] for m in modified]]
    remaining_added = [a for a in added if a not in used_added]

    return modified, remaining_added, remaining_removed


def compute_diff(old_text: str, new_text: str) -> dict:
    old_sections = split_into_sections(old_text)
    new_sections = split_into_sections(new_text)

    base_diff = diff_sections(old_sections, new_sections)

    modified, added, removed = detect_modified(base_diff["removed"], base_diff["added"])

    return {
        "added": added,
        "removed": removed,
        "modified": modified,
    }


OLD = """
pricing
$49 per month

features
api access
team collaboration
"""

NEW = """
pricing
$59 per month

features
api access
team collaboration
usage based billing
"""


def process_and_store_diff(old_snapshot, new_snapshot) -> dict:
    diff = compute_diff(
        old_snapshot.content,
        new_snapshot.content,
    )

    print("🧠 DIFF COMPUTED:", diff)

    if not diff["added"] and not diff["removed"] and not diff["modified"]:
        print("ℹ️ No meaningful diff detected")
        return {"status": "no_diff"}

    db = get_session()
    try:
        diff_record = DiffRepository.create(
            db=db,
            old_snapshot_id=old_snapshot.id,
            new_snapshot_id=new_snapshot.id,
            data_source_id=new_snapshot.data_source_id,
            diff_data=diff,
        )

        print(f"✅ Diff stored with ID: {diff_record.id}")

        ai_result = process_ai_insight(
            diff_id=diff_record.id,
            diff_data=diff_record.diff_data,
        )

        print("🤖 AI Insight result:", ai_result)

        return {"status": "diff_and_ai_created"}

    finally:
        db.close()


if __name__ == "__main__":
    diff = compute_diff(OLD, NEW)
    print(diff)
