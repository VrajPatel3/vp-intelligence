
import re
import sqlite3
from datetime import datetime
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from skill_extractor import extract_skills
from ml_matcher import calculate_similarity
from ai_jobs_api import fetch_ai_internships
from usajobs_api import fetch_jobs


# ============================================================
# 1. PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="VP Intelligence | AI Career Intelligence",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded",
)

BASE_DIR = Path(__file__).resolve().parent
SAMPLE_FILE = BASE_DIR / "data" / "sample_jobs.csv"
DATABASE_FILE = BASE_DIR / "vp_intelligence.db"


# ============================================================
# 2. CUSTOM DESIGN
# ============================================================

st.markdown(
    """
<style>
.stApp {
background: radial-gradient(circle at 0% 100%, rgba(217,70,239,.24), transparent 38%),
radial-gradient(circle at 100% 40%, rgba(59,130,246,.22), transparent 40%), #080718;
color: #f4f0ff;
}
[data-testid="stSidebar"] {
background: #0d0b24;
border-right: 1px solid #6d3fd1;
box-shadow: 0 0 30px rgba(168,85,247,.30);
}
section[data-testid="stSidebar"] div[style*="29px"], div[style*="24px"] {
text-shadow: 0 0 18px #a855f7;
}
h1, h2, h3 {color: #f7f2ff !important;}

.hero {
text-align: center;
padding: 36px 20px;
margin-bottom: 24px;
border-radius: 20px;
border: 1px solid #5b3fc4;
background: radial-gradient(ellipse at 50% 120%, rgba(217,70,239,.40), transparent 65%), #100e2e;
box-shadow: 0 0 40px rgba(139,92,246,.35);
}
.hero-logo {
font-size: 15px;
font-weight: 800;
letter-spacing: 5px;
color: #e879f9;
text-shadow: 0 0 14px #d946ef;
margin-bottom: 12px;
}
.hero-title {
font-size: clamp(32px, 5vw, 52px);
font-weight: 800;
line-height: 1.12;
margin-bottom: 12px;
background: linear-gradient(90deg, #ffffff, #e879f9, #60a5fa);
-webkit-background-clip: text;
-webkit-text-fill-color: transparent;
}
.hero-subtitle {
color: #c7c3f5;
font-size: 15px;
margin: auto;
max-width: 680px;
}
.section-label {
color: #e879f9;
font-size: 12px;
font-weight: 700;
letter-spacing: 2px;
text-transform: uppercase;
text-shadow: 0 0 12px #d946ef;
}
.muted {color: #b7aed0; font-size: 13px;}

.metric-card, .job-card, div[data-testid="stMetric"] {
background: linear-gradient(160deg, #181440, #100e2c);
border: 1px solid #5b3fc4;
border-radius: 15px;
padding: 18px;
margin-bottom: 10px;
box-shadow: 0 0 22px rgba(168,85,247,.28);
}
.metric-label {color: #b9b4ee; font-size: 12px; margin-bottom: 9px;}
.metric-value {color: #fff; font-size: 29px; font-weight: 800;}
.job-company {color: #e879f9; font-size: 12px; font-weight: 700; text-transform: uppercase;}
.job-title {color: #fff; font-size: 18px; font-weight: 700; margin: 5px 0;}

.stButton > button, .stDownloadButton > button, .stLinkButton > a {
background: linear-gradient(90deg, #d946ef, #7c4dff);
color: white !important;
border: none;
border-radius: 999px;
font-weight: 700;
box-shadow: 0 0 20px rgba(217,70,239,.50);
}
hr {border-color: #322a6b;}
footer {visibility: hidden;}
</style>
""",
    unsafe_allow_html=True,
)


# ============================================================
# 3. DATABASE: SAVED JOBS AND APPLICATION TRACKER
# ============================================================

def get_connection():
    return sqlite3.connect(DATABASE_FILE)


