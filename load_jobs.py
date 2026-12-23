
import pandas as pd
import matplotlib.pyplot as plt

jobs = pd.read_csv("data/sample_jobs.csv")

print("AI INTERNSHIP JOB DATA")
print("----------------------")

print(jobs.to_string())

print("\nMOST REQUESTED SKILLS")
print("---------------------")

all_skills = []

for skills in jobs["required_skills"]:

    skill_list = skills.split(",")

    for skill in skill_list:
        all_skills.append(skill.strip())

skill_counts = pd.Series(all_skills).value_counts()

print(skill_counts)

plt.figure(figsize=(10, 6))

skill_counts.sort_values().plot(
    kind="barh",
    title="Most Requested Skills in AI Internship Postings"
)

plt.xlabel("Number of Job Postings")
plt.ylabel("Skills")

plt.tight_layout()
plt.show()

print("\nSKILLS BY JOB TITLE")
print("-------------------")

for index, job in jobs.iterrows():

    print("\nJob Title:", job["job_title"])
    print("Company:", job["company"])

    skills = job["required_skills"].split(",")

    print("Required Skills:")

    for skill in skills:
        print("-", skill.strip())

candidate_skills = ["Python", "SQL", "Pandas"]

candidate_skills = [
    skill.lower() for skill in candidate_skills
]

print("\nCANDIDATE SKILLS")
print("----------------")

for skill in candidate_skills:
    print("-", skill)

print("\nJOB MATCH RESULTS")
print("-----------------")

for index, job in jobs.iterrows():

    required_skills = [
        skill.strip().lower()
        for skill in job["required_skills"].split(",")
    ]

    matched_skills = [
        skill for skill in required_skills
        if skill in candidate_skills
    ]

    missing_skills = [
        skill for skill in required_skills
        if skill not in candidate_skills
    ]

    match_percentage = (
        len(matched_skills) / len(required_skills)
    ) * 100

    print("\nJob:", job["job_title"])
    print("Company:", job["company"])
    print("Match:", round(match_percentage, 2), "%")
    print("Matched Skills:", matched_skills)
    print("Missing Skills:", missing_skills)

print("\nSKILL GAP ANALYSIS")
print("------------------")

all_missing_skills = []

for index, job in jobs.iterrows():

    required_skills = [
        skill.strip().lower()
        for skill in job["required_skills"].split(",")
    ]

    missing_skills = [
        skill for skill in required_skills
        if skill not in candidate_skills
    ]

    all_missing_skills.extend(missing_skills)

skill_gaps = pd.Series(all_missing_skills).value_counts()

print("\nSkills to focus on learning:")
print(skill_gaps.to_string())