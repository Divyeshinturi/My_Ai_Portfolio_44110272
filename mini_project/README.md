# PostPulse — Social Media Post Performance Analyzer

A complete Streamlit mini-project that analyzes social media post history with Pandas and uses the **Groq API only** to generate five new post ideas from observed caption patterns.

## Features

- Upload a CSV or use the included 120-row synthetic dataset.
- Validate required columns, row count, IDs, dates, categories, and non-negative engagement counts.
- Calculate engagement as `likes + comments + shares`.
- Analyze average engagement by post type, weekday, and hour.
- Compute the best-performing day and time slot with Pandas.
- Inspect the top 10 posts and caption features: character count, word count, hashtags, questions, and blank/emoji-only captions.
- Send only the top 10 examples and aggregate caption features to Groq.
- Generate exactly five post ideas in JSON with `platform`, `post_type`, `caption`, and `best_time`.
- Validate all model output in Python. Every `best_time` must exactly match the best slot calculated by Pandas.
- Download generated ideas as JSON and filtered analysis as CSV.

## Technology

- Python
- Streamlit
- Pandas
- Plotly
- Groq Python SDK (`groq`)
- Groq chat completions API with JSON mode

## Project structure

```text
social_media_post_performance_analyzer/
├── app.py
├── logic.py
├── data/
│   └── social_posts.csv
├── prompts/
│   └── prompts.md
├── tests/
│   └── test_logic.py
├── .streamlit/
│   └── secrets.toml.example
├── .env.example
├── .gitignore
├── requirements.txt
├── test-log.md
├── PRESENTATION_NOTES.md
└── RUN_ME_FIRST.txt
```

## Setup (VS Code / terminal)

1. Extract the ZIP and open the project folder in VS Code.
2. Create and activate a virtual environment:

   **Windows**
   ```bash
   python -m venv .venv
   .venv\\Scripts\\activate
   ```

   **macOS / Linux**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Create a Groq API key in the GroqCloud console.
5. Create `.streamlit/secrets.toml` by copying `.streamlit/secrets.toml.example`, then add your key:
   ```toml
   GROQ_API_KEY = "YOUR_REAL_KEY"
   GROQ_MODEL = "llama-3.3-70b-versatile"
   ```
   Alternatively, set `GROQ_API_KEY` and `GROQ_MODEL` as environment variables. Never commit a real API key.
6. Start the app:
   ```bash
   streamlit run app.py
   ```

The sample dashboard and Pandas analysis work without an API key. The **Generate 5 ideas with Groq** action requires a valid Groq key and internet access.

## CSV format

The uploaded CSV must contain at least 100 rows and these columns:

`post_id, platform, post_type, posted_at, caption, likes, comments, shares`

Allowed platform values: `Instagram`, `LinkedIn`, `X`.

Allowed post types: `Image`, `Video`, `Carousel`, `Text`.

`posted_at` must be parseable as a date/time. `post_id` must be unique and non-empty. Likes, comments, and shares must be non-negative numeric values.

## Methodology and responsible use

- Engagement is a count (`likes + comments + shares`), not a reach- or impression-based engagement rate. Reach and impressions are not part of the supplied dataset.
- Best day and best time are based on average engagement in the currently filtered dataset.
- These are observed associations, not proof that posting at a particular time causes engagement.
- The AI receives only the top 10 example posts and aggregate caption-style features, not the full CSV.
- AI captions are suggestions, not guaranteed performance outcomes. Review generated text and hashtags before publishing.
- Do not upload confidential, private, or personally identifying information.

## Tests

Run offline logic tests:

```bash
pytest -q
```

The tests cover time-slot mapping, caption feature extraction, best-slot calculation, JSON parsing, strict five-idea validation, rejection of incorrect posting times, and sample dataset structure.

The live Groq API call is not included in offline tests. It must be checked using your own API key. See `test-log.md` for the test checklist and recorded status.

## Groq integration

The project uses the official Groq Python SDK and the Chat Completions API. It requests JSON mode and independently validates the response in Python because JSON mode guarantees JSON syntax, not the complete application-specific schema. The model ID is configurable through `GROQ_MODEL`; the default is `llama-3.3-70b-versatile`.

Official references:
- Groq quickstart: https://console.groq.com/docs/quickstart
- Groq text generation: https://console.groq.com/docs/text-chat
- Groq supported models: https://console.groq.com/docs/models
- Groq structured outputs / JSON mode: https://console.groq.com/docs/structured-outputs
