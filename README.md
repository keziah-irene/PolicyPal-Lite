# PolicyPal Lite

A small internal FastAPI service that answers employee questions about HR policies (leave, travel, IT security, work from home) using keyword matching.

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
  requirements.txt     # pinned Python dependencies
  .env.example         # template for environment settings
  .gitignore           # keeps .env, .venv, caches and editor files out of Git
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
    config.py        # Settings loaded from .env (env vars take priority)
    models.py        # Pydantic: Document, DocumentSummary, Health, Question, Answer
    loader.py        # .txt/.json loading, validation, error handling
    faq_cleaner.py   # pandas cleaning of faq.csv into Documents
    search.py        # keyword matching, top 3 results, answer building
    remote.py        # httpx fetch with timeout and bounded retries
    main.py          # FastAPI app and routes
  scripts/
    check_loader.py      # 33 assertion-based checks (exit 1 on failure)
    count_data_files.py  # counts files in data/ by extension
```

## 3. How It Works

1. **Settings** – `config.py` reads `DATA_DIR`, `REMOTE_URL`, `REQUEST_TIMEOUT` and `MAX_RETRIES` from `.env` into a validated `Settings` model. Real environment variables override `.env`.
2. **Loading** – at API startup, `loader.py` reads every `.txt` and `.json` file in `data/` and validates each one as a `Document`. A malformed, empty, non-UTF-8 or invalid file is logged with the file name and reason, then skipped; the app never crashes on bad data. Result: 4 policies.
3. **FAQ cleaning** – `faq_cleaner.py` loads `faq.csv` with pandas, trims spaces, drops blank and duplicate rows (19 → 15) and turns each row into a `Document` (`FAQ-01` …).
4. **Search** – `search.py` lowercases the question, removes stop words and scores each document by how often the keywords appear in its title and content. Up to 3 matches are returned, best first, each with a short snippet.
5. **Answer** – `/ask` returns the best match's snippet as `answer`, the matched ids as `sources` and the top `score`. With no match it returns `"No matching policy found"`.
6. **Remote fetch** – `remote.py` fetches JSON from `REMOTE_URL` with a timeout. Network errors, timeouts and 5xx responses are retried up to `MAX_RETRIES` times with a short back-off; a 4xx response or invalid JSON fails at once with a clear `RemoteFetchError`.

All data crossing module or API boundaries uses Pydantic models, so invalid input is rejected with a readable message (`422` in the API).

## 4. Setup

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

# 3. Install dependencies (FastAPI, uvicorn, httpx, pandas, Pydantic, ...)
pip install -r requirements.txt

# 4. Create your local settings file
cp .env.example .env        # Windows: copy .env.example .env
```

Edit `.env` if you need to change the data folder or remote settings. Never commit `.env`.

| Setting | Default | Purpose |
|---------|---------|---------|
| `DATA_DIR` | `data` | Folder with the policy files and `faq.csv` (relative to the project root) |
| `REMOTE_URL` | *(empty)* | URL to fetch remote JSON from (`.env.example` uses `https://jsonplaceholder.typicode.com/posts`) |
| `REQUEST_TIMEOUT` | `5.0` | Timeout in seconds for remote requests (must be > 0) |
| `MAX_RETRIES` | `3` | Retries after the first attempt for network errors, timeouts and 5xx responses (0–10) |

Without a `.env` file the defaults are used.

## 5. Run the Modules on Their Own

Each module can be run without starting the API:

```bash
python -m app.loader        # load and validate policies; bad files are logged
python -m app.faq_cleaner   # FAQ row counts before/after cleaning, then each entry
python -m app.search "How many days of annual leave do I get?"   # top 3 matches
python -m app.remote        # fetch JSON from REMOTE_URL
python -m app.remote https://no-such-host.invalid/posts   # fails after 4 attempts with a clear error, exit 1
```

## 6. Run the Checks

```bash
python scripts/check_loader.py
```

33 assertion-based checks; prints PASS/FAIL per check and exits 1 if any fail. They cover:

