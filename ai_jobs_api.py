import re
import requests

BASE_URL = "https://artificialintelligencejobs.co/api/jobs"

REQUEST_TIMEOUT = 30
MAX_PAGE_SIZE = 200

# US states and commonly used location abbreviations.
US_STATE_NAMES = [
    "alabama", "alaska", "arizona", "arkansas", "california",
    "colorado", "connecticut", "delaware", "florida", "georgia",
    "hawaii", "idaho", "illinois", "indiana", "iowa", "kansas",
    "kentucky", "louisiana", "maine", "maryland", "massachusetts",
    "michigan", "minnesota", "mississippi", "missouri", "montana",
    "nebraska", "nevada", "new hampshire", "new jersey",
    "new mexico", "new york", "north carolina", "north dakota",
    "ohio", "oklahoma", "oregon", "pennsylvania", "rhode island",
    "south carolina", "south dakota", "tennessee", "texas", "utah",
    "vermont", "virginia", "washington", "west virginia",
    "wisconsin", "wyoming", "district of columbia"
]

US_STATE_CODES = [
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA",
    "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD",
    "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ",
    "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC",
    "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY",
    "DC"
]

US_COUNTRY_TERMS = [
    "united states",
    "united states of america",
    "usa",
    "u.s.a.",
    "u.s.",
    "remote - us",
    "remote, us",
    "remote usa",
    "remote - usa"
]

# These terms are checked against the title and category.
# Business-oriented roles are intentionally not excluded:
# AI product, growth analytics, operations, and automation
# can all be relevant to this project's target career paths.
AI_ROLE_TERMS = [
    "artificial intelligence",
    "machine learning",
    "deep learning",
    "data science",
    "data scientist",
    "data analytics",
    "data analyst",
    "analytics",
    "natural language processing",
    "nlp",
    "computer vision",
    "robotics",
    "applied scientist",
    "ai research",
    "machine learning research",
    "research scientist",
    "research engineer",
    "ai product",
    "product research",
    "product analytics",
    "applied ai",
    "generative ai",
    "automation",
    "large language model",
    "llm",
    "intelligent systems"
]

ADVANCED_ONLY_TERMS = [
    "phd only",
    "ph.d. only",
    "doctoral only",
    "ms/phd",
    "ms or phd",
    "master's or phd",
    "masters or phd",
    "graduate student only"
]


def safe_string(value, default=""):
    """Convert an API value into a safe string."""
    if value is None:
        return default

    if isinstance(value, (dict, list)):
        return default

    return str(value).strip() or default


def contains_term(text, term):
    """Check for a phrase without matching inside unrelated words."""
    pattern = (
        r"(?<![a-zA-Z0-9])"
        + re.escape(term.lower())
        + r"(?![a-zA-Z0-9])"
    )

    return re.search(pattern, text.lower()) is not None


def is_internship(title):
    """Accept Internship and Intern, but not unrelated word fragments."""
    return bool(
        re.search(r"\bintern(ship)?\b", title, re.IGNORECASE)
    )


def is_relevant_ai_role(title, category=""):
    """
    Keep roles with a clear AI, machine learning, data,
    analytics, research, or automation connection.
    """
    combined_text = f"{title} {category}".lower()

    if any(
        contains_term(combined_text, term)
        for term in ADVANCED_ONLY_TERMS
    ):
        return False

    return any(
        contains_term(combined_text, term)
        for term in AI_ROLE_TERMS
    )


def is_us_listing(item):
    """
    Check location, region, and country fields.

    A remote listing is not automatically considered US-based.
    It still needs a US location or country indicator.
    """
    location = safe_string(item.get("location"))
    region = safe_string(item.get("region"))
    country = safe_string(item.get("country"))

    combined = f"{location} {region} {country}".lower()

    if any(term in combined for term in US_COUNTRY_TERMS):
        return True

    if any(
        contains_term(combined, state)
        for state in US_STATE_NAMES
    ):
        return True

    # State abbreviations should appear as separate location tokens.
    for code in US_STATE_CODES:
        if re.search(
            rf"(?<![a-zA-Z]){code}(?![a-zA-Z])",
            combined,
            re.IGNORECASE
        ):
            return True

    # A standalone US country code is accepted.
    if re.search(r"(?<![a-zA-Z])US(?![a-zA-Z])", combined):
        return True

    return False


