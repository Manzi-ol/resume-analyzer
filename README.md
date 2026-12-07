# Resume Analyzer

> Project #44 - [Manzi's 100 GitHub Projects Roadmap](https://github.com/Manzi-ol)

Upload a resume (`.txt`, `.md` or `.pdf`) and paste a job description. The app
extracts the important keywords from the job post, checks which ones appear in
the resume, lists what is missing, and detects standard resume sections.

## Features

- Keyword match score from 0 to 100
- Matched and missing keyword lists
- Section detection: summary, experience, education, skills, projects and more
- `.txt`, `.md` and `.pdf` resumes (PDF through `pypdf`)
- JSON API plus a small HTML form
- No database, no network, no API key

## Run it

```bash
python -m pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000, choose a resume, paste a job description and submit.

```bash
curl -F "resume=@resume.txt" \
     -F "job_description=We need a Python developer with Flask and SQL" \
     http://127.0.0.1:5000/api/analyze
```

```json
{
  "score": 75,
  "matched": ["python", "flask", "sql"],
  "missing": ["kubernetes"],
  "keywords": ["python", "developer", "flask", "sql", "kubernetes"],
  "sections": ["summary", "experience", "education", "skills"],
  "resume_words": 180
}
```

## API

| Method | Path | Input | Output |
|--------|------|-------|--------|
| GET | `/` | - | Upload form |
| POST | `/api/analyze` | multipart `resume` file + `job_description` | JSON report |

## Test

```bash
python -m unittest -v
```

Tests cover keyword extraction, matching, section detection and the API using
in-memory text resumes. No PDF or network is required.

## Layout

| File | Purpose |
|------|---------|
| `app.py` | Flask routes and analysis functions |
| `test_app.py` | Unit and API tests |

---

Built by [Manzi](https://github.com/Manzi-ol) - Phase 3: AI-Powered.

## Deploy

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/Manzi-ol/resume-analyzer)

The repo ships a `render.yaml` blueprint, a `Procfile`, and a `Dockerfile`, so it can run on any container host:

```bash
docker build -t resume-analyzer .
docker run -p 8000:8000 -e PORT=8000 resume-analyzer
```
