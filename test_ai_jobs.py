import requests
from ai_jobs_api import fetch_ai_internships


def main():
    print("Searching for relevant US AI internships...\n")

    jobs = fetch_ai_internships()

    print("=" * 65)
    print(f"RELEVANT US AI INTERNSHIPS FOUND: {len(jobs)}")
    print("=" * 65)

    if not jobs:
        print("\nNo matching listings found.")
        print("This does not mean no opportunities exist.")
        return

    for number, job in enumerate(jobs, start=1):
        print(f"\n{number}. {job['job_title']}")
        print("Company:", job["company"])
        print("Location:", job["location"])
        print("Category:", job["category"])
        print("Level:", job["level"])
        print("Remote:", job["remote"])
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
