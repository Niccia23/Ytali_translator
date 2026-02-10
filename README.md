# Italian → English Translator (A/B model comparison)

A production-lean Streamlit app to translate Italian `.txt` articles into English using **two model configs** (A/B) so you can compare outputs:
- **Literal + cultural notes**
- **Neutral reader-friendly**

Supports:
- OpenAI (Responses API)
- Google Gemini (google-genai)

## Features
- Clean enterprise UI + optional watermark logo
- Chunking for reliability on long texts
- A/B comparison in side-by-side review tabs
- Separate downloads for A/B × (literal/neutral)
- Optional local saving to `outputs/`

## Quickstart

### 1) Create a virtual environment
```bash
python -m venv .venv
source .venv/bin/activate  # macOS/Linux
# .venv\Scripts\activate  # Windows
```

### 2) Install dependencies
```bash
pip install -r requirements.txt
```

### 3) Configure secrets (recommended)
Create `.streamlit/secrets.toml`:
```toml
OPENAI_API_KEY = "..."
GEMINI_API_KEY = "..."
```

Or paste keys into the sidebar fields at runtime (less secure).

### 4) Run
```bash
streamlit run app.py
```

## Model IDs
You must use model IDs you have access to. Defaults are placeholders:
- OpenAI: `gpt-4.1-mini` (change to your preferred, e.g., `gpt-5` if available)
- Gemini: `gemini-2.0-flash` (or `gemini-1.5-flash`)

## Repo structure
- `app.py` — Streamlit entrypoint
- `src/` — providers, prompts, chunking utilities, UI styles
- `.streamlit/config.toml` — Streamlit configuration
- `assets/` — optional logo
- `outputs/` — local saved outputs (gitignored)

## Notes
- Running A/B comparison roughly doubles API calls.
- For long articles, consider enabling "Compare only first N chunks".

## License
MIT