def initialize_database():
    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS saved_jobs (
                job_key TEXT PRIMARY KEY,
                company TEXT,
                job_title TEXT,
                location TEXT,
                job_url TEXT,
                source TEXT,
                status TEXT DEFAULT 'Interested',
                notes TEXT DEFAULT '',
                saved_at TEXT
            )
            """
        )


def save_job(job):
    job_key = str(
        job.get("job_url")
        or (
            str(job.get("company", ""))
            + "|"
            + str(job.get("job_title", ""))
            + "|"
            + str(job.get("location", ""))
        )
    )

    with get_connection() as connection:
        connection.execute(
            """
            INSERT OR IGNORE INTO saved_jobs
            (job_key, company, job_title, location, job_url, source,
             status, notes, saved_at)
            VALUES (?, ?, ?, ?, ?, ?, 'Interested', '', ?)
            """,
            (
                job_key,
                str(job.get("company", "")),
                str(job.get("job_title", "")),
                str(job.get("location", "")),
                str(job.get("job_url", "")),
                str(job.get("source", "")),
                datetime.now().strftime("%Y-%m-%d %H:%M"),
            ),
        )

    return job_key


def load_saved_jobs():
    with get_connection() as connection:
        return pd.read_sql_query(
            "SELECT * FROM saved_jobs ORDER BY saved_at DESC",
            connection,
        )


def update_saved_job(job_key, status, notes):
    with get_connection() as connection:
        connection.execute(
            """
            UPDATE saved_jobs
            SET status = ?, notes = ?
            WHERE job_key = ?
            """,
            (status, notes, job_key),
        )


initialize_database()


# ============================================================
# 4. DATA NORMALIZATION AND HELPER FUNCTIONS
# ============================================================

def safe_text(value):
    if value is None:
        return ""

    try:
        if pd.isna(value):
            return ""
    except (TypeError, ValueError):
        pass

    return str(value).strip()


def normalize_remote(value):
    """
    Normalize remote/work arrangement values.
    """

    if isinstance(value, bool):
        return "Remote" if value else "On-site"

    if value is None:
        return "Not specified"

    normalized = safe_text(value).lower()

    if not normalized:
        return "Not specified"

    if normalized in {
        "true", "yes", "1", "remote",
        "fully remote", "100% remote",
    }:
        return "Remote"

    if "hybrid" in normalized:
        return "Hybrid"

    if normalized in {
        "false", "no", "0",
        "onsite", "on-site", "on site",
        "in-person", "in person",
    }:
        return "On-site"

    if "remote" in normalized:
        return "Remote"

    if "on-site" in normalized or "onsite" in normalized:
        return "On-site"

    return "Not specified"


def get_first_available(job, keys, default=""):
    for key in keys:
        if key in job and job[key] is not None:
            value = job[key]

            try:
                if pd.isna(value):
                    continue
            except (TypeError, ValueError):
                pass

            if safe_text(value):
                return value

    return default


def classify_job(text):
    text = safe_text(text).lower()

    categories = {
        "AI / Machine Learning": [
            "machine learning",
            "deep learning",
            "artificial intelligence",
            " ai ",
            " ml ",
            "pytorch",
            "tensorflow",
        ],
        "Data Science / Analytics": [
            "data science",
            "data analyst",
            "analytics",
            "data analysis",
            "statistics",
        ],
        "AI Research": [
            "research",
            "researcher",
            "research assistant",
        ],
        "AI Product / Business": [
            "product",
            "growth",
            "business",
            "operations",
            "strategy",
            "program",
        ],
        "Automation / Applied AI": [
            "automation",
            "applied ai",
            "workflow",
            "agent",
        ],
    }

    padded_text = f" {text} "

    for category, keywords in categories.items():
        if any(keyword in padded_text for keyword in keywords):
            return category

    return "Other AI-Related Roles"


def normalize_job(job, source="Unknown"):
    if not isinstance(job, dict):
        job = dict(job)

    company = get_first_available(
        job,
        ["company", "Company", "Organization"],
        "Unknown company",
    )

    title = get_first_available(
        job,
        ["job_title", "title", "JobTitle", "position"],
        "Untitled role",
    )

    location = get_first_available(
        job,
        ["location", "Location", "city"],
        "Location not listed",
    )

    description = get_first_available(
        job,
        ["description", "job_description", "Description"],
        "",
    )

    skills = get_first_available(
        job,
        ["required_skills", "skills", "Requirements"],
        "",
    )

    url = get_first_available(
        job,
        ["apply_url", "url", "job_url", "URL"],
        "",
    )

    remote_value = None

    for remote_key in ["remote", "Remote", "work_type"]:
        if remote_key in job and job[remote_key] is not None:
            remote_value = job[remote_key]

            try:
                if pd.isna(remote_value):
                    remote_value = None
                    continue
            except (TypeError, ValueError):
                pass

            break

    if remote_value is None:
        remote_value = ""

    combined_text = " ".join(
        [
            safe_text(title),
            safe_text(description),
            safe_text(skills),
        ]
    )

    return {
        "company": safe_text(company),
        "job_title": safe_text(title),
        "location": safe_text(location),
        "required_skills": safe_text(skills),
        "description": safe_text(description),
        "job_url": safe_text(url),
        "remote": normalize_remote(remote_value),
        "source": source,
        "category": classify_job(combined_text),
    }


def get_job_skills(job):
    text = " ".join(
        [
            safe_text(job.get("required_skills")),
            safe_text(job.get("description")),
            safe_text(job.get("job_title")),
        ]
    )

    try:
        skills = extract_skills(text)

        if skills is None:
            return []

        if isinstance(skills, str):
            return list(
                dict.fromkeys(
                    item.strip()
                    for item in skills.split(",")
                    if item.strip()
                )
            )

        return list(
            dict.fromkeys(
                str(skill).strip()
                for skill in skills
                if str(skill).strip()
            )
        )

    except Exception:
        return []


def safe_similarity(profile_text, job_text):
    """
    Calculate pure TF-IDF text similarity.
    Returns a percentage between 0 and 100.
    """

    if not safe_text(profile_text) or not safe_text(job_text):
        return 0.0

    try:
        scores = calculate_similarity(
            profile_text,
            [job_text],
        )

        if scores is None or len(scores) == 0:
            return 0.0

        score = float(scores[0])

        score *= 100

        return max(0.0, min(100.0, score))

    except Exception as error:
        st.warning(f"Text similarity failed: {error}")
        return 0.0


def safe_contains(series, query):
    pattern = re.escape(query.strip())

    return series.fillna("").astype(str).str.contains(
        pattern,
        case=False,
        regex=True,
    )


# ============================================================
# 5. LOAD JOB DATA
# ============================================================

def load_sample_jobs():
    if not SAMPLE_FILE.exists():
        return pd.DataFrame()

    try:
        sample_df = pd.read_csv(SAMPLE_FILE)

        records = [
            normalize_job(row, "Sample Data")
            for row in sample_df.to_dict("records")
        ]

        return pd.DataFrame(records)

    except Exception as error:
        st.error(f"Could not load sample data: {error}")
        return pd.DataFrame()


def load_live_jobs():
    jobs = []
    errors = []

    try:
        ai_results = fetch_ai_internships()

        if isinstance(ai_results, dict):
            ai_results = ai_results.get(
                "jobs",
                ai_results.get("data", []),
            )

        if isinstance(ai_results, list):
            jobs.extend(
                normalize_job(item, "Artificial Intelligence Jobs")
                for item in ai_results
            )

    except Exception as error:
        errors.append(f"AI Jobs API: {error}")

    search_terms = [
        "artificial intelligence intern",
        "machine learning intern",
        "data science intern",
        "computer science intern",
        "research intern",
        "automation intern",
    ]

    for term in search_terms:
        try:
            results = fetch_jobs(
                keyword=term,
                internships_only=True,
                remote_only=False,
            )

            jobs.extend(
                normalize_job(item, "USAJOBS")
                for item in results
            )

        except Exception as error:
            errors.append(f"USAJOBS ({term}): {error}")

    if not jobs:
        return pd.DataFrame(), errors

    result = pd.DataFrame(jobs)

    result = result.drop_duplicates(
        subset=["company", "job_title", "location"],
        keep="first",
    )

    return result.reset_index(drop=True), errors


# ============================================================
# 6. SIDEBAR
# ============================================================

with st.sidebar:

    st.markdown(
        """
        <div style="text-align:center; padding:15px 0 22px 0;">
            <div style="font-size:29px; font-weight:800; color:#b995ff;">
                VP
            </div>
            <div style="font-size:11px; letter-spacing:4px; color:#aaa0bd;">
                INTELLIGENCE
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("---")

    st.markdown("### Platform")
    st.caption("AI Career Intelligence Dashboard")

    st.markdown("### Features")

    st.markdown(
        """
        - Live internship discovery
        - Career market analytics
        - Candidate skill intelligence
        - Internship matching
        - Skill-gap analysis
        - Resume analysis
        - Application tracking
        """
    )

    st.markdown("---")

    st.markdown("### Technology")

    st.caption(
        "Python · Streamlit · Pandas · Plotly · "
        "Scikit-learn · SQLite · REST APIs"
    )

    st.markdown("---")
    st.caption("VP Intelligence | Development Build")


