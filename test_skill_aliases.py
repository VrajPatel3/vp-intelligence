from ml_matcher import extract_skills, calculate_skill_score

resume = """
Python, ML, NLP, LLMs, Sklearn, GenAI, RAG,
Computer Vision, Keras, Prompt Engineering,
Pandas, NumPy, SQL, AWS, Google Cloud.
"""

job = """
Looking for Python, Machine Learning, NLP,
Large Language Models, Generative AI, RAG,
Computer Vision, Keras and SQL.
"""

print("RESUME SKILLS:")
print(extract_skills(resume))

print("\nJOB SKILLS:")
print(extract_skills(job))

print("\nWEIGHTED MATCH SCORE:")
print(f"{calculate_skill_score(resume, job) * 100:.2f}%")