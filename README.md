---
title: TalentLens AI Resume Screener
emoji: 📄
colorFrom: indigo
colorTo: cyan
sdk: docker
app_port: 7860
pinned: false
---

# TalentLens AI — AI Resume Screening System

An NLP and Machine Learning resume screening platform powered by **FastAPI**, **scikit-learn**, and **Generative AI** candidate fit summaries. It parses PDF, DOCX, and TXT resumes, ranks applicants against a Job Description using TF-IDF cosine similarity and skill-gap analysis, and generates recruiter-ready interview questions.

## Key Features

- **Multi-Format Resume Parsing**: Extracts clean text, stated years of experience, and education credentials from `.pdf` (`pypdf`), `.docx` (`python-docx`), `.txt`, and `.md` files.
- **Hybrid NLP + `scikit-learn` Ranking**:
  - `TfidfVectorizer` (unigrams + bigrams, sublinear TF) + cosine similarity between the Job Description and candidate resumes.
  - Alias-aware technical skill extraction (e.g., `sklearn` → `scikit-learn`, `postgres` → `PostgreSQL`, `k8s` → `Kubernetes`, `llm` → `Generative AI`).
  - Transparent composite score (0–100%) blending semantic similarity, required skill coverage, and experience/completeness signals.
- **Generative AI Candidate Fit Summaries**:
  - Uses the **Gemini API** when `GEMINI_API_KEY` is configured to generate tailored fit summaries, strengths, gaps, and interview questions.
  - Automatically falls back to a deterministic offline NLP insight synthesizer when no API key is set.
- **Recruiter Dashboard & CSV Export**: Interactive web UI with built-in role presets, 4 sample candidates for instant demoing, matched/missing skill chips, and CSV export.

## Tech Stack

- **Backend & ML**: Python 3.12, FastAPI, Pydantic v2, scikit-learn, pypdf, python-docx, httpx
- **Frontend**: HTML5, CSS3, Vanilla JavaScript
- **Testing**: Pytest + FastAPI `TestClient`

## Project Structure

```text
ai-resume-screener/
├── app/
│   ├── __init__.py
│   ├── genai_summary.py   # Gemini API integration + offline NLP summary fallback
│   ├── main.py            # FastAPI endpoints (text, file upload, samples, CSV export)
│   ├── nlp_ranker.py      # TF-IDF cosine ranker & canonical skill extractor
│   ├── parser.py          # PDF/DOCX/TXT extraction & experience/degree regexes
│   └── samples.py         # Built-in role presets and sample candidate resumes
├── static/
│   ├── index.html
│   ├── styles.css
│   └── app.js
├── tests/
│   └── test_screener.py
├── requirements.txt
└── README.md
```

## Getting Started

```powershell
cd ai-resume-screener
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Optional: enable live Gemini summaries
# $env:GEMINI_API_KEY = "your-api-key"

uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000` in your browser (API docs at `http://127.0.0.1:8000/docs`).

## Running Tests

```powershell
pytest -v
```
