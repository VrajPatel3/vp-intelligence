from ml_matcher import calculate_similarity

candidate_profile = """
Python, machine learning, deep learning,
AI research, PyTorch, Pandas
"""

job_descriptions = [
    "Python machine learning TensorFlow AI research",
    "Python SQL Pandas data science statistics",
    "Python PyTorch deep learning computer vision",
    "Java software development database programming"
]

scores = calculate_similarity(
    candidate_profile,
    job_descriptions
)

print("\nVP Intelligence - ML Matching Results\n")

for index, score in enumerate(scores):
    print(
        f"Internship {index + 1}: "
        f"{score * 100:.2f}% match"
    )
