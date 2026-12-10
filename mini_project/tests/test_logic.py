import json
import sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from logic import hour_to_slot, compute_best_slots, caption_features, validate_ideas, extract_json

def test_hour_slots():
    assert hour_to_slot(6).startswith("Morning")
    assert hour_to_slot(13).startswith("Afternoon")
    assert hour_to_slot(19).startswith("Evening")
    assert hour_to_slot(23).startswith("Night")

def test_caption_features():
    result = caption_features("Hello #AI #Build. What next?")
    assert result["characters"] > 0
    assert result["hashtags"] == 2
    assert result["has_question"] is True
    assert caption_features("✨🚀")["emoji_only_or_blank"] is True
    assert caption_features(" ")["emoji_only_or_blank"] is True

def test_compute_best_slots():
    df = pd.DataFrame({
        "day": ["Monday", "Monday", "Tuesday"],
        "time_slot": ["Morning", "Morning", "Evening"],
        "engagement": [10, 30, 50]
    })
    _, _, best_day, best_slot = compute_best_slots(df)
    assert best_day == "Tuesday"
    assert best_slot == "Evening"

def test_extract_json_fence():
    assert extract_json('```json\n{"ideas": []}\n```') == {"ideas": []}

def test_validate_ideas_accepts_exactly_five():
    slots = ["Morning", "Evening"]
    ideas = [{"platform":"Instagram","post_type":"Image","caption":f"New idea {i}","best_time":"Evening"} for i in range(5)]
    assert len(validate_ideas({"ideas": ideas}, slots, "Evening")) == 5

def test_validate_ideas_rejects_wrong_time():
    ideas = [{"platform":"Instagram","post_type":"Image","caption":f"New idea {i}","best_time":"Midnight"} for i in range(5)]
    try:
        validate_ideas({"ideas": ideas}, ["Morning", "Evening"], "Evening")
        assert False, "Expected invalid best_time to be rejected"
    except ValueError:
        pass

def test_sample_dataset_schema_and_row_count():
    df = pd.read_csv(ROOT / "data" / "social_posts.csv")
    expected = {"post_id","platform","post_type","posted_at","caption","likes","comments","shares"}
    assert len(df) >= 100
    assert expected.issubset(df.columns)
    assert df["post_id"].is_unique


def test_validate_ideas_rejects_non_best_allowed_slot():
    ideas = [{"platform":"Instagram","post_type":"Image","caption":f"New idea {i}","best_time":"Morning"} for i in range(5)]
    try:
        validate_ideas({"ideas": ideas}, ["Morning", "Evening"], "Evening")
        assert False, "Expected non-best slot to be rejected"
    except ValueError:
        pass
