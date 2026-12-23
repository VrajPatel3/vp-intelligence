# VP Intelligence | AI Career Intelligence
🚀 **Live Demo:** [Launch VP Intelligence](https://vp-intelligence.streamlit.app/)

An interactive AI career intelligence platform that analyzes internship opportunities, identifies in-demand technical skills, evaluates candidate-job compatibility, and highlights skill gaps.

## Overview

VP Intelligence helps students explore the AI and technology internship market through job analysis, skill extraction, matching, and interactive market insights.

## Features

- **Job Market Analysis:** Explore internship listings and identify frequently requested skills.
- **Skill Extraction:** Identify technical skills across programming, AI/ML, data science, cloud, and other categories.
- **Resume Analysis:** Extract skills and relevant sections from uploaded resumes.
- **Job Matching:** Compare candidate profiles with internship descriptions using weighted skill matching and TF-IDF text similarity.
- **Skill Gap Analysis:** Identify skills requested by employers that are missing from a candidate profile.
- **Explainable Recommendations:** Understand why a job matches a candidate and which skills could improve compatibility.
- **Job Recommendations:** Discover opportunities based on candidate profiles.
- **Application Tracker:** Save opportunities and track application statuses.
- **Interactive Dashboard:** Explore job-market insights and analytics.
- **Career Reports:** Export useful findings from the platform.

## Technology Stack

- Python
- Streamlit
- Pandas
- NumPy
- Scikit-learn
- TF-IDF and Cosine Similarity
- Plotly
- SQLite
- REST APIs

## Project Structure

```text
job-market-intelligence/
│
├── app.py
├── skill_extractor.py
├── ml_matcher.py
├── ai_jobs_api.py
├── usajobs_api.py
├── requirements.txt
├── README.md
│
└── data/
    └── sample_jobs.csv
```

## Installation

1. Clone the repository:

```bash
git clone https://github.com/VrajPatel3/vp-intelligence.git
```

2. Navigate into the project folder:

```bash
cd job-market-intelligence
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Run the application:

```bash
streamlit run app.py
```

## Matching Methodology

The platform combines weighted technical skill matching with TF-IDF text similarity to estimate how closely a candidate profile aligns with a job description.

These scores are experimental compatibility indicators, not predictions of hiring outcomes.

## Project Status

Core features implemented, tested, and deployed publicly on Streamlit Community Cloud.

## Author

Developed as a personal AI and data science portfolio project.