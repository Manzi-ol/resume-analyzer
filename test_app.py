import io
import unittest

from app import app, analyze, detect_sections, extract_keywords, keyword_in_text

RESUME = """
Jane Developer
Summary
Python developer with five years of experience building web services.

Experience
Senior Developer, Kigali Tech
- Built REST APIs with Python, Flask and PostgreSQL.
- Wrote SQL reports and automated tests.

Education
BSc Computer Science

Skills
Python, Flask, SQL, Git, Linux
"""

JOB = """
We are looking for a Python developer to join our team.
You will build Flask services, write SQL queries and deploy on Kubernetes.
Experience with Docker and REST APIs is a plus.
"""


class KeywordTests(unittest.TestCase):
    def test_extracts_tech_keywords(self):
        keywords = extract_keywords(JOB)
        self.assertIn("python", keywords)
        self.assertIn("flask", keywords)
        self.assertIn("kubernetes", keywords)
        self.assertNotIn("looking", keywords)
        self.assertNotIn("experience", keywords)

    def test_limit(self):
        self.assertLessEqual(len(extract_keywords(JOB, limit=3)), 3)

    def test_keyword_boundaries(self):
        self.assertTrue(keyword_in_text("sql", "We use SQL daily"))
        self.assertFalse(keyword_in_text("sql", "mysqlserver"))
        self.assertTrue(keyword_in_text("rest", "REST APIs"))


class AnalysisTests(unittest.TestCase):
    def test_match_score_and_lists(self):
        report = analyze(RESUME, JOB)
        self.assertGreater(report["score"], 0)
        self.assertLess(report["score"], 100)
        self.assertIn("python", report["matched"])
        self.assertIn("flask", report["matched"])
        self.assertIn("kubernetes", report["missing"])
        self.assertEqual(report["score"], round(100 * len(report["matched"]) / len(report["keywords"])))

    def test_detects_sections(self):
        sections = detect_sections(RESUME)
        self.assertIn("summary", sections)
        self.assertIn("experience", sections)
        self.assertIn("education", sections)
        self.assertIn("skills", sections)

    def test_empty_job_gives_zero(self):
        report = analyze(RESUME, "")
        self.assertEqual(report["score"], 0)
        self.assertEqual(report["keywords"], [])


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_index(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Resume Analyzer", response.data)

    def test_analyze_text_resume(self):
        response = self.client.post(
            "/api/analyze",
            data={
                "resume": (io.BytesIO(RESUME.encode()), "resume.txt"),
                "job_description": JOB,
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 200)
        report = response.get_json()
        self.assertIn("python", report["matched"])
        self.assertIn("skills", report["sections"])

    def test_missing_job_description(self):
        response = self.client.post(
            "/api/analyze",
            data={"resume": (io.BytesIO(RESUME.encode()), "resume.txt")},
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 400)

    def test_rejects_unknown_extension(self):
        response = self.client.post(
            "/api/analyze",
            data={
                "resume": (io.BytesIO(b"data"), "resume.docx"),
                "job_description": JOB,
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()