# ============================================================
# 7. HERO SECTION
# ============================================================

st.markdown(
    """
    <div class="hero">
        <div class="hero-logo">VP INTELLIGENCE</div>
        <div class="hero-title">
            Discover opportunities.<br>Unlock your potential.
        </div>
        <div class="hero-subtitle">
            An AI-powered career intelligence platform for exploring
            opportunities, understanding market demand, and identifying
            your next career move.
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# 8. DATA SOURCE CONTROLS
# ============================================================

st.markdown(
    '<div class="section-label">Opportunity Explorer</div>',
    unsafe_allow_html=True,
)

st.header("AI Internship Market")

control_col1, control_col2 = st.columns([2, 1])

with control_col1:
    data_source = st.radio(
        "Choose data source",
        ["Sample Data", "Live Listings"],
        horizontal=True,
    )

with control_col2:
    st.write("")
    st.write("")

    refresh = st.button(
        "↻ Fetch Live Internships",
        use_container_width=True,
    )


if "jobs_df" not in st.session_state:
    st.session_state.jobs_df = load_sample_jobs()
    st.session_state.data_errors = []


if refresh:
    with st.spinner("Retrieving internship listings..."):

        live_df, live_errors = load_live_jobs()

        st.session_state.jobs_df = live_df
        st.session_state.data_errors = live_errors

        st.session_state.last_fetch = datetime.now().strftime(
            "%Y-%m-%d %H:%M"
        )


if data_source == "Sample Data":

    jobs_df = load_sample_jobs()

    st.info(
        "Sample data is illustrative. These example listings are not "
        "verified current vacancies."
    )

else:

    jobs_df = st.session_state.jobs_df

    if jobs_df.empty:
        st.warning(
            "No live listings are currently available. Try fetching again "
            "or switch to Sample Data."
        )

    for error in st.session_state.data_errors:
        st.caption(error)

    if "last_fetch" in st.session_state:
        st.caption(
            f"Last fetch: {st.session_state.last_fetch}"
        )


if not jobs_df.empty:

    jobs_df = jobs_df.copy()

    required_columns = [
        "company",
        "job_title",
        "location",
        "required_skills",
        "description",
        "job_url",
        "remote",
        "source",
        "category",
    ]

    for column in required_columns:
        if column not in jobs_df.columns:
            jobs_df[column] = ""

    jobs_df["search_text"] = (
        jobs_df["company"].fillna("").astype(str) + " "
        + jobs_df["job_title"].fillna("").astype(str) + " "
        + jobs_df["location"].fillna("").astype(str) + " "
        + jobs_df["required_skills"].fillna("").astype(str) + " "
        + jobs_df["description"].fillna("").astype(str)
    )


# ============================================================
# 9. MARKET OVERVIEW
# ============================================================

if not jobs_df.empty:

    total_jobs = len(jobs_df)
    total_companies = jobs_df["company"].nunique()

    remote_jobs = int(
        (jobs_df["remote"] == "Remote").sum()
    )

    categories_count = jobs_df["category"].nunique()

    metric_columns = st.columns(4)

    metrics = [
        ("Total Listings", total_jobs),
        ("Companies", total_companies),
        ("Remote Roles", remote_jobs),
        ("Career Categories", categories_count),
    ]

    for column, (label, value) in zip(metric_columns, metrics):

        with column:

            st.markdown(
                f"""
                <div class="metric-card">
                    <div class="metric-label">{label}</div>
                    <div class="metric-value">{value}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.write("")


# ============================================================
# 10. INTERNSHIP SEARCH AND FILTERS
# ============================================================

st.markdown(
    '<div class="section-label">Explore Opportunities</div>',
    unsafe_allow_html=True,
)

st.header("Find Relevant Roles")

if not jobs_df.empty:

    filter_col1, filter_col2, filter_col3 = st.columns(3)

    with filter_col1:

        category_options = ["All Categories"] + sorted(
            jobs_df["category"].dropna().unique().tolist()
        )

        selected_category = st.selectbox(
            "Career category",
            category_options,
        )

    with filter_col2:

        location_options = ["All Locations"] + sorted(
            jobs_df["location"].dropna().unique().tolist()
        )

        selected_location = st.selectbox(
            "Location",
            location_options,
        )

    with filter_col3:

        work_options = [
            "All Work Arrangements",
            "Remote",
            "Hybrid",
            "On-site",
            "Not specified",
        ]

        selected_work = st.selectbox(
            "Work arrangement",
            work_options,
        )

    search_query = st.text_input(
        "Search internships",
        placeholder="Search by role, company, location, or skill...",
    )

    filtered_jobs = jobs_df.copy()

    if selected_category != "All Categories":
        filtered_jobs = filtered_jobs[
            filtered_jobs["category"] == selected_category
        ]

    if selected_location != "All Locations":
        filtered_jobs = filtered_jobs[
            filtered_jobs["location"] == selected_location
        ]

    if selected_work != "All Work Arrangements":
        filtered_jobs = filtered_jobs[
            filtered_jobs["remote"] == selected_work
        ]

    if search_query.strip():

        filtered_jobs = filtered_jobs[
            safe_contains(
                filtered_jobs["search_text"],
                search_query,
            )
        ]

    st.caption(
        f"Showing {len(filtered_jobs)} matching listings"
    )

    if filtered_jobs.empty:

        st.info(
            "No listings match those filters. Try changing your search."
        )

    else:

        display_df = filtered_jobs[
            [
                "company",
                "job_title",
                "location",
                "remote",
                "category",
                "source",
            ]
        ].rename(
            columns={
                "company": "Company",
                "job_title": "Job Title",
                "location": "Location",
                "remote": "Work Arrangement",
                "category": "Category",
                "source": "Source",
            }
        )

        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True,
        )

        selected_job_index = st.selectbox(
            "Select a listing to view details",
            options=list(range(len(filtered_jobs))),
            format_func=lambda index: (
                f"{filtered_jobs.iloc[index]['job_title']} — "
                f"{filtered_jobs.iloc[index]['company']}"
            ),
        )

        selected_job = filtered_jobs.iloc[
            selected_job_index
        ].to_dict()

        st.markdown(
            f"""
            <div class="job-card">
                <div class="job-company">{selected_job['company']}</div>
                <div class="job-title">{selected_job['job_title']}</div>
                <div class="muted">
                    {selected_job['location']} ·
                    {selected_job['remote']} ·
                    {selected_job['category']}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if selected_job["description"]:
            st.write(selected_job["description"])
        else:
            st.caption(
                "A full job description was not provided by this source."
            )

        if selected_job["required_skills"]:

            st.markdown("**Listed skills / requirements**")
            st.write(selected_job["required_skills"])

        action_col1, action_col2 = st.columns([1, 2])

        with action_col1:

            if st.button(
                "☆ Save Internship",
                use_container_width=True,
            ):

                save_job(selected_job)

                st.success(
                    "Internship saved to your tracker."
                )

        with action_col2:

            if selected_job["job_url"]:

                st.link_button(
                    "Open Original Listing ↗",
                    selected_job["job_url"],
                    use_container_width=True,
                )


# ============================================================
# 11. INTERACTIVE MARKET ANALYTICS
# ============================================================

st.markdown("---")

st.markdown(
    '<div class="section-label">Market Intelligence</div>',
    unsafe_allow_html=True,
)

st.header("Understand the Opportunity Market")

if not jobs_df.empty:

    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:

        category_data = (
            jobs_df["category"]
            .value_counts()
            .reset_index()
        )

        category_data.columns = ["Category", "Listings"]

        fig_categories = px.bar(
            category_data,
            x="Listings",
            y="Category",
            orientation="h",
            title="Internships by Career Category",
            color="Listings",
            color_continuous_scale="Purples",
            template="plotly_dark",
        )

        fig_categories.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            coloraxis_showscale=False,
            yaxis={"categoryorder": "total ascending"},
        )

        st.plotly_chart(
            fig_categories,
            use_container_width=True,
        )

    with chart_col2:

        work_data = (
            jobs_df["remote"]
            .value_counts()
            .reset_index()
        )

        work_data.columns = [
            "Work Arrangement",
            "Listings",
        ]

        fig_work = px.pie(
            work_data,
            names="Work Arrangement",
            values="Listings",
            title="Work Arrangement Distribution",
            hole=0.55,
            template="plotly_dark",
            color_discrete_sequence=px.colors.sequential.Purples,
        )

        fig_work.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
        )

        st.plotly_chart(
            fig_work,
            use_container_width=True,
        )

    skill_counts = {}

    for job in jobs_df.to_dict("records"):

        for skill in get_job_skills(job):
            skill_counts[skill] = skill_counts.get(skill, 0) + 1

    if skill_counts:

        skill_data = pd.DataFrame(
            [
                {"Skill": skill, "Mentions": count}
                for skill, count in skill_counts.items()
            ]
        ).sort_values(
            "Mentions",
            ascending=False,
        ).head(15)

        fig_skills = px.bar(
            skill_data.sort_values("Mentions"),
            x="Mentions",
            y="Skill",
            orientation="h",
            title="Frequently Detected Skills in Available Listings",
            color="Mentions",
            color_continuous_scale="Purples",
            template="plotly_dark",
        )

        fig_skills.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            coloraxis_showscale=False,
        )

        st.plotly_chart(
            fig_skills,
            use_container_width=True,
        )

        st.caption(
            "Skill counts are based on keyword extraction from the available "
            "listing text. They are not a complete measure of employer demand."
        )

    else:

        st.info(
            "Not enough listing text is available to calculate skill mentions."
        )


# ============================================================
# 12. CANDIDATE PROFILE AND RESUME INTELLIGENCE
# ============================================================

st.markdown("---")

st.markdown(
    '<div class="section-label">Candidate Intelligence</div>',
    unsafe_allow_html=True,
)

st.header("Build Your Candidate Profile")

available_skills = [
    "Python",
    "Java",
    "C",
    "SQL",
    "Machine Learning",
    "Deep Learning",
    "Natural Language Processing",
    "NLP",
    "PyTorch",
    "TensorFlow",
    "Pandas",
    "NumPy",
    "Statistics",
    "Data Analysis",
    "Scikit-learn",
    "AWS",
    "CUDA",
    "Data Visualization",
    "Git",
]

profile_col1, profile_col2 = st.columns(2)

with profile_col1:

    candidate_skills = st.multiselect(
        "Select your current skills",
        available_skills,
        help="Choose skills you can genuinely demonstrate.",
    )

with profile_col2:

    candidate_background = st.text_area(
        "Your background and experience",
        placeholder=(
            "Describe your education, projects, research, "
            "technical experience, and career interests..."
        ),
        height=125,
    )

uploaded_resume = st.file_uploader(
    "Upload your resume (PDF, DOCX, or TXT)",
    type=["pdf", "docx", "txt"],
)

resume_text = ""
resume_skills = []

if uploaded_resume is not None:

    try:

        file_extension = Path(
            uploaded_resume.name
        ).suffix.lower()

        if file_extension == ".txt":

            resume_text = uploaded_resume.read().decode(
                "utf-8",
                errors="ignore",
            )

        elif file_extension == ".pdf":

            try:

                from pypdf import PdfReader

                reader = PdfReader(uploaded_resume)

                resume_text = "\n".join(
                    page.extract_text() or ""
                    for page in reader.pages
                )

            except ImportError:

                st.error(
                    "PDF reading requires pypdf. Install it with "
                    "`pip install pypdf`."
                )

        elif file_extension == ".docx":

            try:

                from docx import Document

                document = Document(uploaded_resume)

                resume_text = "\n".join(
                    paragraph.text
                    for paragraph in document.paragraphs
                )

            except ImportError:

                st.error(
                    "DOCX reading requires python-docx. Install it with "
                    "`pip install python-docx`."
                )

        if resume_text.strip():

            extracted = extract_skills(resume_text)

            if isinstance(extracted, str):

                resume_skills = [
                    skill.strip()
                    for skill in extracted.split(",")
                    if skill.strip()
                ]

            elif extracted:

                resume_skills = list(extracted)

            st.success(
                f"Resume text extracted. Detected "
                f"{len(resume_skills)} skill entries."
            )

    except Exception as error:

        st.error(
            f"Could not read the uploaded resume: {error}"
        )


profile_skills = list(
    dict.fromkeys(
        [str(skill) for skill in candidate_skills]
        + [str(skill) for skill in resume_skills]
    )
)

combined_profile_text = " ".join(
    [
        candidate_background,
        resume_text,
        " ".join(profile_skills),
    ]
).strip()


if profile_skills:

    st.markdown("**Skills detected in your profile**")
    st.write(", ".join(profile_skills))


if not combined_profile_text:

    st.info(
        "Add your skills, background, or resume to activate "
        "candidate matching and skill-gap analysis."
    )


# ============================================================
# 13. INTERNSHIP MATCHING AND EXPLAINABLE RECOMMENDATIONS
# ============================================================

st.markdown("---")

st.markdown(
    '<div class="section-label">Matching Intelligence</div>',
    unsafe_allow_html=True,
)

st.header("Find Roles That Match Your Profile")


def find_skill_evidence(text, skill):
    """
    Find a sentence containing the recognized skill.
    """

    if not text or not skill:
        return None

    sentences = (
        str(text)
        .replace("\n", ". ")
        .replace("!", ".")
        .replace("?", ".")
        .split(".")
    )

    for sentence in sentences:
        sentence = sentence.strip()

        if skill.lower() in sentence.lower():
            return sentence

    return None


if not jobs_df.empty and combined_profile_text:

    matching_rows = []

    profile_skill_set = {
        skill.strip().lower()
        for skill in profile_skills
        if skill.strip()
    }

    for job in jobs_df.to_dict("records"):

        job_skills = get_job_skills(job)

        job_skill_set = {
            skill.strip().lower()
            for skill in job_skills
            if skill.strip()
        }

        matched_skills = sorted(
            profile_skill_set & job_skill_set
        )

        missing_skills = sorted(
            job_skill_set - profile_skill_set
        )

        # Skill overlap component.
        if job_skill_set:
            skill_match = (
                len(matched_skills) / len(job_skill_set)
            ) * 100
        else:
            skill_match = 0.0

        job_text = " ".join(
            [
                safe_text(job.get("job_title")),
                safe_text(job.get("description")),
                safe_text(job.get("required_skills")),
            ]
        )

        # Pure TF-IDF similarity component.
        text_similarity = safe_similarity(
            combined_profile_text,
            job_text,
        )

        # Final score: 60% skill overlap + 40% text similarity.
        recommendation_score = (
            0.60 * skill_match
            + 0.40 * text_similarity
        )

        explanation_reasons = []

        if matched_skills:
            explanation_reasons.append(
                f"Your profile contains {len(matched_skills)} "
                "recognized skill(s) requested by this listing."
            )

        if skill_match >= 70:
            explanation_reasons.append(
                "Your recognized skills cover a large share "
                "of the listing's detected skills."
            )

        elif skill_match >= 40:
            explanation_reasons.append(
                "Your profile covers some of the listing's "
                "recognized skill requirements."
            )

        elif job_skill_set:
            explanation_reasons.append(
                "Your profile currently covers a smaller share "
                "of the listing's detected skills."
            )

        if text_similarity >= 60:
            explanation_reasons.append(
                "The TF-IDF matcher found strong textual overlap "
                "between your profile and the job description."
            )

        elif text_similarity >= 30:
            explanation_reasons.append(
                "The TF-IDF matcher found some textual overlap "
                "between your profile and the listing."
            )

        else:
            explanation_reasons.append(
                "The TF-IDF matcher found limited textual overlap."
            )

        if missing_skills:
            explanation_reasons.append(
                f"The listing also mentions {len(missing_skills)} "
                "recognized skill(s) not detected in your profile."
            )

        if recommendation_score >= 70:
            recommendation_label = "Strong profile match"

        elif recommendation_score >= 40:
            recommendation_label = "Potential match"

        else:
            recommendation_label = "Explore opportunity"

        matching_rows.append(
            {
                **job,
                "matched_skills": matched_skills,
                "missing_skills": missing_skills,
                "explanation_reasons": explanation_reasons,
                "skill_match": round(skill_match, 1),
                "text_similarity": round(text_similarity, 1),
                "recommendation_score": round(
                    recommendation_score, 1
                ),
                "recommendation_label": recommendation_label,
            }
        )

    results_df = pd.DataFrame(matching_rows)

    results_df = results_df.sort_values(
        [
            "recommendation_score",
            "skill_match",
            "text_similarity",
        ],
        ascending=False,
    ).reset_index(drop=True)

    st.caption(
        "Recommendation score = 60% skill overlap + 40% "
        "TF-IDF text similarity. These are experimental "
        "profile-matching scores, not hiring probabilities."
    )

    if not results_df.empty:

        best_job = results_df.iloc[0]

        # ----------------------------------------------------
        # TOP RECOMMENDATION
        # ----------------------------------------------------

        st.markdown("### Your top recommended internship")

        st.markdown(
            f"""
            <div class="job-card">
                <div class="job-company">
                    {best_job['company']}
                </div>
                <div class="job-title">
                    {best_job['job_title']}
                </div>
                <div class="muted">
                    {best_job['location']} ·
                    {best_job['remote']} ·
                    {best_job['category']}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        score_col1, score_col2, score_col3 = st.columns(3)

        score_col1.metric(
            "Recommendation Score",
            f"{best_job['recommendation_score']}%",
        )

        score_col2.metric(
            "Skill Overlap",
            f"{best_job['skill_match']}%",
        )

        score_col3.metric(
            "Text Similarity",
            f"{best_job['text_similarity']}%",
        )

        st.info(
            f"Recommendation: {best_job['recommendation_label']}"
        )

        # ----------------------------------------------------
        # EXPLAIN WHY THE JOB MATCHES
        # ----------------------------------------------------

        st.markdown("### Why this internship matches your profile")

        for reason in best_job["explanation_reasons"]:
            st.markdown(f"- {reason}")

        # ----------------------------------------------------
        # MATCHED SKILLS
        # ----------------------------------------------------

        st.markdown("### Skills found in both profiles")

        if best_job["matched_skills"]:

            st.success(
                "Matched skills: "
                + ", ".join(best_job["matched_skills"])
            )

            st.markdown("**Profile evidence:**")

            for skill in best_job["matched_skills"]:

                evidence = find_skill_evidence(
                    combined_profile_text,
                    skill,
                )

                if evidence:
                    st.markdown(
                        f"- **{skill}:** {evidence}"
                    )
                else:
                    st.markdown(
                        f"- **{skill}:** Detected in your "
                        "recognized profile skills."
                    )

        else:

            st.warning(
                "No matching skills from the current skill "
                "dictionary were detected."
            )

        # ----------------------------------------------------
        # MISSING SKILLS
        # ----------------------------------------------------

        st.markdown("### Skills to investigate and develop")

        if best_job["missing_skills"]:

            st.warning(
                "These recognized skills appear in the listing "
                "but were not detected in your current profile:"
            )

            job_evidence_text = " ".join(
                [
                    safe_text(best_job.get("description")),
                    safe_text(best_job.get("required_skills")),
                ]
            )

            for skill in best_job["missing_skills"]:

                evidence = find_skill_evidence(
                    job_evidence_text,
                    skill,
                )

                if evidence:
                    st.markdown(
                        f"- **{skill}:** {evidence}"
                    )
                else:
                    st.markdown(f"- **{skill}**")

            st.caption(
                "A missing skill does not necessarily mean you "
                "lack it. It may simply not appear in the "
                "resume or profile text you provided."
            )

        else:

            st.success(
                "No additional recognized skills were detected "
                "in this listing."
            )

        # ----------------------------------------------------
        # JOB LINK
        # ----------------------------------------------------

        best_job_url = safe_text(best_job.get("job_url"))

        if best_job_url:
            st.link_button(
                "View Top Recommended Internship ↗",
                best_job_url,
            )

        # ----------------------------------------------------
        # EXPANDABLE EXPLANATIONS
        # ----------------------------------------------------

        st.markdown("---")
        st.markdown("### Explore recommendation explanations")

        for index, (_, job_row) in enumerate(
            results_df.head(5).iterrows(),
            start=1,
        ):

            with st.expander(
                f"{index}. {job_row['company']} — "
                f"{job_row['job_title']} "
                f"({job_row['recommendation_score']}% match)"
            ):

                st.markdown(
                    f"**Recommendation:** "
                    f"{job_row['recommendation_label']}"
                )

                st.markdown(
                    f"**Skill overlap:** "
                    f"{job_row['skill_match']}%"
                )

                st.markdown(
                    f"**Text similarity:** "
                    f"{job_row['text_similarity']}%"
                )

                st.markdown("**Why it was ranked this way:**")

                for reason in job_row["explanation_reasons"]:
                    st.markdown(f"- {reason}")

                st.markdown(
                    "**Matched skills:** "
                    + (
                        ", ".join(job_row["matched_skills"])
                        if job_row["matched_skills"]
                        else "None detected"
                    )
                )

                st.markdown(
                    "**Other requested skills:** "
                    + (
                        ", ".join(job_row["missing_skills"])
                        if job_row["missing_skills"]
                        else "None detected"
                    )
                )

        # ----------------------------------------------------
        # RANKED RECOMMENDATIONS TABLE
        # ----------------------------------------------------

        st.markdown("### Your ranked internship recommendations")

        recommendation_display = results_df[
            [
                "company",
                "job_title",
                "location",
                "category",
                "recommendation_score",
                "skill_match",
                "text_similarity",
                "recommendation_label",
            ]
        ].rename(
            columns={
                "company": "Company",
                "job_title": "Role",
                "location": "Location",
                "category": "Category",
                "recommendation_score": "Recommendation (%)",
                "skill_match": "Skill Overlap (%)",
                "text_similarity": "Text Similarity (%)",
                "recommendation_label": "Recommendation",
            }
        )

        st.dataframe(
            recommendation_display,
            use_container_width=True,
            hide_index=True,
        )

        # ----------------------------------------------------
        # RECOMMENDATION CHART
        # ----------------------------------------------------

        chart_df = results_df.head(10).copy()

        chart_df["display_name"] = (
            chart_df["company"].astype(str)
            + " — "
            + chart_df["job_title"].astype(str)
        )

        fig_recommendations = px.bar(
            chart_df.sort_values("recommendation_score"),
            x="recommendation_score",
            y="display_name",
            orientation="h",
            title="Top Internship Recommendations",
            labels={
                "recommendation_score": "Recommendation Score (%)",
                "display_name": "Internship",
            },
            color="recommendation_score",
            color_continuous_scale="Purples",
            template="plotly_dark",
        )

        fig_recommendations.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            coloraxis_showscale=False,
            yaxis_title="",
        )

        st.plotly_chart(
            fig_recommendations,
            use_container_width=True,
        )

        st.caption(
            "These experimental scores help compare listings "
            "against the information in your profile. They do "
            "not measure your probability of being hired."
        )

