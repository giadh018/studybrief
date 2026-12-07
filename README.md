# StudyBrief

A small Flask prototype that helps students turn long assignment instructions into a source-linked checklist and a suggested time plan.

**Problem:** Students can miss a deliverable or mistake a suggestion for a requirement when instructions are scattered across a long brief. Staff also spend time answering questions whose answers are already in the instructions. This prototype explores a lightweight support tool for that situation at a university such as Metropolia. It is an independent application exercise, not an official university service.

## Screenshots

![Paste a brief](screenshots/01-start.png)
![Source-linked checklist and plan](screenshots/02-plan.png)

## Run locally (no API key needed)

Python 3.11 or newer is recommended. Tested with Python 3.12.

```bash
python3 -m venv .venv
source .venv/bin/activate
# Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000. Click **Try an example**, then **Make my brief clearer**. The first dependency installation needs internet access; local analysis does not.

## What works

- Paste an English assignment brief (30–12,000 characters).
- Extract action statements with exact references to original sentences.
- Separate detected negative/optional statements from the checklist.
- Show original deadline and submission statements; flag missing information instead of inventing it.
- Allocate a user-selected time budget across three suggested work blocks.
- Check items, open cited source statements, and download a Markdown plan.
- Responsive layout, error feedback, keyboard-accessible native inputs and plain-text rendering of user content.

## AI approach: deliberately explicit about the two modes

**Local NLP (default, fully usable without an account):** scikit-learn TF-IDF represents source statements and a requirement-related query as word/ngram vectors. Cosine similarity ranks candidate action statements; transparent rules identify action verbs, due-date phrases and negation/optional wording. Up to eight candidate statements are selected, then restored to source order. The UI displays the original text, not a generated paraphrase. This is classical extractive NLP, **not an LLM**, not a trained requirement classifier, and not a claim of semantic understanding. The time plan is a simple percentage-based suggestion.

**Optional LLM assisted mode:** a server-side Chat Completions adapter can ask a configured provider to select relevant source statements and write a short summary. The server verifies that every selected ID and full quote matches an original source statement; ungrounded output is rejected. Provider failures fall back to local NLP with an explicit notice. A valid quotation does not guarantee that the model interpreted its meaning correctly. LLM summaries are unverified and can be wrong.

The no-key local mode has been exercised end to end. The optional external adapter has tests with stubbed responses, **not a live provider/model test**; an API key was not available during this exercise.

To enable it, set environment variables before starting the server:

```bash
export LLM_API_KEY='your-own-key'
export LLM_MODEL='gpt-4.1-mini'
# Optional: an HTTPS Chat Completions-compatible endpoint
# export LLM_API_URL='https://api.openai.com/v1/chat/completions'
python app.py
```

Do not commit the key or paste it into the UI. `.env.example` documents the variables; the application does not auto-load `.env`. LLM mode transmits the brief to the configured provider and can incur usage charges. Local mode does neither.

## Architecture / code tour

| File | Responsibility |
| --- | --- |
| `app.py` | Flask routes, input validation, response limits and explicit provider fallback |
| `planner.py` | Sentence splitting, TF-IDF ranking, rule-based extraction, source IDs, time allocation |
| `llm.py` | Optional external model request and exact evidence validation |
| `templates/index.html` | Semantic page and native form controls |
| `static/app.js` | API request, safe DOM rendering, citations, checklist and Markdown download |
| `tests/test_app.py` | Behavioural tests for evidence, ambiguity, validation and provider failure |

Request flow: browser → Flask validation → source splitting → local analysis → optional LLM refinement → JSON → source-linked UI. No database or login is required. The server does not store assignment text; checklist state is in memory in the current tab and resets on reload. Downloaded plans remain on the user's device.

## Test

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Tests cover source integrity, negative and optional requirements, missing deadlines, malformed/oversized requests, time-budget validation, local-only execution, invented model citations, and provider fallback. Browser smoke checks cover the example workflow, completion tracking, Markdown download, mobile layout, and literal rendering of HTML-like input.

## Limitations and next steps

- English-first heuristics can miss complex instructions, double negation, multilingual text and implied requirements. For example, a sentence mixing required and optional clauses may be classified conservatively as a constraint. It does not interpret PDFs, crawl a learning platform, or know current university policies.
- Deadline statements are quoted, not normalized. Multiple or relative dates require the student's judgment.
- Source links support checking; they do not prove that extraction is complete or that a model summary is accurate.
- The local summary and three time blocks are generic. They do not predict how long the assignment really takes, assess grading criteria, or complete the assignment for the student.
- The development server is for local demonstration. Public deployment would require a production WSGI server, request throttling, explicit provider data policy, and an abuse/cost strategy.
- Next: evaluate with consented, anonymized briefs and teacher-reviewed expected checklists; measure missed requirements and false positives; then compare against the optional LLM mode. Add Finnish support only after evaluation.

## Development note

This application was created with substantial AI coding assistance for the Metropolia coding exercise. That assistance should be disclosed when discussing the work. The candidate should review the code, run the tests, make their own changes, and be ready to explain it. No user evaluation or Metropolia endorsement is claimed.

## References

- [Flask quickstart](https://flask.palletsprojects.com/en/stable/quickstart/)
- [scikit-learn TfidfVectorizer](https://scikit-learn.org/stable/modules/generated/sklearn.feature_extraction.text.TfidfVectorizer.html)
- [Chat Completions reference](https://developers.openai.com/api/reference/resources/chat)

## License

MIT. See [LICENSE](LICENSE).
