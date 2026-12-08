# career-assistant
## Run the web UI

1. `pip install -r requirements.txt` (Python 3.10+)
2. Put `OPENAI_API_KEY=...` in a `.env` file in this folder
3. `python app.py`, then open http://127.0.0.1:8000 (use `PORT=8001 python app.py` if 8000 is taken)

## Data note

Company locations are placeholder values (made up, mostly Colorado cities), except for the few companies whose real location appeared in the source PDF.

## Repo layout

```
app.py, index.html          Web UI (server + page)
llm_handler.py              LLM calls: resume profile and employer recommendations
retrieval_engine.py         Finds and ranks employers for a student
resume_guardrails.py        Safe PDF reading, major detection, contact-info redaction
resume_sort.py              Resume skill extraction
validation.py               Input/output checks and prompt-injection screens
data/                       Career fair employer data (partitioned JSON + manifest)
scripts/                    One-time data pipeline: PDF -> companies -> websites -> partitions
evaluation/                 Evaluation scripts, test cases and saved results
tests/                      Standalone test scripts and a sample resume
```

Run commands from the repo root:

- Tests: `for f in tests/test_*.py; do python -m tests.$(basename $f .py) || echo "FAILED $f"; done`
- Evaluations: `python -m evaluation.evaluate` (likewise `evaluation.evaluate_guardrails`, `evaluation.baseline`, ...)