else:

    st.info(
        "Add your candidate profile above and load listings "
        "to see personalized internship recommendations."
    )


# ============================================================
# 14. SKILL GAP ANALYSIS
# ============================================================

st.markdown("---")

st.markdown(
    '<div class="section-label">Skill Development</div>',
    unsafe_allow_html=True,
)

st.header("Identify Your Skill Gaps")

if not jobs_df.empty and combined_profile_text:

    market_skill_counts = {}

    for job in jobs_df.to_dict("records"):

        for skill in get_job_skills(job):

            key = skill.strip()

            if key:
                market_skill_counts[key] = (
                    market_skill_counts.get(key, 0) + 1
                )

    profile_skill_lower = {
        skill.strip().lower()
        for skill in profile_skills
    }

    gap_rows = []

    for skill, count in market_skill_counts.items():

        if skill.lower() not in profile_skill_lower:

            gap_rows.append(
                {
                    "Skill": skill,
                    "Listing Mentions": count,
                }
            )

    if gap_rows:

        gap_df = pd.DataFrame(gap_rows).sort_values(
            "Listing Mentions",
            ascending=False,
        ).head(15)

        fig_gaps = px.bar(
            gap_df.sort_values("Listing Mentions"),
            x="Listing Mentions",
            y="Skill",
            orientation="h",
            title="Frequently Mentioned Skills Not Detected in Your Profile",
            color="Listing Mentions",
            color_continuous_scale="Purples",
            template="plotly_dark",
        )

        fig_gaps.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            coloraxis_showscale=False,
        )

        st.plotly_chart(
            fig_gaps,
            use_container_width=True,
        )

        st.caption(
            "These are possible development areas based on the listings "
            "currently loaded. A skill may be missing from your profile "
            "because it was not mentioned in your resume or background."
        )

    else:

        st.success(
            "No additional detected skills appeared in the current "
            "listing sample."
        )


