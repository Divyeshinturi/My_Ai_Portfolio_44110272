"""Pure analysis and validation helpers for PostPulse.

This module intentionally has no Streamlit or Groq dependency so it can be unit-tested
independently from the user interface and external API.
"""
import json
import re
import pandas as pd

REQUIRED_COLUMNS = ["post_id", "platform", "post_type", "posted_at", "caption", "likes", "comments", "shares"]
ALLOWED_PLATFORMS = {"Instagram", "LinkedIn", "X"}
ALLOWED_TYPES = {"Image", "Video", "Carousel", "Text"}

def hour_to_slot(hour):
    hour = int(hour)
    if 5 <= hour < 11:
        return "Morning (05:00–10:59)"
    if 11 <= hour < 17:
        return "Afternoon (11:00–16:59)"
    if 17 <= hour < 22:
        return "Evening (17:00–21:59)"
    return "Night (22:00–04:59)"

def compute_best_slots(df):
    """Calculate the highest-average-engagement day and time slot using Pandas."""
    if df.empty:
        raise ValueError("Cannot calculate best posting slots from an empty dataset.")
    day_perf = (df.groupby("day", as_index=False)["engagement"].mean()
                  .sort_values("engagement", ascending=False))
    slot_perf = (df.groupby("time_slot", as_index=False)["engagement"].mean()
                   .sort_values("engagement", ascending=False))
    return day_perf, slot_perf, str(day_perf.iloc[0]["day"]), str(slot_perf.iloc[0]["time_slot"])

def caption_features(caption):
    text = str(caption or "")
    return {
        "characters": len(text),
        "words": len(re.findall(r"\b\w+\b", text)),
        "hashtags": len(re.findall(r"(?<!\w)#\w+", text)),
        "has_question": "?" in text,
        "emoji_only_or_blank": not bool(re.search(r"[A-Za-z0-9]", text))
    }

def build_top_caption_patterns(df):
    top = df.sort_values("engagement", ascending=False).head(10).copy()
    features = pd.DataFrame([caption_features(c) for c in top["caption"]])
    return top.reset_index(drop=True), features

def extract_json(text):
    """Parse JSON while tolerating a surrounding Markdown code fence."""
    cleaned = (text or "").strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.I)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    return json.loads(cleaned)

def validate_ideas(payload, allowed_slots, expected_best_slot):
    """Validate all model output before it is shown or offered for download."""
    ideas = payload.get("ideas") if isinstance(payload, dict) else payload
    if not isinstance(ideas, list) or len(ideas) != 5:
        raise ValueError("Groq must return exactly five ideas.")
    validated = []
    for idea in ideas:
        if not isinstance(idea, dict):
            raise ValueError("Each idea must be a JSON object.")
        required = {"platform", "post_type", "caption", "best_time"}
        if not required.issubset(idea):
            raise ValueError("An idea is missing one or more required fields.")
        if idea["platform"] not in ALLOWED_PLATFORMS:
            raise ValueError("An idea contains an unsupported platform.")
        if idea["post_type"] not in ALLOWED_TYPES:
            raise ValueError("An idea contains an unsupported post_type.")
        if not isinstance(idea["caption"], str) or not idea["caption"].strip():
            raise ValueError("An idea has an empty caption.")
        if idea["best_time"] not in allowed_slots or idea["best_time"] != expected_best_slot:
            raise ValueError("Every idea best_time must exactly match the best time slot computed by Pandas.")
        validated.append({k: idea[k] for k in ["platform", "post_type", "caption", "best_time"]})
    return validated
