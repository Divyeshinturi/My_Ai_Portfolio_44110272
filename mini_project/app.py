import json
import os
import re
from datetime import datetime
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

try:
    from groq import Groq
except ImportError:
    Groq = None

from logic import (
    REQUIRED_COLUMNS, ALLOWED_PLATFORMS, ALLOWED_TYPES,
    hour_to_slot, compute_best_slots, caption_features,
    build_top_caption_patterns, extract_json, validate_ideas
)

st.set_page_config(page_title="PostPulse | Social Media Analyzer", page_icon="📊", layout="wide")

MODEL_NAME = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

st.markdown("""
<style>
    .block-container {padding-top: 2rem; padding-bottom: 3rem; max-width: 1440px;}
    .hero {padding: 1.5rem 1.7rem; border-radius: 18px; background: linear-gradient(115deg,#152b4a,#315b85); color:white; margin-bottom:1rem;}
    .hero h1 {color:white; margin-bottom:.25rem;}
    .hero p {color:#e7eef7; margin:0;}
    .idea {border:1px solid rgba(120,140,160,.35); border-radius:14px; padding:1rem; height:100%;}
    .muted {color:#718096; font-size:.9rem;}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <h1>📊 PostPulse</h1>
  <p>Understand what resonates. Discover your next great post.</p>
</div>
""", unsafe_allow_html=True)

def load_and_validate(uploaded_file, use_sample):
    """Load CSV and enforce the assignment's schema and basic data quality."""
    if uploaded_file is not None:
        df = pd.read_csv(uploaded_file)
        source = uploaded_file.name
    elif use_sample:
        df = pd.read_csv(Path(__file__).resolve().parent / "data" / "social_posts.csv")
        source = "Built-in sample dataset"
    else:
        return None, "Upload a CSV or select the sample dataset."

    if df.empty:
        return None, "The CSV has no data rows."
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        return None, "Missing required columns: " + ", ".join(missing)
    if len(df) < 100:
        return None, f"The assignment requires at least 100 rows. This file has {len(df)}."
    df = df[REQUIRED_COLUMNS].copy()
    df["post_id"] = df["post_id"].astype(str).str.strip()
    if df["post_id"].eq("").any() or df["post_id"].duplicated().any():
        return None, "post_id values must be non-empty and unique."
    df["platform"] = df["platform"].astype(str).str.strip()
    df["post_type"] = df["post_type"].astype(str).str.strip()
    df["caption"] = df["caption"].fillna("").astype(str)
    for col in ["likes", "comments", "shares"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
        if df[col].isna().any() or (df[col] < 0).any():
            return None, f"{col} must contain non-negative numeric values."
    df["posted_at"] = pd.to_datetime(df["posted_at"], errors="coerce")
    if df["posted_at"].isna().any():
        return None, "Some posted_at values are not valid dates/times."
    if not set(df["platform"]).issubset(ALLOWED_PLATFORMS):
        return None, "platform must use Instagram, LinkedIn, or X."
    if not set(df["post_type"]).issubset(ALLOWED_TYPES):
        return None, "post_type must use Image, Video, Carousel, or Text."
    df["engagement"] = df["likes"] + df["comments"] + df["shares"]
    # This is a transparent count-based engagement score, not a reach-based rate.
    df["engagement_rate"] = (df["engagement"] / df["engagement"].replace(0, pd.NA) * 100).fillna(0)
    df["day"] = df["posted_at"].dt.day_name()
    df["hour"] = df["posted_at"].dt.hour
    df["time_slot"] = df["hour"].apply(hour_to_slot)
    return df, source

def generate_ideas_with_groq(df, top_posts, features, allowed_slots, best_day, best_slot, user_goal):
    """Ask Groq for five ideas; Python validates the response and posting time."""
    if Groq is None:
        raise RuntimeError("Groq SDK is not installed. Run: pip install -r requirements.txt")

    api_key = None
    try:
        api_key = st.secrets.get("GROQ_API_KEY")
    except Exception:
        pass
    api_key = api_key or os.getenv("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY is missing. Add it to .streamlit/secrets.toml or your environment.")

    client = Groq(api_key=api_key)
    examples = top_posts[["post_id", "platform", "post_type", "caption", "engagement"]].fillna("").to_dict("records")
    feature_summary = {
        "average_caption_characters": round(float(features["characters"].mean()), 1),
        "average_hashtags": round(float(features["hashtags"].mean()), 1),
        "top_posts_with_questions": int(features["has_question"].sum()),
        "top_posts_with_blank_or_emoji_only_caption": int(features["emoji_only_or_blank"].sum())
    }
    prompt = f"""
Create exactly five original social media post ideas inspired by the brand's observed style.
Do not copy any existing caption word-for-word. Use observed patterns, not unsupported claims.
User goal: {user_goal or "Improve meaningful engagement"}
Observed top-post examples (use only to infer style; do not copy): {json.dumps(examples, ensure_ascii=False)}
Computed caption pattern summary: {json.dumps(feature_summary)}
Pandas-computed best day: {best_day}
Pandas-computed best time slot: {best_slot}
Allowed best_time values: {json.dumps(allowed_slots)}
Every idea's best_time MUST exactly equal this Pandas-computed best time slot: {best_slot}.
Return valid JSON only, in this exact shape:
{{"ideas":[{{"platform":"Instagram","post_type":"Image","caption":"...","best_time":"{best_slot}"}}]}}
The ideas array must contain exactly five objects. Each object must have only these required fields:
platform (Instagram, LinkedIn, or X), post_type (Image, Video, Carousel, or Text),
caption (non-empty string), best_time (the exact best time slot above).
"""
    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {
                "role": "system",
                "content": "You are a careful social media strategist. Follow the requested JSON format exactly. Never invent analytics; use only the supplied summary."
            },
            {"role": "user", "content": prompt}
        ],
        temperature=0.7,
        response_format={"type": "json_object"},
        max_completion_tokens=1800
    )
    content = response.choices[0].message.content or ""
    return validate_ideas(extract_json(content), allowed_slots, best_slot)

