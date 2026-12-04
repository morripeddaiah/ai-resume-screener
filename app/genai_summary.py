"""Generative AI candidate fit summaries with deterministic offline fallback."""

from __future__ import annotations

import json
import os
from typing import Any

import httpx


def _local_fit_evaluation(candidate: dict[str, Any], job_description: str) -> dict[str, Any]:
    """Synthesize a structured recruiter summary without requiring an external LLM key."""
    name = candidate["candidate_name"]
    score = candidate["composite_score"]
    matched = candidate["matched_skills"]
    missing = candidate["missing_skills"]
    exp = candidate["experience_years"]
    overlap = candidate["top_overlap_terms"]

    exp_phrase = f"{exp:g}+ years of stated experience" if exp is not None else "project-based experience"
    matched_preview = ", ".join(matched[:5]) if matched else "general domain keywords"

    if score >= 75:
        verdict = f"{name} is a strong fit ({score}%) with {exp_phrase} and high alignment on {matched_preview}."
    elif score >= 50:
        verdict = f"{name} is a moderate fit ({score}%) showing alignment on {matched_preview}, though key requirements remain unverified."
    else:
        verdict = f"{name} currently scores low ({score}%) against this role due to limited overlap with core requirements."

    strengths = []
    if matched:
        strengths.append(f"Demonstrates {len(matched)} target skills: {', '.join(matched[:6])}.")
    if overlap:
        strengths.append(f"Strong contextual overlap in JD terminology ({', '.join(overlap[:5])}).")
    if candidate["education"]:
        strengths.append(f"Relevant academic credentials detected: {', '.join(candidate['education'])}.")
    if not strengths:
        strengths.append("Readable resume structure suitable for entry-level or adjacent role evaluation.")

    gaps = []
    if missing:
        gaps.append(f"Missing or unmentioned target skills: {', '.join(missing[:6])}.")
    else:
        gaps.append("No major skill gaps detected against the parsed job description.")

    questions: list[str] = []
    if matched:
        questions.append(
            f"Walk me through a production or academic project where you applied {matched[0]}"
            + (f" alongside {matched[1]}." if len(matched) > 1 else ".")
        )
    if missing:
        questions.append(
            f"This role requires {missing[0]}. What hands-on exposure or transferable experience do you have?"
        )
    questions.append(
        "What measurable impact (latency, accuracy, cost, or user scale) did your most complex project achieve?"
    )
    if len(questions) < 3:
        questions.append(
            "How would you monitor, test, and scale this system when moving from prototype to production traffic?"
        )

    return {
        "provider": "local-nlp",
        "fit_summary": verdict,
        "strengths": strengths,
        "gaps": gaps,
        "interview_questions": questions[:3],
    }


def generate_candidate_insights(candidate: dict[str, Any], job_description: str) -> dict[str, Any]:
    """
    Generate an AI fit summary and tailored interview questions.
    Uses Gemini API if GEMINI_API_KEY is configured; otherwise falls back cleanly to local NLP synthesis.
    """
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return _local_fit_evaluation(candidate, job_description)

    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    prompt = (
        "You are a technical recruiter assistant. Given the job description and parsed candidate metrics, "
        "return ONLY valid JSON with keys: fit_summary (string, 2 sentences), strengths (list of 2-3 strings), "
        "gaps (list of 1-2 strings), interview_questions (list of 3 strings).\n\n"
        f"Job Description:\n{job_description[:1800]}\n\n"
        f"Candidate: {candidate['candidate_name']}\n"
        f"Composite Score: {candidate['composite_score']}%\n"
        f"Matched Skills: {', '.join(candidate['matched_skills'])}\n"
        f"Missing Skills: {', '.join(candidate['missing_skills'])}\n"
        f"Experience Years: {candidate['experience_years']}\n"
    )

    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        resp = httpx.post(
            url,
            params={"key": api_key},
            json={
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"responseMimeType": "application/json", "temperature": 0.3},
            },
            timeout=15.0,
        )
        resp.raise_for_status()
        raw_text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
        parsed = json.loads(raw_text)
        return {
            "provider": f"gemini:{model}",
            "fit_summary": str(parsed.get("fit_summary", "")).strip(),
            "strengths": list(parsed.get("strengths", []))[:3],
            "gaps": list(parsed.get("gaps", []))[:3],
            "interview_questions": list(parsed.get("interview_questions", []))[:3],
        }
    except Exception:
        return _local_fit_evaluation(candidate, job_description)