def normalize_job(item):
    """Convert an API result into the format expected by app.py."""
    title = safe_string(item.get("title"), "Untitled Internship")
    company = safe_string(item.get("company"), "Unknown")
    location = safe_string(item.get("location"), "Not specified")

    remote_value = item.get("remote")

    if remote_value is None:
        remote_value = ""

    return {
        "company": company,
        "job_title": title,
        "location": location,
        "required_skills": safe_string(item.get("required_skills")),
        "description": safe_string(item.get("description")),
        "job_url": (
            safe_string(item.get("apply_url"))
            or safe_string(item.get("url"))
        ),
        "closing_date": safe_string(item.get("closing_date")),
        "category": safe_string(item.get("category"), "Not specified"),
        "level": safe_string(item.get("level"), "Not specified"),
        "remote": remote_value,
        "source": "Artificial Intelligence Jobs",
        "eligibility_note": (
            "Verify undergraduate eligibility, work authorization, "
            "and application requirements on the employer's official "
            "application page."
        )
    }


def fetch_ai_internships(keyword="intern", limit=200):
    """
    Fetch AI-related US internship listings.

    Args:
        keyword: Search keyword sent to the API.
        limit: Maximum number of matching internships to return.

    Returns:
        list[dict]: Normalized internship listings.
    """
    if not isinstance(limit, int) or limit < 1:
        raise ValueError("limit must be a positive integer.")

    requested_limit = limit
    page_size = min(requested_limit, MAX_PAGE_SIZE)

    jobs = []
    seen_jobs = set()
    offset = 0

    while len(jobs) < requested_limit:
        params = {
            "q": keyword,
            "limit": page_size,
            "offset": offset
        }

        response = requests.get(
            BASE_URL,
            params=params,
            timeout=REQUEST_TIMEOUT
        )

        response.raise_for_status()

        data = response.json()

        if not isinstance(data, dict):
            raise ValueError("The jobs API returned an unexpected response.")

        results = data.get("jobs", [])

        if not isinstance(results, list) or not results:
            break

        for item in results:
            if not isinstance(item, dict):
                continue

            title = safe_string(item.get("title"))
            category = safe_string(item.get("category"))

            if not title or not is_internship(title):
                continue

            if not is_relevant_ai_role(title, category):
                continue

            if not is_us_listing(item):
                continue

            job = normalize_job(item)

            # Prefer the actual application URL for deduplication.
            unique_key = (
                job["job_url"].lower()
                or (
                    job["company"].lower()
                    + "|"
                    + job["job_title"].lower()
                    + "|"
                    + job["location"].lower()
                )
            )

            if unique_key in seen_jobs:
                continue

            seen_jobs.add(unique_key)
            jobs.append(job)

            if len(jobs) >= requested_limit:
                break

        offset += len(results)

        total = data.get("matched")

        if isinstance(total, int) and offset >= total:
            break

        if len(results) < page_size:
            break

    return jobs


if __name__ == "__main__":
    print("Fetching AI internships...")

    try:
        internships = fetch_ai_internships(limit=50)

        print(f"\nFound {len(internships)} matching internships.\n")

        for index, job in enumerate(internships, start=1):
            print(f"{index}. {job['job_title']}")
            print(f"   Company: {job['company']}")
            print(f"   Location: {job['location']}")
            print(f"   Category: {job['category']}")
            print(f"   URL: {job['job_url']}")
            print()

    except requests.RequestException as error:
        print(f"API request failed: {error}")

    except (ValueError, TypeError) as error:
        print(f"Could not process API results: {error}")
