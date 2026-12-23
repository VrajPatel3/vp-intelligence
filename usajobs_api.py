import os
import re
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("USAJOBS_API_KEY")
EMAIL = os.getenv("USAJOBS_EMAIL")

BASE_URL = "https://data.usajobs.gov/api/search"


def fetch_jobs(
    keyword="artificial intelligence",
    location=None,
    internships_only=False,
    remote_only=False
):
    if not API_KEY or not EMAIL:
        raise ValueError(
            "Check USAJOBS_API_KEY and USAJOBS_EMAIL in your .env file."
        )

    headers = {
        "Host": "data.usajobs.gov",
        "User-Agent": EMAIL,
        "Authorization-Key": API_KEY
    }

    params = {
        "Keyword": keyword,
        "ResultsPerPage": 100,
        "Page": 1,
        "Fields": "Full",
        "HiringPath": "student"
    }

    if location:
        params["LocationName"] = location

    if remote_only:
        params["RemoteIndicator"] = "True"

    response = requests.get(
        BASE_URL,
        headers=headers,
        params=params,
        timeout=30
    )

    response.raise_for_status()
    data = response.json()

    items = data.get(
        "SearchResult", {}
    ).get("SearchResultItems", [])

    jobs = []

    for item in items:
        details = item.get("MatchedObjectDescriptor", {})
        title = details.get("PositionTitle", "").strip()

        if internships_only and not re.search(
            r"\bintern(ship)?\b", title, re.IGNORECASE
        ):
            continue

        locations = details.get("PositionLocation", [])

        location_names = list(dict.fromkeys(
            loc.get("LocationName", "")
            for loc in locations
            if loc.get("LocationName")
        ))

        description = (
            details.get("UserArea", {})
            .get("Details", {})
            .get("JobSummary", "")
        )

        jobs.append({
            "company": details.get(
                "OrganizationName", "Unknown"
            ),
            "job_title": title,
            "location": ", ".join(location_names),
            "required_skills": "",
            "description": description,
            "job_url": details.get("PositionURI", ""),
            "closing_date": details.get(
                "ApplicationCloseDate", ""
            ),
            "category": "Government",
            "level": "Student",
            "remote": None,
            "source": "USAJOBS",
            "eligibility_note": (
                "Check the official announcement for "
                "degree, citizenship, and other eligibility rules."
            )
        })

    # Remove duplicate listings.
    unique_jobs = {}

    for job in jobs:
        key = job["job_url"] or (
            job["company"] + job["job_title"] + job["location"]
        )
        unique_jobs[key] = job

    return list(unique_jobs.values())