# ============================================================
# 15. JOB DESCRIPTION ANALYZER
# ============================================================

st.markdown("---")

st.markdown(
    '<div class="section-label">NLP Analysis</div>',
    unsafe_allow_html=True,
)

st.header("Analyze a Job Description")

job_description_input = st.text_area(
    "Paste a job description",
    placeholder=(
        "Paste the responsibilities, qualifications, and requirements "
        "from an internship listing..."
    ),
    height=180,
)

if st.button("Analyze Job Description"):

    if not job_description_input.strip():

        st.warning("Paste a job description first.")

    else:

        try:

            detected = extract_skills(job_description_input)

            if isinstance(detected, str):

                detected = [
                    skill.strip()
                    for skill in detected.split(",")
                    if skill.strip()
                ]

            detected = list(dict.fromkeys(detected or []))

            st.markdown("### Detected skills")

            if detected:

                st.success(", ".join(detected))

                st.metric(
                    "Detected skill entries",
                    len(detected),
                )

            else:

                st.info(
                    "No skills from the current keyword dictionary "
                    "were detected."
                )

            st.caption(
                "This analyzer uses the skill dictionary in "
                "`skill_extractor.py`; it is not a trained language model."
            )

        except Exception as error:

            st.error(f"Analysis failed: {error}")