- **Loader** – 4 valid policies load; broken and incomplete files are skipped and logged; edge cases (empty, non-UTF-8, JSON list, unsupported type, missing folder).
- **Models** – 13 invalid inputs rejected across `Document`, `Question` and `Answer`.
- **Config** – `.env` parsing, defaults, bad timeout rejected.
- **FAQ cleaner** – 19 rows → 15; no blanks, duplicates or extra spaces.
- **Search** – expected top documents, max 3 results, sorted by score, no-match handling.
- **Remote** – retries, 404 not retried, invalid JSON (uses a mock transport, no network).
- **API** – all three routes, including `422` and no-match responses (FastAPI `TestClient`).

## 7. Run the API

```bash
uvicorn app.main:app --reload
```

- API: http://127.0.0.1:8000
- Interactive docs (Swagger): http://127.0.0.1:8000/docs

Policy files and `faq.csv` are loaded and validated once at startup; bad files are logged and skipped.

| Method | Route | Request | Response |
|--------|-------|---------|----------|
| GET | `/health` | – | `Health`: `status`, `documents_loaded`, `faqs_loaded` |
| GET | `/documents` | – | list of `DocumentSummary`: `id`, `title`, `category` |
| POST | `/ask` | `Question`: `text` (1–300 chars) | `Answer`: `answer`, `sources`, `score` |

### Sample curl Commands

> On Windows PowerShell, use `curl.exe` instead of `curl`, and replace the `\` line continuations with a backtick or put the command on one line.

```bash
# Health check -> {"status": "ok", "documents_loaded": 4, "faqs_loaded": 15}
curl http://127.0.0.1:8000/health

# List the 4 loaded policy documents
curl http://127.0.0.1:8000/documents

# Ask a question (searches policies and FAQs; up to 3 source ids, best first)
curl -X POST http://127.0.0.1:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"text": "How many annual leave days do I get?"}'
```

### Test in Swagger

Open `/docs`, expand a route, click **Try it out**, then **Execute**. For `POST /ask`, try these bodies:

| Body | Expected |
|------|----------|
| `{"text": "How many days of annual leave do I get?"}` | `200`, `leave_policy` first in `sources` |
| `{"text": "spaceship"}` | `200`, `"No matching policy found"`, `sources: []`, `score: 0` |
| `{"text": ""}` or `{"text": "   "}` | `422`, "String should have at least 1 character" |
| `{"text": 123}` | `422`, "Input should be a valid string" |
| `{}` or `{"question": "..."}` | `422`, "Field required" |
| `text` longer than 300 characters | `422`, "String should have at most 300 characters" |

## 8. Data and Error Handling

| File / case | Behaviour |
|-------------|-----------|
| `broken_policy.json` | Skipped with a logged parse error (line and column); the app still starts |
| `incomplete_policy.json` | Fails validation (missing `title`); skipped and logged |
| `faq.csv` | Blank rows dropped, whitespace trimmed, duplicates removed (19 → 15) |
| Unreachable `REMOTE_URL` | Retried, then fails with `Fetch failed for <url> after N attempt(s): <reason>` |

## 9. Known Limitations

- No stemming: "password" does not match "passwords".
- Scores are raw keyword counts, so longer documents tend to rank higher.
- The answer is a snippet from the best match, not a generated answer.

## 10. Reflection

Building PolicyPal Lite showed me that a reliable base matters more than clever answers: every policy file, FAQ row and API request passes through a Pydantic model, so bad data is logged and skipped instead of crashing the app.
Using an AI assistant made the work faster, but it was not always right. It miscounted the cleaned FAQ rows, its first loader let an untitled document through, and the README did not match the API.
I caught these only because I ran every check myself instead of trusting the output.
Writing assertion-based checks, and predicting their results before running them, became my most useful habit, and small feature branches with focused commits kept each milestone easy to review.
The main next step is better search (stemming and score normalisation) before an LLM is added in the capstone.
