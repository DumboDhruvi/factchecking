# Changelog

All notable changes to **factchecking** will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-12-21

### Added
- Structured `FactCheckResult` dataclass, `fact_check_detailed()`, `get_factcheck_capabilities()`, and deterministic offline heuristic fallback in `prompt.py`.
- CLI flags (`--demo`, `--text`, `--image`) in `prompt.py`.
- Modern offline-ready **Streamlit Dashboard** (`app.py`) with sample claims, verdict/confidence/signals view, OCR image upload tab, and CSV history export.
- Offline test suite (`tests/test_factchecking.py`) with mocked OpenAI v1 client, mocked EasyOCR reader, input validation tests, and optional Streamlit `AppTest` smoke test.
- GitHub Actions CI workflow (`.github/workflows/ci.yml`), MIT `LICENSE`, `pyproject.toml`, `requirements.txt`, `.env.example`, `.gitignore`, and `README.md`.

### Fixed
- Replaced deprecated `openai.Completion.create(engine="gpt-3.5-turbo-0613")` and hardcoded placeholder key with modern `OpenAI().chat.completions.create(...)` and `OPENAI_API_KEY` / `OPENAI_MODEL` env vars.
- Made `openai` and `easyocr` lazy optional imports and stopped returning exception strings as OCR text.
- Fixed star import, non-integer crash, and missing `return` on retry in `user_input.py`.