# ============================================================
# 16. PROFILE VS JOB DESCRIPTION
# ============================================================

st.markdown("---")

st.markdown(
    '<div class="section-label">Candidate Comparison</div>',
    unsafe_allow_html=True,
)

st.header("Compare Your Profile With a Role")

comparison_description = st.text_area(
    "Paste the role description to compare against your profile",
    height=150,
    key="comparison_description",
)

if st.button("Compare Profile and Role"):

    if not combined_profile_text:

        st.warning("Add your profile information first.")

    elif not comparison_description.strip():

        st.warning("Paste a role description first.")

    else:

        comparison_score = safe_similarity(
            combined_profile_text,
            comparison_description,
        )

        st.metric(
            "Resume-to-Job Text Similarity",
            f"{comparison_score:.1f}%",
        )

        st.caption(
            "This measures TF-IDF text similarity, not a hiring score "
            "or an assessment of your overall qualifications."
        )


# ============================================================
# 17. SAVED INTERNSHIPS AND APPLICATION TRACKER
# ============================================================

st.markdown("---")

st.markdown(
    '<div class="section-label">Application Management</div>',
    unsafe_allow_html=True,
)

st.header("Your Internship Tracker")

saved_df = load_saved_jobs()

if saved_df.empty:

    st.info(
        "You have not saved any internships yet. "
        "Save a listing from the Opportunity Explorer to start your tracker."
    )

