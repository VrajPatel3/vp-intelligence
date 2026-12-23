
import re


# --------------------------------------------------
# SKILL DATABASE
# --------------------------------------------------

SKILL_DATABASE = {

    "Programming Languages": {
        "Python": ["python"],
        "Java": ["java"],
        "JavaScript": ["javascript", "js"],
        "C": ["c"],
        "C++": ["c++", "cpp"],
        "C#": ["c#", "c sharp"],
        "SQL": ["sql"],
    },

    "AI & Machine Learning": {
        "Artificial Intelligence": [
            "artificial intelligence",
            "ai technology",
            "ai",
        ],
        "Machine Learning": [
            "machine learning",
            "ml",
        ],
        "Deep Learning": [
            "deep learning",
        ],
        "Natural Language Processing": [
            "natural language processing",
            "nlp",
        ],
        "Computer Vision": [
            "computer vision",
            "visual recognition",
            "image recognition",
        ],
        "PyTorch": [
            "pytorch",
        ],
        "TensorFlow": [
            "tensorflow",
        ],
        "Keras": [
            "keras",
        ],
        "Scikit-learn": [
            "scikit-learn",
            "scikit learn",
            "sklearn",
        ],
        "Generative AI": [
            "generative ai",
            "gen ai",
            "genai",
            "generative artificial intelligence",
        ],
        "Large Language Models": [
            "large language models",
            "large language model",
            "llms",
            "llm",
        ],
        "Prompt Engineering": [
            "prompt engineering",
        ],
        "Retrieval-Augmented Generation": [
            "retrieval-augmented generation",
            "retrieval augmented generation",
            "rag",
        ],
        "Reinforcement Learning": [
            "reinforcement learning",
        ],
        "Neural Networks": [
            "neural networks",
            "neural network",
        ],
    },

    "Data Science & Analytics": {
        "Pandas": ["pandas"],
        "NumPy": ["numpy"],
        "Matplotlib": ["matplotlib"],
        "Plotly": ["plotly"],
        "Statistics": ["statistics", "statistical analysis"],
        "Data Analysis": ["data analysis"],
        "Data Science": ["data science"],
        "Power BI": ["power bi"],
        "Tableau": ["tableau"],
        "Excel": ["excel", "microsoft excel"],
    },

    "Cloud & DevOps": {
        "AWS": ["aws", "amazon web services"],
        "Azure": ["azure", "microsoft azure"],
        "Google Cloud": ["google cloud", "gcp"],
        "Docker": ["docker"],
        "Kubernetes": ["kubernetes"],
        "Linux": ["linux"],
        "CUDA": ["cuda"],
    },

    "Web Development": {
        "HTML": ["html"],
        "CSS": ["css"],
        "React": ["react", "react.js"],
        "Node.js": ["node.js", "nodejs"],
        "REST APIs": ["rest api", "rest apis", "restful api"],
    },

    "Tools & Professional Skills": {
        "Git": ["git"],
        "GitHub": ["github"],
        "NoSQL": ["nosql", "no sql"],
        "Automation": ["automation"],
        "Research": ["research"],
    },
}


# --------------------------------------------------
# RESUME SECTION HEADINGS
# --------------------------------------------------

SECTION_HEADINGS = {
    "Experience": [
        "experience",
        "work experience",
        "professional experience",
        "employment history",
    ],

    "Projects": [
        "projects",
        "personal projects",
        "academic projects",
        "technical projects",
    ],

    "Education": [
        "education",
        "academic background",
        "educational background",
    ],

    "Certifications": [
        "certifications",
        "certificates",
        "licenses and certifications",
    ],
}


# --------------------------------------------------
# TEXT CLEANING
# --------------------------------------------------

def clean_text(text):

    if not isinstance(text, str):
        return ""

    return text.lower().strip()


# --------------------------------------------------
# PHRASE DETECTION
# --------------------------------------------------

def contains_phrase(text, phrase):

    text = clean_text(text)
    phrase = clean_text(phrase)

    if not text or not phrase:
        return False

    pattern = (
        r"(?<!\w)"
        + re.escape(phrase)
        + r"(?!\w)"
    )

    return re.search(pattern, text) is not None


# --------------------------------------------------
# EXTRACT SKILLS
# --------------------------------------------------

def extract_skills(text):

    text = clean_text(text)

    if not text:
        return []

    found_skills = set()

    for category in SKILL_DATABASE.values():

        for skill_name, aliases in category.items():

            for alias in aliases:

                if contains_phrase(text, alias):

                    found_skills.add(skill_name)
                    break

    return sorted(found_skills)


# --------------------------------------------------
# EXTRACT SKILLS BY CATEGORY
# --------------------------------------------------

def extract_skills_by_category(text):

    text = clean_text(text)

    if not text:
        return {}

    categorized_skills = {}

    for category_name, category_skills in SKILL_DATABASE.items():

        found_in_category = []

        for skill_name, aliases in category_skills.items():

            for alias in aliases:

                if contains_phrase(text, alias):

                    found_in_category.append(skill_name)
                    break

        if found_in_category:

            categorized_skills[category_name] = sorted(
                found_in_category
            )

    return categorized_skills


# --------------------------------------------------
# IDENTIFY RESUME SECTIONS
# --------------------------------------------------

def identify_resume_sections(text):

    text = clean_text(text)

    if not text:
        return []

    found_sections = []

    for section_name, headings in SECTION_HEADINGS.items():

        for heading in headings:

            pattern = (
                rf"(?im)^\s*{re.escape(heading)}"
                rf"\s*:?\s*$"
            )

            if re.search(pattern, text):

                found_sections.append(section_name)
                break

    return found_sections


# --------------------------------------------------
# COMPLETE RESUME ANALYSIS
# --------------------------------------------------

def analyze_resume(text):

    skills = extract_skills(text)

    categorized_skills = extract_skills_by_category(text)

    resume_sections = identify_resume_sections(text)

    return {
        "skills": skills,
        "categorized_skills": categorized_skills,
        "total_skills": len(skills),
        "total_categories": len(categorized_skills),
        "resume_sections": resume_sections,
    }


# --------------------------------------------------
# TESTING
# --------------------------------------------------

if __name__ == "__main__":

    sample_resume = """
    Computer Science Student

    EXPERIENCE
    AI Research Intern

    PROJECTS
    Developed projects using ML, NLP, LLMs,
    Sklearn, Computer Vision, GenAI and RAG.

    Used Python, SQL, Pandas and NumPy.
    """

    results = analyze_resume(sample_resume)

    print("\nRESUME ANALYSIS")
    print("----------------------------")

    print("\nRecognized Skills:")

    for skill in results["skills"]:
        print("-", skill)

    print("\nSkills by Category:")

    for category, skills in results["categorized_skills"].items():

        print(f"\n{category}:")

        for skill in skills:
            print("-", skill)

    print("\nResume Sections:")

    for section in results["resume_sections"]:
        print("-", section)

    print("\nTotal Skills:", results["total_skills"])
    print("Total Categories:", results["total_categories"])
