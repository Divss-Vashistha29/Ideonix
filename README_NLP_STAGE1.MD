# Ideonix NLP Stage 1 — Before Sentiment

## Included tasks
1. Normalize user idea and proposed features (`idea_input.py`).
2. Extract idea keywords and short adjacent phrases.
3. Create an app-description summary (`idea_compare.py`).
4. Extract concise feature phrases (`idea_compare.py`).
5. Classify relevant apps as Exact Match, Strong Match, or Partial Match.
6. Return a clear no-match status only when no apps pass the relevance threshold.
7. Build structured output for JSON serialization.

## Important limitations
- This stage does not perform sentiment analysis.
- `make_fallback_summary()` selects and combines sentences; it is not generative AI.
- For Gemini summaries, set `GEMINI_API_KEY` and install `google-genai`.
- Match thresholds are baseline heuristics and should be evaluated against examples.
- Feature keyword extraction is heuristic; review results manually before final demo.

## Run a quick local test
From the repository root:
```bash
python -m compileall backend/nlp
python -c "from backend.nlp.idea_input import prepare_idea_input; print(prepare_idea_input('An expense tracker app with budget alerts'))"
```

## Output contract
`build_comparison_output(idea, apps, idea_keywords)` returns:
- `status`: `matches_found` or `no_meaningful_match`
- `categories`: exactly `Exact Match`, `Strong Match`, `Partial Match`
- `matches`: relevant apps only
- Each app includes `description_summary`, `feature_keywords`, `description_relevance`, and `category`
