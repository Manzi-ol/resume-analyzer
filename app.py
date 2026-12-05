#!/usr/bin/env python3
"""Resume and job description keyword analyzer.

Project #44 - Manzi's 100 GitHub Projects Roadmap
"""
from __future__ import annotations

import re
from collections import Counter
from io import BytesIO
from pathlib import Path

from flask import Flask, jsonify, render_template_string, request

app = Flask(__name__)

STOPWORDS = set(
    """
    a about above after all also an and any are as at be been being both but by
    can could did do does doing for from had has have having he her here hers
    him his how i if in into is it its job just me more most my no nor not of
    on once only or other our out over own same she should so some such than
    that the their them then there these they this those through to too under
    until up very was we were what when where which while who why will with
    would you your yours role position candidate candidates looking seeking
    join team teams work working works experience experienced skills skill
    strong good excellent ability able plus preferred required requirements
    responsibilities company opportunity apply applicant applicants new using
    use used years year month months day days week weeks
    """.split()
)

TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9+#.-]*")
SECTION_NAMES = [
    "summary", "profile", "objective", "about",
    "experience", "work experience", "professional experience", "employment",
    "education", "academic background",
    "skills", "technical skills", "core skills", "technologies",
    "projects", "personal projects",
    "certifications", "certificates", "awards", "publications",
    "languages", "volunteer", "interests", "references",
]


def extract_text(filename: str, data: bytes) -> str:
    """Decode a text resume or extract text from a PDF."""
    suffix = Path(filename or "").suffix.lower()
    if suffix in (".txt", ".md", ".markdown", ""):
        return data.decode("utf-8-sig", errors="replace")
    if suffix == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise ValueError("PDF support requires pypdf (pip install pypdf)") from exc
        reader = PdfReader(BytesIO(data))
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    raise ValueError("Unsupported file type. Use .txt, .md or .pdf")


def extract_keywords(text: str, limit: int = 25) -> list[str]:
    """Rank job description words by frequency, then first appearance."""
    counts: Counter = Counter()
    first_seen: dict[str, int] = {}
    for match in TOKEN_RE.finditer(text.lower()):
        token = match.group(0).strip(".-")
        if len(token) < 3 or token in STOPWORDS:
            continue
        if token.isdigit():
            continue
        counts[token] += 1
        first_seen.setdefault(token, match.start())
    ranked = sorted(counts, key=lambda word: (-counts[word], first_seen[word]))
    return ranked[:limit]


def keyword_in_text(keyword: str, text: str) -> bool:
    if re.fullmatch(r"[a-z0-9+#.]+", keyword):
        pattern = r"(?<![a-z0-9])" + re.escape(keyword) + r"(?![a-z0-9])"
        return re.search(pattern, text.lower()) is not None
    return keyword in text.lower()


def compare(resume_text: str, keywords: list[str]) -> dict:
    matched = [word for word in keywords if keyword_in_text(word, resume_text)]
    missing = [word for word in keywords if word not in matched]
    score = round(100 * len(matched) / len(keywords)) if keywords else 0
    return {"score": score, "matched": matched, "missing": missing}


def detect_sections(text: str) -> list[str]:
    found: list[str] = []
    for line in text.splitlines():
        cleaned = re.sub(r"[^a-z ]", " ", line.strip().lower())
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        if cleaned in SECTION_NAMES and cleaned not in found:
            found.append(cleaned)
    return found


def analyze(resume_text: str, job_description: str, limit: int = 25) -> dict:
    keywords = extract_keywords(job_description, limit=limit)
    result = compare(resume_text, keywords)
    return {
        "score": result["score"],
        "matched": result["matched"],
        "missing": result["missing"],
        "keywords": keywords,
        "sections": detect_sections(resume_text),
        "resume_words": len(re.findall(r"\S+", resume_text)),
    }


PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Resume Analyzer</title>
<style>
  body { font-family: system-ui, sans-serif; max-width: 760px; margin: 40px auto; padding: 0 16px; color: #1e293b; }
  h1 { margin-bottom: 4px; }
  p.lead { color: #64748b; margin-top: 0; }
  label { display: block; font-weight: 600; margin: 18px 0 6px; }
  input, textarea { width: 100%; box-sizing: border-box; padding: 10px; border: 1px solid #cbd5e1; border-radius: 8px; font: inherit; }
  textarea { min-height: 180px; }
  button { margin-top: 18px; padding: 11px 20px; border: 0; border-radius: 8px; background: #2563eb; color: #fff; font-size: 1rem; cursor: pointer; }
  pre { background: #f1f5f9; padding: 16px; border-radius: 8px; overflow: auto; }
</style>
</head>
<body>
  <h1>Resume Analyzer</h1>
  <p class="lead">Upload a resume and paste the job description to see your keyword match.</p>
  <form id="form">
    <label for="resume">Resume (.txt, .md, .pdf)</label>
    <input id="resume" name="resume" type="file" accept=".txt,.md,.markdown,.pdf" required>
    <label for="jd">Job description</label>
    <textarea id="jd" name="job_description" required placeholder="Paste the job post here..."></textarea>
    <button type="submit">Analyze</button>
  </form>
  <pre id="out" hidden></pre>
<script>
document.getElementById("form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const out = document.getElementById("out");
  out.hidden = false;
  out.textContent = "Analyzing...";
  try {
    const response = await fetch("/api/analyze", { method: "POST", body: new FormData(event.target) });
    const data = await response.json();
    out.textContent = JSON.stringify(data, null, 2);
  } catch (error) {
    out.textContent = "Request failed.";
  }
});
</script>
</body>
</html>
"""


@app.get("/")
def index():
    return render_template_string(PAGE)


@app.post("/api/analyze")
def api_analyze():
    upload = request.files.get("resume")
    job_description = request.form.get("job_description", "")
    if upload is None or not upload.filename:
        return jsonify({"error": "resume file is required"}), 400
    if not job_description.strip():
        return jsonify({"error": "job_description is required"}), 400
    try:
        resume_text = extract_text(upload.filename, upload.read())
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    if not resume_text.strip():
        return jsonify({"error": "could not read text from the resume"}), 400
    return jsonify(analyze(resume_text, job_description))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)