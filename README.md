# PolicyPal Lite

A small internal service that answers employee questions about HR policies (leave, travel, IT security, work from home) using keyword matching.

## 1. Scenario

The HR team wants a small internal service that employees can query about leave, travel and IT policies. Before any AI model is added (later in the program), the team needs a solid base: clean data loading, validated data models, a working API and a disciplined Git workflow.

This project is a scaled-down rehearsal of the Enterprise Knowledge Assistant capstone. **Answers in this version come from keyword matching, not from an LLM.**

All data in `data/` is synthetic and made up for this exercise.

## 2. Project Structure

```
policypal_lite/
  README.md            # this file
  CLAUDE.md            # instructions for the AI coding assistant
  TASKS.md             # milestone / task tracker
  AI_USAGE_LOG.md      # log of AI-assisted work and verification
  requirements.txt     # Python dependencies
  .env.example         # template for environment settings
  .gitignore
  data/
    leave_policy.txt         # plain-text policy
    travel_policy.json       # valid policy
    it_security_policy.json  # valid policy
    wfh_policy.json          # valid policy
    broken_policy.json       # malformed JSON (tests error handling)
    incomplete_policy.json   # missing "title" field (tests validation)
    faq.csv                  # FAQ with duplicates, blank rows, extra spaces
  app/
    __init__.py
    config.py        # settings from .env
    models.py        # Pydantic: Document, Question, Answer
    loader.py        # text/JSON loading + error handling
    faq_cleaner.py   # pandas cleaning
    search.py        # keyword matching
    remote.py        # httpx fetch with timeout/retry
    main.py          # FastAPI app
  scripts/
    check_loader.py  # assertion-based checks
    count_data_files.py  # counts files in data/ by extension
```

## 3. Setup

Requires Python 3.11+.

### Tool Versions (development environment)

| Tool | Version |
|------|---------|
| Python | 3.15.3 |
| VS Code | 1.151.0 |
| Git | 2.56.1.windows.2 |
| Claude Code (VS Code extension) | 2.1.348 |

```bash
# 1. Clone and enter the project
git clone <repo-url>
cd policypal_lite

# 2. Create and activate a virtual environment
python -m venv .venv
# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create your local settings file
cp .env.example .env        # Windows: copy .env.example .env
```

Edit `.env` if you need to change the data folder or remote settings. Never commit `.env`.

| Setting | Default | Purpose |
|---------|---------|---------|
| `DATA_DIR` | `data` | Folder with the policy files and `faq.csv` (relative to the project root) |
| `REMOTE_URL` | *(empty)* | URL to fetch remote JSON from (the example uses `https://jsonplaceholder.typicode.com/posts`) |
| `REQUEST_TIMEOUT` | `5.0` | Timeout in seconds for remote requests |
| `MAX_RETRIES` | `3` | Retries after the first attempt for network errors, timeouts and 5xx responses (0–10) |

Environment variables override values in `.env`. Without a `.env` file the defaults are used.

To see the cleaned FAQ (row counts before and after cleaning, then each entry):

```bash
python -m app.faq_cleaner
```

To fetch JSON from `REMOTE_URL` (or a URL given as an argument):

```bash
python -m app.remote
python -m app.remote https://no-such-host.invalid/posts   # fails after 4 attempts with a clear error, exit 1
```

Network errors, timeouts and 5xx responses are retried with a short back-off; a 4xx response or invalid JSON fails at once.

## 4. Run the Checks

```bash
python scripts/check_loader.py
```

The script uses assertions to check that the valid policies load, the broken and incomplete files are reported without crashing, the FAQ is cleaned (no duplicates, blank rows or extra spaces), and the API routes return the expected responses.

## 5. Run the API

```bash
uvicorn app.main:app --reload
```

- API: http://127.0.0.1:8000
- Interactive docs (Swagger): http://127.0.0.1:8000/docs

## 6. Sample curl Commands

> On Windows PowerShell, use `curl.exe` instead of `curl`, and replace the `\` line continuations with a backtick or put the command on one line.

Policy files and `faq.csv` are loaded and validated once at startup; bad files are logged and skipped.

| Method | Route | Request | Response |
|--------|-------|---------|----------|
| GET | `/health` | – | `Health`: `status`, `documents_loaded`, `faqs_loaded` |
| GET | `/documents` | – | list of `DocumentSummary`: `id`, `title`, `category` |
| POST | `/ask` | `Question`: `text` (1–300 chars) | `Answer`: `answer`, `sources`, `score` |

Health check (returns `{"status": "ok", "documents_loaded": 4, "faqs_loaded": 15}`):

```bash
curl http://127.0.0.1:8000/health
```

List loaded policy documents:

```bash
curl http://127.0.0.1:8000/documents
```

Ask a question (searches policies and FAQs; returns up to 3 source ids, best first):

```bash
curl -X POST http://127.0.0.1:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"text": "How many annual leave days do I get?"}'
```

With no keyword match, `/ask` returns `{"answer": "No matching policy found", "sources": [], "score": 0.0}`. An empty or over-300-character `text` returns `422`.

## 7. Data and Error Handling

| File | Expected behaviour |
|------|--------------------|
| `broken_policy.json` | Skipped with a logged parse error; the app still starts |
| `incomplete_policy.json` | Fails validation (missing `title`); skipped and logged |
| `faq.csv` | Blank rows dropped, whitespace trimmed, duplicates removed |
