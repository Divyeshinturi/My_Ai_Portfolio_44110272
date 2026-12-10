# Presentation Notes — PostPulse

## 60–90 second project explanation

PostPulse is a Social Media Post Performance Analyzer. A club or brand uploads historical post data in CSV format. The application validates the file and uses Pandas to calculate engagement as likes plus comments plus shares. It visualizes average engagement by post format, weekday, and hour, and identifies the best-performing day and time slot from the uploaded data.

The app then sends only the top ten posts and calculated caption-style features to the Groq API. Groq returns five new post ideas in JSON. Python validates the JSON and checks that every suggested time exactly matches the time slot calculated by Pandas.

Streamlit handles the interface, Pandas handles numerical analysis, Plotly creates charts, Groq drafts language-based ideas, and Python validates the AI response before display.

## Key terms

- **Engagement:** The sum of likes, comments, and shares for a post.
- **Average engagement:** Total engagement divided by the number of posts in a group.
- **Caption features:** Measurable text properties such as character count, hashtags, and question marks.
- **API key:** A secret credential that authorizes the app to call the Groq API.
- **JSON:** A structured text format used to exchange data between the app and Groq.
- **Validation:** Python checks that the model response contains exactly five ideas with supported platform/type values and the Pandas-computed best time.

## Likely viva questions

1. **Why use Pandas?** It provides reproducible data cleaning, grouping, aggregation, and numerical analysis.
2. **Why not ask Groq to calculate the best time?** Numerical analysis must be reproducible; Pandas computes it and the model is restricted to that result.
3. **Why send only the top 10 posts?** It reduces unnecessary data sharing and gives the model a focused style sample.
4. **What if Groq returns invalid JSON?** Parsing or validation fails and the UI displays a clear error.
5. **Why is this not a true engagement rate?** The dataset has no reach or impression values; the project calculates an engagement count.
6. **Does the best posting time prove causation?** No. It is an observed association in the uploaded dataset.
7. **What does the AI component do?** It drafts five original captions using top-post examples and aggregate caption features.
8. **What prevents an incorrect AI time recommendation?** Python checks every `best_time` against the best slot independently calculated by Pandas.

## Demo sequence

1. Open the app with the included sample data.
2. Show the data validation and performance metrics.
3. Explain the charts for post type, day, and hour.
4. Show the top 10 posts and caption pattern features.
5. Add the Groq API key in Streamlit Secrets and generate five ideas.
6. Show that all five ideas use the Pandas-computed best time.
7. Download the ideas JSON and filtered CSV.