else:

    st.metric(
        "Saved internships",
        len(saved_df),
    )

    tracker_statuses = [
        "Interested",
        "Preparing",
        "Applied",
        "Interview",
        "Offer",
        "Rejected",
        "Withdrawn",
    ]

    tracker_col1, tracker_col2 = st.columns(2)

    with tracker_col1:

        tracker_selection = st.selectbox(
            "Choose a saved internship",
            options=saved_df["job_key"].tolist(),
            format_func=lambda key: (
                str(
                    saved_df.loc[
                        saved_df["job_key"] == key,
                        "job_title",
                    ].iloc[0]
                )
                + " — "
                + str(
                    saved_df.loc[
                        saved_df["job_key"] == key,
                        "company",
                    ].iloc[0]
                )
            ),
        )

    selected_saved = saved_df[
        saved_df["job_key"] == tracker_selection
    ].iloc[0]

    with tracker_col2:

        current_status_index = (
            tracker_statuses.index(selected_saved["status"])
            if selected_saved["status"] in tracker_statuses
            else 0
        )

        new_status = st.selectbox(
            "Application status",
            tracker_statuses,
            index=current_status_index,
        )

    new_notes = st.text_area(
        "Notes",
        value=selected_saved["notes"] or "",
        placeholder=(
            "Add application notes, deadlines, or follow-up reminders..."
        ),
    )

    if st.button("Update Tracker"):

        update_saved_job(
            tracker_selection,
            new_status,
            new_notes,
        )

        st.success("Your tracker entry has been updated.")

        st.rerun()

    st.markdown("### Saved applications")

    tracker_display = saved_df[
        [
            "company",
            "job_title",
            "location",
            "status",
            "saved_at",
        ]
    ].rename(
        columns={
            "company": "Company",
            "job_title": "Role",
            "location": "Location",
            "status": "Status",
            "saved_at": "Date Saved",
        }
    )

    st.dataframe(
        tracker_display,
        use_container_width=True,
        hide_index=True,
    )

    tracker_csv = saved_df.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        "Download Application Tracker CSV",
        data=tracker_csv,
        file_name="vp_intelligence_application_tracker.csv",
        mime="text/csv",
    )


