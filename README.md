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
| `REMOTE_URL` | *(empty)* | URL to fetch remote policies from |
| `REQUEST_TIMEOUT` | `5.0` | Timeout in seconds for remote requests |

Environment variables override values in `.env`. Without a `.env` file the defaults are used.

To see the cleaned FAQ (row counts before and after cleaning, then each entry):

```bash
python -m app.faq_cleaner
```

## 4. Run the Checks

```bash
python scripts/check_loader.py
```

The script uses assertions to check that the valid policies load, the broken and incomplete files are reported without crashing, and the FAQ is cleaned (no duplicates, blank rows or extra spaces).

## 5. Run the API

```bash
uvicorn app.main:app --reload
```

- API: http://127.0.0.1:8000
- Interactive docs (Swagger): http://127.0.0.1:8000/docs

## 6. Sample curl Commands

> On Windows PowerShell, use `curl.exe` instead of `curl`, and replace the `\` line continuations with a backtick or put the command on one line.

Health check:

```bash
curl http://127.0.0.1:8000/health
```

List loaded policy documents:

```bash
curl http://127.0.0.1:8000/documents
```

Get one document by id:

```bash
curl http://127.0.0.1:8000/documents/POL-TRV-001
```

Ask a question:

```bash
curl -X POST http://127.0.0.1:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "How many annual leave days do I get?"}'
```

List FAQs, optionally filtered by category:

```bash
curl "http://127.0.0.1:8000/faq?category=Leave"
```

> The endpoints above are the planned API. Keep this section in sync with `app/main.py` as it is built.

## 7. Data and Error Handling

| File | Expected behaviour |
|------|--------------------|
| `broken_policy.json` | Skipped with a logged parse error; the app still starts |
| `incomplete_policy.json` | Fails validation (missing `title`); skipped and logged |
| `faq.csv` | Blank rows dropped, whitespace trimmed, duplicates removed |
