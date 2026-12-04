"""NLP skill extraction and scikit-learn TF-IDF cosine ranking engine."""

from __future__ import annotations

import re
from typing import Any, Optional

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.parser import extract_education, extract_experience_years

# Canonical skill -> accepted surface aliases
SKILL_ALIASES: dict[str, list[str]] = {
    "Python": ["python"],
    "SQL": ["sql", "mysql", "sqlite"],
    "PostgreSQL": ["postgresql", "postgres"],
    "FastAPI": ["fastapi"],
    "Flask": ["flask"],
    "Django": ["django"],
    "scikit-learn": ["scikit-learn", "sklearn", "scikit learn"],
    "Machine Learning": ["machine learning", "ml"],
    "Deep Learning": ["deep learning", "dl"],
    "NLP": ["nlp", "natural language processing", "spacy", "nltk", "tf-idf", "tfidf"],
    "Generative AI": ["generative ai", "genai", "gen ai", "llm", "llms", "large language model", "large language models"],
    "RAG": ["rag", "retrieval augmented generation", "retrieval-augmented generation"],
    "LangChain": ["langchain"],
    "PyTorch": ["pytorch", "torch"],
    "TensorFlow": ["tensorflow", "keras"],
    "Pandas": ["pandas"],
    "NumPy": ["numpy"],
    "Docker": ["docker", "containers"],
    "Kubernetes": ["kubernetes", "k8s"],
    "AWS": ["aws", "amazon web services"],
    "GCP": ["gcp", "google cloud"],
    "Azure": ["azure"],
    "Git": ["git", "github", "gitlab"],
    "REST API": ["rest api", "restful", "rest apis"],
    "JavaScript": ["javascript", "js"],
    "TypeScript": ["typescript", "ts"],
    "React": ["react", "reactjs", "react.js"],
    "Node.js": ["node.js", "nodejs", "node js"],
    "Java": ["java"],
    "C++": ["c++"],
    "Vector Database": ["vector database", "vector db", "chromadb", "chroma", "faiss", "pinecone", "qdrant"],
    "Redis": ["redis"],
    "MongoDB": ["mongodb", "mongo"],
    "CI/CD": ["ci/cd", "github actions", "jenkins"],
    "Pytest": ["pytest", "unit testing"],
    "Streamlit": ["streamlit"],
    "Data Visualization": ["matplotlib", "seaborn", "plotly", "power bi", "tableau", "chart.js"],
}

SECTION_KEYWORDS = ("experience", "projects", "skills", "education", "summary", "certifications")


def _build_skill_pattern(alias: str) -> re.Pattern[str]:
    escaped = re.escape(alias.lower())
    return re.compile(rf"(?<![a-z0-9]){escaped}(?![a-z0-9])", re.IGNORECASE)


_COMPILED_ALIASES: dict[str, list[re.Pattern[str]]] = {
    canonical: [_build_skill_pattern(a) for a in aliases]
    for canonical, aliases in SKILL_ALIASES.items()
}


def extract_skills(text: str, extra_skills: Optional[list[str]] = None) -> list[str]:
    """Extract canonical technical skills present in text, plus any custom skills."""
    found: list[str] = []
    for canonical, patterns in _COMPILED_ALIASES.items():
        if any(p.search(text) for p in patterns):
            found.append(canonical)

    if extra_skills:
        lower_existing = {s.lower() for s in found}
        for raw in extra_skills:
            skill = raw.strip()
            if not skill or skill.lower() in lower_existing:
                continue
            if _build_skill_pattern(skill).search(text):
                found.append(skill)
                lower_existing.add(skill.lower())

    return found


def _top_overlap_terms(
    vectorizer: TfidfVectorizer,
    jd_vec: Any,
    resume_vec: Any,
    limit: int = 8,
) -> list[str]:
    """Return highest-weighted shared TF-IDF terms/bigrams explaining the match."""
    feature_names = vectorizer.get_feature_names_out()
    overlap = jd_vec.multiply(resume_vec).toarray()[0]
    scored = [(feature_names[idx], float(val)) for idx, val in enumerate(overlap) if val > 0]
    scored.sort(key=lambda item: item[1], reverse=True)
    return [term for term, _ in scored[:limit]]


