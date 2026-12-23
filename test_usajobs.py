import requests
from usajobs_api import fetch_jobs


SEARCH_TERMS = [
    "artificial intelligence intern",
    "machine learning intern",
    "data science intern",
    "computer science intern",
    "research intern",
    "automation intern"
]

RELEVANT_TERMS = [
    "artificial intelligence",
    "machine learning",
    "data science",
    "data scientist",
    "computer science",
    "automation",
    "technology",
    "information technology",
    "research",
    "software",
    "computer"
]

EXCLUDED_TERMS = [
    "high school",
    "psychology",
    "human resources",
    "legal intern",
    "law intern",
    "sales intern",
    "marketing intern"
]


def main():
    all_jobs = {}

    print("Searching USAJOBS student internships...\n")

    for term in SEARCH_TERMS:
        print("Searching:", term)

        jobs = fetch_jobs(
            keyword=term,
            internships_only=True,
            remote_only=False
        )

        for job in jobs:
            title = job["job_title"].lower()
            description = job["description"].lower()
            combined = title + " " + description

            if any(word in combined for word in EXCLUDED_TERMS):
                continue

            if not any(word in combined for word in RELEVANT_TERMS):
                continue

            key = job["job_url"] or (
                job["company"] + job["job_title"]
            )

            all_jobs[key] = job

    print("\n" + "=" * 65)
    print("RELEVANT USAJOBS INTERNSHIPS:", len(all_jobs))
    print("=" * 65)

    if not all_jobs:
        print("\nNo matching listings found.")
        return

    for number, job in enumerate(all_jobs.values(), start=1):
        print(f"\n{number}. {job['job_title']}")
        print("Organization:", job["company"])
        print("Location:", job["location"])
        print("Closing date:", job["closing_date"])
        print("Apply:", job["job_url"])
        print("Source:", job["source"])
        print("Eligibility:", job["eligibility_note"])
        print("-" * 65)


if __name__ == "__main__":
    try:
        main()
    except requests.RequestException as error:
        print("API connection error:", error)
    except (ValueError, KeyError) as error:
        print("API response error:", error)
    except Exception as error:
        print("Unexpected error:", error)
