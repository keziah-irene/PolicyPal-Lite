# CLAUDE.md

Guidance for Claude Code when working in this repository.

## Project Goal

PolicyPal Lite is a small internal FastAPI service that answers employee questions about HR policies (leave, travel, IT security, work from home).

- Answers come from **keyword matching**, not an LLM. Do not add AI/LLM calls unless a task explicitly asks for it.
- It is a scaled-down rehearsal of the Enterprise Knowledge Assistant capstone. The focus is a solid base: clean data loading, validated Pydantic models, a working API and a disciplined Git workflow.

## Folder Layout

```
data/      # synthetic input files only (txt, json, csv)
app/       # application code
  config.py       # settings loaded from .env
  models.py       # Pydantic models: Document, Question, Answer
  loader.py       # text/JSON loading + error handling
  faq_cleaner.py  # pandas cleaning of faq.csv
  search.py       # keyword matching
  remote.py       # httpx fetch with timeout/retry
  main.py         # FastAPI app and routes
scripts/   # standalone check scripts (assertion-based)
```

### Folder Rules

- Application logic goes in `app/`, one responsibility per module as listed above. Do not create new modules without a clear reason.
- `main.py` holds routes only. Loading, cleaning and search logic stays in their own modules.
- `data/` holds input data only. No code and no generated output.
- `scripts/` holds runnable checks (`python scripts/<name>.py`). They must exit non-zero on failure.
- Do not modify `broken_policy.json` or `incomplete_policy.json`. They are deliberately invalid to exercise error handling.

## Coding Conventions

- Python 3.11+. Follow PEP 8. Use `snake_case` for functions and variables and `PascalCase` for classes.
- Type hints on all function signatures.
- Use Pydantic models for all data crossing module or API boundaries. Do not pass raw dicts around.
- Use `pathlib.Path` for file paths. Never build paths with string concatenation.
- Use the `logging` module, not `print`, in `app/`. `print` is fine in `scripts/`.
- Catch specific exceptions (`json.JSONDecodeError`, `ValidationError`, `FileNotFoundError`, `httpx.HTTPError`), never a bare `except:`. A bad file is logged and skipped. It must not crash the app.
- `httpx` calls must always set a timeout and use bounded retries.
- Keep functions small and pure where possible, so they can be checked without starting the API.
- Short docstrings for public functions. No commented-out code.

## Strict Rules

1. **Synthetic data only.** Every file in `data/` and every test or example value must be invented. Never add real employee, client, customer or company data, real names, emails or PII. Use `example.com` for any email or URL.
2. **Never hardcode secrets.** No API keys, tokens, passwords or connection strings in code, tests, docs or commits. Read all settings via `app/config.py` from `.env`. Add new settings to `.env.example` with a placeholder value. `.env` must stay in `.gitignore`.
3. **Do not update `AI_USAGE_LOG.md` automatically.** Only edit it when the user explicitly asks.
4. **Git discipline.** Make small, focused commits with clear messages. Never commit `.env`, virtual environments or cache files. Do not commit or push unless asked.
5. **Keep the README in sync.** If routes, setup steps or settings change, update `README.md` in the same change.
6. **Verify before claiming done.** Run `python scripts/check_loader.py` and report the actual result.
