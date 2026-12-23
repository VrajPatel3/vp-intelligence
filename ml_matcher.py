
import re
import numpy as np

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


# ============================================================
# SKILL IMPORTANCE WEIGHTS
# ============================================================

SKILL_WEIGHTS = {
    # Programming Languages
    "python": 3,
    "java": 2,
    "javascript": 2,
    "c": 2,
    "c++": 2,
    "c#": 2,
    "sql": 2,

    # AI & Machine Learning
    "artificial intelligence": 3,
    "machine learning": 3,
    "deep learning": 3,
    "natural language processing": 3,
    "computer vision": 3,
    "pytorch": 3,
    "tensorflow": 3,
    "keras": 2,
    "scikit-learn": 3,
    "generative ai": 3,
    "large language models": 3,
    "prompt engineering": 3,
    "retrieval-augmented generation": 3,
    "reinforcement learning": 3,
    "neural networks": 3,

    # Data Science & Analytics
    "pandas": 2,
    "numpy": 2,
    "matplotlib": 1,
    "plotly": 1,
    "statistics": 2,
    "data analysis": 2,
    "data science": 3,
    "power bi": 2,
    "tableau": 2,
    "excel": 1,

    # Cloud & DevOps
    "aws": 2,
    "azure": 2,
    "google cloud": 2,
    "docker": 2,
    "kubernetes": 2,
    "linux": 1,
    "cuda": 2,

    # Web Development
    "html": 1,
    "css": 1,
    "react": 2,
    "node.js": 2,
    "rest apis": 2,

    # Tools & Professional Skills
    "git": 1,
    "github": 1,
    "nosql": 2,
    "automation": 2,
    "research": 2,

    # Additional AI skills
    "transformers": 3,
    "seaborn": 1,
    "streamlit": 2,
}


# ============================================================
# SKILL ALIASES / NORMALIZATION
# ============================================================

SKILL_ALIASES = {
    "ml": "machine learning",
    "ai": "artificial intelligence",
    "nlp": "natural language processing",
    "llm": "large language models",
    "llms": "large language models",
    "sklearn": "scikit-learn",
    "scikit learn": "scikit-learn",
    "gen ai": "generative ai",
    "genai": "generative ai",
    "rag": "retrieval-augmented generation",
    "cpp": "c++",
    "js": "javascript",
    "c sharp": "c#",
    "gcp": "google cloud",
    "amazon web services": "aws",
    "microsoft azure": "azure",
    "nodejs": "node.js",
    "no sql": "nosql",
    "rest api": "rest apis",
    "restful api": "rest apis",
    "react.js": "react",
    "statistical analysis": "statistics",
    "microsoft excel": "excel",
}


# ============================================================
# TEXT PROCESSING
# ============================================================

def clean_text(text):
    """Convert input into safe, normalized text."""

    if text is None:
        return ""

    return str(text).strip().lower()


def normalize_skill(skill):
    """Convert skill aliases into canonical names."""

    skill = clean_text(skill)

    return SKILL_ALIASES.get(skill, skill)


def contains_skill(text, skill):
    """Check whether a skill appears as a complete phrase."""

    text = clean_text(text)
    skill = clean_text(skill)

    if not text or not skill:
        return False

    pattern = r"(?<!\w)" + re.escape(skill) + r"(?!\w)"

    return bool(re.search(pattern, text))


# ============================================================
# SKILL EXTRACTION
# ============================================================

def extract_skills(text):
    """Extract recognized skills using canonical names."""

    text = clean_text(text)

    if not text:
        return []

    found_skills = set()

    # Check canonical skill names
    for skill in SKILL_WEIGHTS:

        if contains_skill(text, skill):
            found_skills.add(skill)

    # Check aliases
    for alias, canonical in SKILL_ALIASES.items():

        if contains_skill(text, alias):
            found_skills.add(canonical)

    return sorted(found_skills)


# ============================================================
# WEIGHTED SKILL MATCHING
# ============================================================

def calculate_skill_score(candidate_profile, job_description):
    """
    Calculate weighted skill overlap.

    Returns a score between 0 and 1.
    """

    candidate_skills = extract_skills(candidate_profile)

    job_skills = extract_skills(job_description)

    if not job_skills:
        return 0.0

    matched_skills = set(candidate_skills) & set(job_skills)

    total_job_weight = sum(
        SKILL_WEIGHTS[skill]
        for skill in job_skills
    )

    matched_weight = sum(
        SKILL_WEIGHTS[skill]
        for skill in matched_skills
    )

    if total_job_weight == 0:
        return 0.0

    return matched_weight / total_job_weight


# ============================================================
# TF-IDF TEXT SIMILARITY
# ============================================================

def calculate_similarity(candidate_profile, job_descriptions):
    """
    Calculate pure TF-IDF text similarity.

    Skill overlap is calculated separately in app.py.

    Returns a NumPy array of scores between 0 and 1.
    """

    candidate_profile = clean_text(candidate_profile)

    job_descriptions = [
        clean_text(description)
        for description in job_descriptions
    ]

    if not job_descriptions:
        return np.array([], dtype=float)

    if not candidate_profile:
        return np.zeros(len(job_descriptions))

    all_text = job_descriptions + [candidate_profile]

    try:

        vectorizer = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2),
            sublinear_tf=True,
        )

        tfidf_matrix = vectorizer.fit_transform(all_text)

        text_scores = cosine_similarity(
            tfidf_matrix[-1],
            tfidf_matrix[:-1],
        )[0]

    except ValueError:

        text_scores = np.zeros(len(job_descriptions))

    return np.clip(text_scores, 0, 1)
