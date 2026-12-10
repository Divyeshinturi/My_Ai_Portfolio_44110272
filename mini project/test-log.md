# Test Log

The following test cases are included in the project checklist. Offline unit tests are implemented in `tests/test_logic.py`.

| # | Test case | Expected result | Status |
|---|---|---|---|
| 1 | Load the included sample CSV | 120 rows load; required columns are present | PASS — dataset inspected |
| 2 | Upload a CSV with missing columns | Clear missing-column message | Implemented; run in app |
| 3 | Upload an empty CSV | Clear empty-data message | Implemented; run in app |
| 4 | Upload fewer than 100 rows | Clear minimum-row validation message | Implemented; run in app |
| 5 | Upload negative or non-numeric engagement values | Clear validation message | Implemented; run in app |
| 6 | Calculate best day and time slot | Pandas returns highest-average-engagement groups | Offline unit test |
| 7 | Extract caption features | Character, word, hashtag, question, and blank/emoji-only features calculated | Offline unit test |
| 8 | Parse fenced JSON and validate five ideas | Valid five-item response accepted | Offline unit tests |
| 9 | Return a wrong or non-best time slot | Python rejects the model response | Offline unit tests |
| 10 | Generate ideas with a valid Groq API key | Five valid ideas displayed and downloadable | NOT RUN — requires the user's Groq key and network |

Run offline tests with `pytest -q`. The live Groq API test is deliberately not marked as passed because it requires a real user-owned key.
