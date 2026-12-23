import spacy

nlp = spacy.blank("en")

text = """
We are looking for an AI intern with Python,
machine learning, NLP, SQL, and PyTorch skills.
"""

doc = nlp(text)

technical_skills = [
    "Python",
    "Machine Learning",
    "NLP",
    "SQL",
    "PyTorch",
    "TensorFlow",
    "Deep Learning",
    "AWS"
]

found_skills = []

text_lower = text.lower()

for skill in technical_skills:
    if skill.lower() in text_lower:
        found_skills.append(skill)

print("Technical Skills Found:")

for skill in found_skills:
    print("-", skill)