def main():
    with st.sidebar:
        st.header("⚙️ Workspace")
        st.caption("Upload your post history or explore the included synthetic dataset.")
        uploaded = st.file_uploader("Upload social_posts.csv", type=["csv"])
        use_sample = st.checkbox("Use built-in sample dataset (120 posts)", value=uploaded is None)
        user_goal = st.text_area("What do you want your next posts to achieve?", placeholder="Example: increase saves and meaningful comments")
        st.divider()
        st.markdown("**AI provider:** Groq API")
        st.caption(f"Model setting: `{MODEL_NAME}`")
        st.caption("Add GROQ_API_KEY in Streamlit Secrets or your environment. Never commit the key.")

    df, result = load_and_validate(uploaded, use_sample)
    if df is None:
        st.warning(result)
        st.markdown("Required columns: `" + "`, `".join(REQUIRED_COLUMNS) + "`")
        st.stop()
    st.caption(f"Data source: {result} · {len(df):,} posts analyzed")
    day_perf, slot_perf, best_day, best_slot = compute_best_slots(df)

    # Filters affect analysis consistently; raw dataset remains unchanged.
    c1, c2, c3 = st.columns(3)
    with c1:
        platform_filter = st.multiselect("Platform", sorted(df["platform"].unique()), default=sorted(df["platform"].unique()))
    with c2:
        type_filter = st.multiselect("Post type", sorted(df["post_type"].unique()), default=sorted(df["post_type"].unique()))
    with c3:
        date_range = st.date_input("Date range", value=(df["posted_at"].min().date(), df["posted_at"].max().date()))

    filtered = df[df["platform"].isin(platform_filter) & df["post_type"].isin(type_filter)].copy()
    if isinstance(date_range, tuple) and len(date_range) == 2:
        filtered = filtered[filtered["posted_at"].dt.date.between(date_range[0], date_range[1])]
    if filtered.empty:
        st.warning("No posts match these filters. Change one or more filters.")
        st.stop()
    day_perf, slot_perf, best_day, best_slot = compute_best_slots(filtered)

    st.subheader("Performance at a glance")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Posts analyzed", f"{len(filtered):,}")
    m2.metric("Total engagements", f"{int(filtered['engagement'].sum()):,}")
    m3.metric("Average engagements / post", f"{filtered['engagement'].mean():,.1f}")
    m4.metric("Top post type", str(filtered.groupby("post_type")["engagement"].mean().idxmax()))
    b1, b2 = st.columns(2)
    b1.success(f"Best day by average engagement: **{best_day}**")
    b2.success(f"Best time slot by average engagement: **{best_slot}**")
    st.caption("Engagement = likes + comments + shares. This dataset does not include reach or impressions, so the score is a count, not a reach-based engagement rate.")

    st.subheader("What is working?")
    chart1, chart2 = st.columns(2)
    with chart1:
        by_type = filtered.groupby("post_type", as_index=False)["engagement"].mean().sort_values("engagement", ascending=False)
        st.plotly_chart(px.bar(by_type, x="post_type", y="engagement", title="Average engagement by post type", labels={"post_type":"Post type","engagement":"Avg. engagements"}), use_container_width=True)
    with chart2:
        by_day = filtered.groupby("day", as_index=False)["engagement"].mean()
        order = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
        by_day["day"] = pd.Categorical(by_day["day"], categories=order, ordered=True)
        by_day = by_day.sort_values("day")
        st.plotly_chart(px.bar(by_day, x="day", y="engagement", title="Average engagement by day", labels={"day":"Day","engagement":"Avg. engagements"}), use_container_width=True)
    hourly = filtered.groupby("hour", as_index=False)["engagement"].mean()
    st.plotly_chart(px.line(hourly, x="hour", y="engagement", markers=True, title="Average engagement by hour", labels={"hour":"Hour of day","engagement":"Avg. engagements"}), use_container_width=True)

    st.subheader("Top 10 posts and caption patterns")
    top_posts, features = build_top_caption_patterns(filtered)
    display_top = top_posts[["post_id","platform","post_type","posted_at","caption","likes","comments","shares","engagement"]].copy()
    st.dataframe(display_top, use_container_width=True, hide_index=True)
    pattern_cols = st.columns(4)
    pattern_cols[0].metric("Avg. caption length", f"{features['characters'].mean():.0f} chars")
    pattern_cols[1].metric("Avg. hashtags", f"{features['hashtags'].mean():.1f}")
    pattern_cols[2].metric("Questions in top 10", f"{int(features['has_question'].sum())}/10")
    pattern_cols[3].metric("Blank / emoji-only", f"{int(features['emoji_only_or_blank'].sum())}/10")
    st.caption("Caption features are calculated in Python. Groq receives only the top 10 example captions and the aggregate pattern summary—not the full CSV.")

    st.subheader("✨ Generate five new post ideas")
    st.write("Groq will use the top-performing captions as style references. It cannot choose a posting time outside the Pandas-computed best slot.")
    if st.button("Generate 5 ideas with Groq", type="primary"):
        with st.spinner("Analyzing caption patterns and drafting ideas…"):
            try:
                ideas = generate_ideas_with_groq(
                    filtered, top_posts, features, sorted(filtered["time_slot"].unique()),
                    best_day, best_slot, user_goal
                )
                st.session_state["generated_ideas"] = ideas
                st.session_state["ideas_source_best_slot"] = best_slot
            except Exception as exc:
                st.error(f"Could not generate ideas: {exc}")
    ideas = st.session_state.get("generated_ideas", [])
    if ideas:
        if st.session_state.get("ideas_source_best_slot") != best_slot:
            st.info("Your filters changed after these ideas were generated. Generate again to refresh the recommendations for the current data.")
        for idx, idea in enumerate(ideas, start=1):
            with st.container(border=True):
                st.markdown(f"**Idea {idx} · {idea['platform']} · {idea['post_type']}**")
                st.write(idea["caption"])
                st.caption(f"Suggested time: {idea['best_time']} (verified against Pandas result)")
                st.code(idea["caption"], language=None)  # Streamlit code block includes a built-in copy control.
        st.download_button("Download ideas as JSON", data=json.dumps({"ideas": ideas}, ensure_ascii=False, indent=2), file_name="post_ideas.json", mime="application/json")

    with st.expander("Explore the cleaned dataset"):
        st.dataframe(filtered, use_container_width=True, hide_index=True)
        st.download_button("Download filtered analysis CSV", data=filtered.to_csv(index=False).encode("utf-8"), file_name="postpulse_analysis.csv", mime="text/csv")

    with st.expander("Responsible AI and methodology"):
        st.markdown("""
        - Synthetic sample data is provided; do not upload private, confidential, or personally identifying information.
        - AI-generated captions are suggestions, not guaranteed performance outcomes.
        - New captions must not copy existing posts word-for-word.
        - Review hashtags for sensitive, misleading, or inappropriate terms before publishing.
        - Posting-time results are correlations in this dataset, not proof that timing causes engagement.
        - Engagement is likes + comments + shares. Reach/impressions are not included in the assignment dataset.
        - Groq's `best_time` is checked against the allowed Pandas-computed slots in Python.
        """)

    st.divider()
    st.caption("PostPulse · Student mini-project · Streamlit + Pandas + Groq API")

if __name__ == "__main__":
    main()
