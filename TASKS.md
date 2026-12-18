## Task Breakdown

Status values: `Pending` · `Completed` (marked Completed only after its check was run and passed)

| Task ID | Task description | Linked story / AC | How I will check it is done | Status |
|---------|------------------|-------------------|-----------------------------|--------|
| T-01 | Fill `requirements.txt`, `.env.example` and `.gitignore` | Foundation | `pip install -r requirements.txt` succeeds in a fresh venv; `.env` is listed in `.gitignore` | Completed |
| T-02 | `config.py`: load settings (data dir, remote URL, timeout, retries) from `.env` | Foundation | App starts with values from `.env`; no hardcoded values in code (search the code for them) | Completed |
| T-03 | `models.py`: `Document`, `Question` (1–300 chars), `Answer` (answer, sources, score) | US-03, US-05 | Valid input builds a model; empty and 301-character questions raise `ValidationError` | Completed |
| T-04 | `loader.py`: load `.txt` and `.json` policies into `Document` objects | US-02, US-06 | `check_loader.py` asserts 4 valid documents load (leave, travel, IT security, WFH) | Completed |
| T-05 | `loader.py`: skip malformed or invalid files and log a warning naming the file and reason | US-06 | Warnings shown for `broken_policy.json` (JSON error) and `incomplete_policy.json` (missing `title`); no crash | Completed |
| T-06 | `faq_cleaner.py`: trim spaces, drop blank rows, remove duplicates in `faq.csv` | US-03 | `check_loader.py` asserts 15 rows, no blank or duplicate rows, no extra spaces before or after any value | Completed |
| T-07 | `search.py`: keyword matching that scores documents and returns the top 3 at most | US-03 | "annual leave days" returns `leave_policy` first; never more than 3 results | Completed |
| T-08 | `search.py`: no-match handling | US-04 | A nonsense question returns `"No matching policy found"` and `sources == []` | Completed |
| T-09 | `main.py`: `GET /health` | US-01 | `curl /health` returns 200 with `{"status": "ok", "documents_loaded": 4}` | Completed |
| T-10 | `main.py`: `GET /documents` | US-02 | `curl /documents` returns 200 with 4 items, each with only `id`, `title`, `category` | Completed |
| T-11 | `main.py`: `POST /ask` wired to `Question` → search → `Answer` | US-03, US-04 | `curl -X POST /ask` with a leave question returns 200 with matched text, source id(s) and score | Completed |
| T-12 | `/ask` input validation responses | US-05 | Sending `""` and a 301-character question each returns 422 with a readable error message | Completed |
| T-13 | `remote.py`: httpx fetch with timeout and bounded retries | Foundation | Calling a URL that cannot be reached fails after N retries within the timeout, with an error logged and no hang | Completed |
| T-14 | `scripts/check_loader.py`: assertion-based checks for loader and FAQ cleaner | US-06, US-03 | `python scripts/check_loader.py` exits 0 and prints a pass summary | Completed |
| T-15 | Update `README.md` to match the final routes, setup and curl commands | Foundation | Every curl command in the README runs successfully against the live API | Completed |