def _section_completeness(text: str) -> float:
    lower = text.lower()
    hits = sum(1 for sec in SECTION_KEYWORDS if sec in lower)
    return min(hits / 4.0, 1.0)


def rank_resumes(
    job_description: str,
    candidates: list[dict[str, str]],
    required_skills: Optional[list[str]] = None,
    min_experience_years: float = 0.0,
) -> dict[str, Any]:
    """
    Rank candidate resumes against a job description using TF-IDF cosine similarity,
    skill coverage, and experience/completeness signals.
    """
    if not job_description.strip():
        raise ValueError("Job description cannot be empty.")
    if not candidates:
        raise ValueError("At least one candidate resume must be provided.")

    custom_skills = [s.strip() for s in (required_skills or []) if s.strip()]
    jd_skills = extract_skills(job_description, extra_skills=custom_skills)

    # Merge explicit required skills with skills extracted from the JD
    target_skills: list[str] = list(jd_skills)
    target_lower = {s.lower() for s in target_skills}
    for skill in custom_skills:
        if skill.lower() not in target_lower:
            target_skills.append(skill)
            target_lower.add(skill.lower())

    corpus = [job_description] + [c["text"] for c in candidates]
    vectorizer = TfidfVectorizer(
        stop_words="english",
        ngram_range=(1, 2),
        sublinear_tf=True,
        max_features=5000,
    )
    tfidf_matrix = vectorizer.fit_transform(corpus)
    jd_vec = tfidf_matrix[0:1]
    resume_vecs = tfidf_matrix[1:]
    similarities = cosine_similarity(jd_vec, resume_vecs)[0]

    ranked: list[dict[str, Any]] = []
    for idx, candidate in enumerate(candidates):
        res_text = candidate["text"]
        cosine_val = float(similarities[idx])
        candidate_skills = extract_skills(res_text, extra_skills=custom_skills)
        cand_skill_lower = {s.lower() for s in candidate_skills}

        matched_skills = [s for s in target_skills if s.lower() in cand_skill_lower]
        missing_skills = [s for s in target_skills if s.lower() not in cand_skill_lower]
        skill_coverage = (len(matched_skills) / len(target_skills)) if target_skills else min(cosine_val / 0.45, 1.0)

        exp_years = extract_experience_years(res_text)
        education = extract_education(res_text)
        completeness = _section_completeness(res_text)

        if min_experience_years > 0:
            exp_ratio = min((exp_years or 0.0) / min_experience_years, 1.0)
        else:
            exp_ratio = 0.75 + (0.25 * completeness) if exp_years is not None else (0.5 + 0.5 * completeness)

        # Calibrated semantic score preserves rank order while yielding human-intuitive 0-100 percentages
        semantic_norm = min(cosine_val / 0.50, 1.0)
        composite = round((0.50 * semantic_norm + 0.35 * skill_coverage + 0.15 * exp_ratio) * 100, 1)
        composite = max(0.0, min(100.0, composite))

        if composite >= 75:
            tier = "Strong Match"
        elif composite >= 50:
            tier = "Moderate Match"
        else:
            tier = "Low Match"

        ranked.append(
            {
                "candidate_name": candidate["name"],
                "filename": candidate.get("filename", candidate["name"]),
                "composite_score": composite,
                "tier": tier,
                "tfidf_cosine": round(cosine_val, 4),
                "tfidf_similarity_pct": round(semantic_norm * 100, 1),
                "skill_coverage_pct": round(skill_coverage * 100, 1),
                "matched_skills": matched_skills,
                "missing_skills": missing_skills,
                "all_detected_skills": candidate_skills,
                "experience_years": exp_years,
                "education": education,
                "top_overlap_terms": _top_overlap_terms(vectorizer, jd_vec, resume_vecs[idx]),
                "char_count": len(res_text),
                "word_count": len(res_text.split()),
            }
        )

    ranked.sort(key=lambda item: (item["composite_score"], item["tfidf_cosine"]), reverse=True)
    for rank_idx, item in enumerate(ranked, start=1):
        item["rank"] = rank_idx

    return {
        "target_skills": target_skills,
        "candidate_count": len(ranked),
        "results": ranked,
    }
