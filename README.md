# FactChecking

[![CI](https://github.com/DumboDhruvi/factchecking/actions/workflows/ci.yml/badge.svg)](https://github.com/DumboDhruvi/factchecking/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/DumboDhruvi/factchecking)](https://github.com/DumboDhruvi/factchecking/releases)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

An AI-assisted **fact-checking tool** for verifying text claims and image screenshots (via EasyOCR). Supports modern **OpenAI Chat Completions** (`openai>=1.0`) when `OPENAI_API_KEY` is configured, and gracefully falls back to a deterministic **offline heuristic analyzer** when running without API keys.

---

## Features

- **Modern OpenAI Integration**: Uses `OpenAI().chat.completions.create(...)` with configurable `OPENAI_API_KEY` and `OPENAI_MODEL` (default `gpt-4o-mini`).
- **Offline Heuristic Fallback**: Works end-to-end with zero API keys by detecting sensational phrasing, ALL-CAPS emphasis, attribution/evidence cues, URL references, and reference fact patterns.
- **Image OCR Pipeline (`image_to_text.py`)**: Optional lazy EasyOCR wrapper with cached reader and clean error handling.
- **Interactive Streamlit Dashboard (`app.py`)**: Check custom or sample claims, inspect verdict/confidence/signals, upload images for OCR, and export session history as CSV.
- **CLI Support (`prompt.py`)**: Run `--demo`, `--text`, `--image`, or interactive prompts.

---

## Quickstart

### 1. Clone & Install
```bash
git clone https://github.com/DumboDhruvi/factchecking.git
cd factchecking

# Install with Streamlit dashboard:
pip install -e ".[ui]"

# Optional live OpenAI & EasyOCR support:
pip install -e ".[llm,ocr]"
```

### 2. Launch the Streamlit Dashboard
```bash
streamlit run app.py
```

### 3. CLI Usage
```bash
# Offline demo
python3 prompt.py --demo

# Verify a text claim
python3 prompt.py --text "Water boils at 100 degrees Celsius at sea level."

# Verify text inside an image (requires optional [ocr])
python3 prompt.py --image screenshot.png
```

---

## Configuration

Copy `.env.example` to `.env` to enable live OpenAI fact-checking:

| Variable | Default | Description |
| :--- | :--- | :--- |
| `OPENAI_API_KEY` | *(unset)* | Optional OpenAI API key. Falls back to offline heuristic mode when unset. |
| `OPENAI_MODEL` | `gpt-4o-mini` | OpenAI chat model used for live fact-checking. |

---

## Project Structure

```text
factchecking/
├── prompt.py                # Fact-checking engine (OpenAI v1 + offline heuristics + CLI)
├── image_to_text.py         # Lazy EasyOCR image-to-text wrapper
├── user_input.py            # Validated interactive CLI input helper
├── app.py                   # Offline-ready Streamlit dashboard
├── tests/
│   └── test_factchecking.py # Offline unit tests (mocked OpenAI/EasyOCR + AppTest)
├── .github/workflows/ci.yml # CI workflow (py_compile + pytest)
├── pyproject.toml           # Package metadata & optional dependency groups
├── requirements.txt         # Dependency notes
├── .env.example             # Optional API configuration template
├── CHANGELOG.md             # Release history
└── LICENSE                  # MIT License
```

---

## Testing

Run the offline test suite (no API key, network, or EasyOCR required):
```bash
python3 -m unittest discover tests -v
```

---

## License

MIT License — see [LICENSE](LICENSE) for details.