# ============================================================
# 18. EXPORT CAREER REPORT
# ============================================================

st.markdown("---")

st.markdown(
    '<div class="section-label">Career Report</div>',
    unsafe_allow_html=True,
)

st.header("Export Your Career Intelligence Report")

if st.button("Generate Career Report"):

    report_lines = [
        "VP INTELLIGENCE — CAREER REPORT",
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        "",
        "CANDIDATE PROFILE",
        "-----------------",
        "Skills: " + (
            ", ".join(profile_skills)
            if profile_skills
            else "No skills entered"
        ),
        "",
        "BACKGROUND",
        "----------",
        candidate_background or "No background entered",
        "",
        "MARKET SNAPSHOT",
        "---------------",
        f"Listings currently loaded: {len(jobs_df)}",
    ]

    if not jobs_df.empty:

        report_lines.extend(
            [
                f"Companies: {jobs_df['company'].nunique()}",
                f"Remote listings: {(jobs_df['remote'] == 'Remote').sum()}",
                "",
                "LISTING CATEGORIES",
                "------------------",
            ]
        )

        for category, count in jobs_df["category"].value_counts().items():
            report_lines.append(f"{category}: {count}")

    report_lines.extend(
        [
            "",
            "DISCLAIMER",
            "----------",
            "Skill overlap and text similarity are informational indicators. "
            "They do not predict hiring outcomes.",
            "Live listings depend on the availability and accuracy of "
            "third-party data sources.",
        ]
    )

    report_text = "\n".join(report_lines)

    st.download_button(
        "Download Career Report",
        data=report_text,
        file_name="vp_intelligence_career_report.txt",
        mime="text/plain",
    )


# ============================================================
# 19. FOOTER
# ============================================================

st.markdown("---")

st.markdown(
    """
    <div style="
        text-align:center;
        padding:22px 0 10px 0;
        color:#aaa0bd;
    ">
        <div style="
            color:#b995ff;
            font-size:24px;
            font-weight:800;
            letter-spacing:3px;
        ">
            VP
        </div>
        <div style="
            font-size:11px;
            letter-spacing:4px;
            margin-bottom:12px;
        ">
            INTELLIGENCE
        </div>
        <div style="font-size:12px;">
            Created and developed by Vraj Patel
        </div>
        <div style="font-size:11px; margin-top:6px; color:#777087;">
            AI Career Intelligence Platform
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)
