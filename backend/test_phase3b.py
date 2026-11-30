from extractor import extract_text
from preprocess import clean_text
from matcher import embedding_match_score

resume_raw = extract_text("sample_resume.pdf")

react_job = """
We are looking for a Frontend Developer with strong experience in React.js,
JavaScript, HTML5 and CSS3. You will build responsive web applications,
integrate REST APIs, and work with Python (FastAPI or Flask) on the backend.
Knowledge of Git, SQL and basic machine learning is a plus.
"""

nurse_job = """
We need a registered nurse to provide patient care, administer medication,
and maintain medical records in a hospital ward.
"""

resume = clean_text(resume_raw)

print("React job :", embedding_match_score(resume, clean_text(react_job)), "%")
print("Nurse job :", embedding_match_score(resume, clean_text(nurse_job)), "%")