"""Built-in sample job descriptions and candidate resumes for instant testing."""

SAMPLE_JOB_DESCRIPTIONS = {
    "ml_genai_engineer": {
        "title": "ML & Generative AI Engineer",
        "min_experience_years": 2.0,
        "required_skills": ["Python", "scikit-learn", "NLP", "Generative AI", "RAG", "FastAPI", "Docker"],
        "description": (
            "We are hiring an ML & Generative AI Engineer with 2+ years of experience building "
            "production NLP and LLM applications. Core requirements include Python, scikit-learn, "
            "TF-IDF/embedding pipelines, RAG (Retrieval-Augmented Generation) with vector databases "
            "(FAISS or ChromaDB), FastAPI REST APIs, Pytest, SQL, and Docker deployment."
        ),
    },
    "backend_python": {
        "title": "Senior Python Backend Engineer",
        "min_experience_years": 3.0,
        "required_skills": ["Python", "FastAPI", "PostgreSQL", "Redis", "Docker", "REST API", "Pytest"],
        "description": (
            "Seeking a Python Backend Engineer with 3+ years of experience designing scalable REST APIs "
            "using FastAPI or Django, PostgreSQL, Redis caching, Docker, CI/CD, and automated Pytest suites."
        ),
    },
}

SAMPLE_RESUMES = [
    {
        "name": "Aarav Sharma",
        "filename": "aarav_sharma_ml_genai.txt",
        "text": (
            "Aarav Sharma — ML & Generative AI Engineer\n"
            "Summary: 3 years of experience building NLP pipelines, RAG chatbots, and FastAPI microservices.\n"
            "Education: B.Tech in Computer Science\n"
            "Skills: Python, scikit-learn, NLP, TF-IDF, Generative AI, LLM, RAG, FAISS, ChromaDB, "
            "FastAPI, Docker, PyTorch, SQL, PostgreSQL, Pytest, Git, REST API.\n"
            "Experience:\n"
            "- Built an enterprise RAG document assistant using vector databases, embeddings, and FastAPI.\n"
            "- Deployed scikit-learn classification and ranking models in Docker containers with CI/CD.\n"
            "Projects: AI Resume Screener, Credit Card Fraud Classifier."
        ),
    },
    {
        "name": "Priya Nair",
        "filename": "priya_nair_data_analyst.txt",
        "text": (
            "Priya Nair — Data Analyst\n"
            "Summary: 2 years of experience in BI reporting, SQL analytics, and Python data cleaning.\n"
            "Education: B.Sc in Statistics\n"
            "Skills: Python, Pandas, NumPy, SQL, Data Visualization, Tableau, scikit-learn, Git.\n"
            "Experience:\n"
            "- Created executive dashboards and ran regression analysis in Python and scikit-learn.\n"
            "- Automated weekly ETL pipelines using SQL and Pandas.\n"
            "Projects: Customer Churn Dashboard, Sales Forecasting."
        ),
    },
    {
        "name": "Rohan Verma",
        "filename": "rohan_verma_backend.txt",
        "text": (
            "Rohan Verma — Backend Python Developer\n"
            "Summary: 3.5 years of experience architecting high-throughput REST APIs.\n"
            "Education: MCA\n"
            "Skills: Python, FastAPI, Django, PostgreSQL, Redis, Docker, Kubernetes, Pytest, REST API, CI/CD, Git.\n"
            "Experience:\n"
            "- Built payment and booking APIs with FastAPI, PostgreSQL, and Redis caching.\n"
            "- Improved API test coverage to 92% using Pytest and GitHub Actions.\n"
            "Projects: E-Commerce Checkout Engine."
        ),
    },
    {
        "name": "Sneha Kulkarni",
        "filename": "sneha_kulkarni_frontend.txt",
        "text": (
            "Sneha Kulkarni — Frontend Developer\n"
            "Summary: 1.5 years of experience crafting responsive React and TypeScript interfaces.\n"
            "Education: B.E. in Information Technology\n"
            "Skills: JavaScript, TypeScript, React, Node.js, Git, Data Visualization.\n"
            "Experience:\n"
            "- Developed interactive analytics web dashboards in React and TypeScript.\n"
            "Projects: Portfolio Builder, Real-time Expense UI."
        ),
    },
]
