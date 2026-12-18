# AI Usage Log

| Date | Milestone | Prompt (summary) | What AI produced | What I checked | Defect found / fix | Accepted? |
|------|-----------|------------------|------------------|----------------|--------------------|-----------|
| 2026-12-18 | Milestone 1 | Create project structure, synthetic data, README, CLAUDE.md, TASKS.md, AI log | Folders/empty modules; 7 synthetic `data/` files; README, CLAUDE.md, TASKS.md, log template | **Read** all docs and data. **Ran** a parse check: 3 JSON files valid, `broken_policy.json` fails as intended, `incomplete_policy.json` has no `title`. **Tested** FAQ: 19 rows, 2 blank, 15 unique. **Reviewed** README against the user stories | 1) AI said the FAQ cleans to 17 rows; actual is 15. Fixed T-06 in TASKS.md. 2) README lists `/documents/{id}` and `/faq`, which no story covers. Open: remove or add tasks | Yes (item 2 open) |

| 2026-12-18 | Milestone 1 | Record tool versions; generate, run and explain a script to count files in `data/` | Versions in README; `scripts/count_data_files.py` | **Read** the script. **Ran** it: total 7 (1 csv, 5 json, 1 txt), exit 0. **Tested** against `ls -A data`: 7. **Reviewed** the README structure | 1) `claude` CLI not on PATH; took the version from the VS Code extension (2.1.348). 2) New script missing from README structure; added | Yes |
