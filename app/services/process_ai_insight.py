import time as time_module
import json

from app.core.encryption import decrypt_value
from app.database.models.diff import Diff
from app.database.models.data_source import DataSource
from app.database.models.ai_insight import AIInsight
from app.database.session import SessionLocal
from app.database.repositories.ai_insight_repo import AIInsightRepository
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
    for field in required_fields:
        if field not in data:
            data[field] = ""

    data["category"] = str(data["category"]).lower()
    data["change_type"] = str(data["change_type"]).lower()
    data["impact_level"] = str(data["impact_level"]).lower()

    if data["category"] not in ALLOWED_CATEGORIES:
        data["category"] = "other"
    if data["change_type"] not in ALLOWED_CHANGE_TYPES:
        data["change_type"] = "modified"
    if data["impact_level"] not in ALLOWED_IMPACT:
        data["impact_level"] = "low"

    try:
        data["urgency_score"] = int(data["urgency_score"])
    except:
        data["urgency_score"] = 2

    try:
        data["confidence"] = float(data["confidence"])
    except:
        data["confidence"] = 0.6

    data["urgency_score"] = max(1, min(5, data["urgency_score"]))
    data["confidence"] = max(0.0, min(1.0, data["confidence"]))

    # Fix contradictions between impact_level and urgency_score
    if data["impact_level"] == "high" and data["urgency_score"] < 3:
        data["urgency_score"] = 4
    if data["impact_level"] == "medium" and data["urgency_score"] < 2:
        data["urgency_score"] = 2
    if data["impact_level"] == "low" and data["urgency_score"] > 3:
        data["urgency_score"] = 2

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
        combined = f"Before: {m.get('before', '')}\nAfter: {m.get('after', '')}"
        add_block("MODIFIED", combined)

    for a in diff_data.get("added", [])[:1]:
        add_block("ADDED", a)

    for r in diff_data.get("removed", [])[:1]:
        add_block("REMOVED", r)

    return "\n".join(sections)


def build_ai_context(diff_data: dict) -> str:
    signals = []

    if diff_data.get("pricing_changes"):
        signals.append(
            f"Pricing related changes detected: {len(diff_data['pricing_changes'])}"
        )
    if diff_data.get("feature_changes"):
        signals.append(
            f"Feature related changes detected: {len(diff_data['feature_changes'])}"
        )
    if diff_data.get("new_sections"):
        signals.append(f"New page sections added: {len(diff_data['new_sections'])}")
    if diff_data.get("messaging_shift"):
        signals.append("Top page messaging changed significantly")

    signals.append(f"Total modified sections: {len(diff_data.get('modified', []))}")
    signals.append(f"Significance score: {diff_data.get('significance_score', 0)}/10")

    return "\n".join(signals)


def call_ai(messages, api_key, retries=3):
    if api_key.startswith("gsk_"):
        # Groq path - reliable, free, fast, small model to save tokens
        from openai import OpenAI as GroqClient

        client = GroqClient(api_key=api_key, base_url="https://api.groq.com/openai/v1")

        for attempt in range(retries):
            try:
                response = client.chat.completions.create(
                    model="llama-3.1-8b-instant",
                    messages=messages,
                    temperature=0.2,
                    max_tokens=400,
                    response_format={"type": "json_object"},
                )
                raw = response.choices[0].message.content
                if not raw or not raw.strip():
                    print(f"Groq attempt {attempt + 1}: empty response")
                    continue
                parsed = json.loads(raw)
                print("✅ AI success with Groq")
                return parsed, raw
            except Exception as e:
                print(f"Groq attempt {attempt + 1} failed: {e}")
                time_module.sleep(2)

    elif api_key.startswith("AIza"):
        # Gemini path
        import google.genai as genai

        client = genai.Client(api_key=api_key)
        system_prompt = next(
            (m["content"] for m in messages if m["role"] == "system"), ""
        )
        user_prompt = next((m["content"] for m in messages if m["role"] == "user"), "")
        full_prompt = f"{system_prompt}\n\n{user_prompt}"

        for attempt in range(retries):
            try:
                response = client.models.generate_content(
                    model="gemini-2.0-flash",
                    contents=full_prompt,
                    config=genai.types.GenerateContentConfig(
                        response_mime_type="application/json",
                        max_output_tokens=400,
                        temperature=0.2,
                    ),
                )
                raw = response.text
                if not raw or not raw.strip():
                    continue
                parsed = json.loads(raw)
                print("✅ AI success with Gemini")
                return parsed, raw
            except Exception as e:
                print(f"Gemini attempt {attempt + 1} failed: {e}")
                time_module.sleep(2)

    else:
        # OpenRouter path
        from openai import OpenAI

        client = OpenAI(api_key=api_key, base_url="https://openrouter.ai/api/v1")

        for attempt in range(retries):
            try:
                response = client.chat.completions.create(
                    model="meta-llama/llama-3.3-70b-instruct:free",
                    messages=messages,
                    temperature=0.2,
                    max_tokens=400,
                    response_format={"type": "json_object"},
                    extra_headers={
                        "HTTP-Referer": "http://localhost:5173",
                        "X-Title": "SignalWatch AI",
                    },
                )
                raw = response.choices[0].message.content
                if not raw or not raw.strip():
                    continue
                parsed = json.loads(raw)
                print("✅ AI success with OpenRouter")
                return parsed, raw
            except Exception as e:
                print(f"OpenRouter attempt {attempt + 1} failed: {e}")
                time_module.sleep(2)

    raise Exception("AI failed after all retries")


