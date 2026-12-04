"""Automated unit and API integration tests for TalentLens AI Resume Screener."""

from __future__ import annotations

import io
from docx import Document
from fastapi.testclient import TestClient

from app.main import app
from app.nlp_ranker import extract_skills, rank_resumes
from app.parser import extract_education, extract_experience_years, extract_text_from_bytes

client = TestClient(app)


def test_skill_and_metadata_extraction():
    text = (
        "Senior Engineer with 4.5 years of experience. B.Tech in CS. "
        "Built RAG pipelines with sklearn, FastAPI, Postgres, and k8s."
    )
    skills = extract_skills(text)
    assert "scikit-learn" in skills
    assert "PostgreSQL" in skills
    assert "Kubernetes" in skills
    assert "RAG" in skills
    assert extract_experience_years(text) == 4.5
    assert "B.Tech / B.E." in extract_education(text)


def test_docx_bytes_extraction():
    doc = Document()
    doc.add_paragraph("Candidate Resume: Python, NLP, FastAPI, Docker, 3 years experience.")
    buf = io.BytesIO()
    doc.save(buf)
    extracted = extract_text_from_bytes("candidate.docx", buf.getvalue())
    assert "FastAPI" in extracted
    assert "NLP" in extracted


def test_tfidf_ranking_orders_strongest_match_first():
    jd = "Looking for a Python ML Engineer with scikit-learn, NLP, RAG, FastAPI, and Docker."
    candidates = [
        {
            "name": "Frontend Candidate",
            "text": "2 years React TypeScript CSS UI developer building responsive Figma web pages.",
        },
        {
            "name": "ML Candidate",
            "text": "3 years Python Machine Learning NLP engineer using scikit-learn, RAG, FastAPI, and Docker.",
        },
    ]
    ranked = rank_resumes(jd, candidates, required_skills=["Python", "scikit-learn", "FastAPI"], min_experience_years=2)
    top = ranked["results"][0]
    bottom = ranked["results"][1]
    assert top["candidate_name"] == "ML Candidate"
    assert top["composite_score"] > bottom["composite_score"]
    assert "Python" in top["matched_skills"]
    assert "scikit-learn" in bottom["missing_skills"]


def test_api_screen_text_files_and_export():
    samples = client.get("/api/samples").json()
    jd = samples["job_descriptions"]["ml_genai_engineer"]["description"]

    res = client.post(
        "/api/screen/text",
        json={
            "job_description": jd,
            "required_skills": ["Python", "scikit-learn", "RAG"],
            "min_experience_years": 2,
            "resumes": [{"name": r["name"], "text": r["text"]} for r in samples["resumes"]],
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["results"][0]["candidate_name"] == "Aarav Sharma"
    assert body["results"][0]["ai_evaluation"]["provider"] == "local-nlp"
    assert len(body["results"][0]["ai_evaluation"]["interview_questions"]) == 3

    # Also test multipart file upload endpoint with TXT & DOCX files
    doc = Document()
    doc.add_paragraph("Python NLP scikit-learn RAG FastAPI Docker 3 years experience B.Tech")
    docx_buf = io.BytesIO()
    doc.save(docx_buf)

    upload_res = client.post(
        "/api/screen/files",
        data={"job_description": jd, "required_skills": "Python,RAG", "min_experience_years": "2"},
        files=[
            ("files", ("alice_ml.docx", docx_buf.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")),
            ("files", ("bob_ui.txt", b"React JavaScript HTML CSS frontend designer 1 year experience", "text/plain")),
        ],
    )
    assert upload_res.status_code == 200
    assert upload_res.json()["results"][0]["filename"] == "alice_ml.docx"

    csv_res = client.post(
        "/api/screen/export",
        json={
            "job_description": jd,
            "required_skills": ["Python"],
            "min_experience_years": 1,
            "resumes": [{"name": "Aarav Sharma", "text": samples["resumes"][0]["text"]}],
        },
    )
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]
    assert "Aarav Sharma" in csv_res.text
