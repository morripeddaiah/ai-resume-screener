"""FastAPI server for the AI Resume Screening System."""

from __future__ import annotations

import csv
import io
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, Response, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.genai_summary import generate_candidate_insights
from app.nlp_ranker import rank_resumes
from app.parser import extract_text_from_bytes
from app.samples import SAMPLE_JOB_DESCRIPTIONS, SAMPLE_RESUMES

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"

app = FastAPI(
    title="TalentLens AI — Resume Screening System",
    description="NLP & scikit-learn resume ranker with skill-gap analysis and GenAI candidate fit summaries.",
    version="1.0.0",
)

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


class TextResumeItem(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    text: str = Field(..., min_length=20)


class ScreenTextRequest(BaseModel):
    job_description: str = Field(..., min_length=20)
    required_skills: list[str] = Field(default_factory=list)
    min_experience_years: float = Field(default=0.0, ge=0.0, le=40.0)
    resumes: list[TextResumeItem] = Field(..., min_length=1)


def _enrich_with_ai_summaries(ranked_payload: dict, job_description: str) -> dict:
    for item in ranked_payload["results"]:
        item["ai_evaluation"] = generate_candidate_insights(item, job_description)
    return ranked_payload


def _parse_skills_csv(raw: Optional[str]) -> list[str]:
    if not raw:
        return []
    return [part.strip() for part in raw.split(",") if part.strip()]


@app.get("/", include_in_schema=False)
def serve_ui() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/samples")
def get_samples() -> dict:
    return {
        "job_descriptions": SAMPLE_JOB_DESCRIPTIONS,
        "resumes": SAMPLE_RESUMES,
    }


@app.post("/api/screen/text")
def screen_text_resumes(payload: ScreenTextRequest) -> dict:
    candidates = [{"name": r.name, "filename": r.name, "text": r.text} for r in payload.resumes]
    ranked = rank_resumes(
        job_description=payload.job_description,
        candidates=candidates,
        required_skills=payload.required_skills,
        min_experience_years=payload.min_experience_years,
    )
    return _enrich_with_ai_summaries(ranked, payload.job_description)


@app.post("/api/screen/files")
async def screen_uploaded_resumes(
    job_description: str = Form(..., min_length=20),
    required_skills: str = Form(default=""),
    min_experience_years: float = Form(default=0.0),
    files: list[UploadFile] = File(...),
) -> dict:
    if not files:
        raise HTTPException(status_code=400, detail="Please upload at least one resume file.")

    candidates: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []

    for upload in files:
        filename = upload.filename or "resume.txt"
        raw_bytes = await upload.read()
        try:
            extracted = extract_text_from_bytes(filename, raw_bytes)
            if len(extracted.strip()) < 20:
                skipped.append({"filename": filename, "reason": "Insufficient extractable text"})
                continue
            display_name = Path(filename).stem.replace("_", " ").replace("-", " ").title()
            candidates.append({"name": display_name, "filename": filename, "text": extracted})
        except ValueError as exc:
            skipped.append({"filename": filename, "reason": str(exc)})

    if not candidates:
        raise HTTPException(
            status_code=400,
            detail=f"No valid resumes could be parsed. Errors: {skipped}",
        )

    ranked = rank_resumes(
        job_description=job_description,
        candidates=candidates,
        required_skills=_parse_skills_csv(required_skills),
        min_experience_years=max(0.0, min_experience_years),
    )
    ranked["skipped_files"] = skipped
    return _enrich_with_ai_summaries(ranked, job_description)


@app.post("/api/screen/export")
def export_screening_csv(payload: ScreenTextRequest) -> Response:
    candidates = [{"name": r.name, "filename": r.name, "text": r.text} for r in payload.resumes]
    ranked = rank_resumes(
        job_description=payload.job_description,
        candidates=candidates,
        required_skills=payload.required_skills,
        min_experience_years=payload.min_experience_years,
    )
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "Rank",
            "Candidate",
            "CompositeScore",
            "Tier",
            "TFIDFCosine",
            "SkillCoveragePct",
            "ExperienceYears",
            "MatchedSkills",
            "MissingSkills",
        ]
    )
    for row in ranked["results"]:
        writer.writerow(
            [
                row["rank"],
                row["candidate_name"],
                row["composite_score"],
                row["tier"],
                row["tfidf_cosine"],
                row["skill_coverage_pct"],
                row["experience_years"] if row["experience_years"] is not None else "",
                "; ".join(row["matched_skills"]),
                "; ".join(row["missing_skills"]),
            ]
        )
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="resume_screening_results.csv"'},
    )