def process_ai_insight(diff_id: int, diff_data: dict):
    if not diff_data:
        return {"status": "no_diff_data"}

    safe_diff = build_minimal_diff_summary(diff_data)
    if not safe_diff.strip():
        print("[AI SKIPPED] Nothing meaningful to analyze in diff")
        return {"status": "empty_diff"}

    # Skip trivial changes — significance must be at least 2 to save API credits
    significance = diff_data.get("significance_score", 0)
    if significance < 2:
        print(f"ℹ️ Significance score too low ({significance}) — skipping AI")
        return {"status": "low_significance"}

    db = SessionLocal()

    try:
        diff = db.query(Diff).filter(Diff.id == diff_id).first()
        if not diff:
            return {"status": "diff_not_found"}

        # Dedup — skip if insight already exists for this diff (prevents duplicate calls)
        existing = db.query(AIInsight).filter(AIInsight.diff_id == diff_id).first()
        if existing:
            print(f"[AI SKIPPED] Insight already exists for diff {diff_id}")
            return {"status": "already_processed"}

        data_source = (
            db.query(DataSource).filter(DataSource.id == diff.data_source_id).first()
        )
        if not data_source or not data_source.project:
            return {"status": "no_project"}

        org = data_source.project.organization
        if not org:
            return {"status": "no_org"}

        if not org.encrypted_api_key:
            print(f"[AI SKIPPED] Org {org.id} has no API key configured")
            return {"status": "no_api_key"}

        decrypted_key = decrypt_value(org.encrypted_api_key)
        print("Decrypted key prefix:", decrypted_key[:10])

        # Only fetch memory context for highly significant changes to save tokens
        if significance >= 4:
            recent_insights = (
                db.query(AIInsight)
                .filter(AIInsight.org_id == org.id)
                .order_by(AIInsight.created_at.desc())
                .limit(5)
                .all()
            )
            memory_context = (
                "\n".join(f"- {i.summary}" for i in recent_insights)
                if recent_insights
                else "No previous insights yet."
            )
            memory_section = (
                f"\nPrevious insights on this competitor:\n{memory_context}"
            )
        else:
            memory_section = ""

        context = build_ai_context(diff_data)

        messages = [
            {
                "role": "system",
                "content": """You are a competitive intelligence analyst for a B2B SaaS monitoring tool.
Analyze competitor website changes and return ONLY valid JSON with no extra text.

Rules:
- summary: Be SPECIFIC — name what exactly changed (e.g. "Stripe removed 'Request an invite' CTA from Payment Links page" not "page updated")
- category: pricing=price/plan changes, features=product capability changes, messaging=copy/positioning changes, integration=API/partner changes, policy=ToS/legal changes, other=everything else
- change_type: added=new content, removed=content deleted, modified=content changed
- impact_level: low=cosmetic only, medium=feature or messaging change, high=pricing or major product change
- urgency_score: 1=ignore, 2=monitor, 3=review this week, 4=review today, 5=act immediately
- strategic_implication: 1-2 sentences on what this means for competing products
- confidence: how confident you are in this analysis (0.0-1.0)

Return ONLY this JSON:
{
  "summary": "specific description of what changed",
  "category": "pricing|features|messaging|integration|policy|other",
  "change_type": "added|removed|modified",
  "impact_level": "low|medium|high",
  "urgency_score": 1,
  "strategic_implication": "what this means strategically",
  "confidence": 0.0
}""",
            },
            {
                "role": "user",
                "content": f"""Competitor page change detected.

Page URL: {data_source.url}
Change Signals: {context}

Diff Content:
{safe_diff[:300]}
{memory_section}

Analyze and return JSON only.""",
            },
        ]

        time_module.sleep(1)
        parsed, raw_output = call_ai(messages, decrypted_key)
        validated = validate_ai_output(parsed)

        print(
            f"📊 Insight: [{validated['impact_level'].upper()}] {validated['summary']}"
        )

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

        signal = generate_signal(
            db=db,
            insight=insight,
            page_url=data_source.url,
            org_id=org.id,
            competitor_id=data_source.project_id,
        )
        print(f"🚨 Signal generated: {signal}")

        return {"status": "ai_insight_created"}

    finally:
        db.close()
