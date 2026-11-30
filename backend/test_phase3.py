from extractor import extract_text
from preprocess import preprocess
from matcher import tfidf_match_score

resume_raw = extract_text("sample_resume.pdf")

job_description = """
We need a registered nurse to provide patient care, administer medication,
and maintain medical records in a hospital ward.
"""

resume_clean = preprocess(resume_raw)
jd_clean = preprocess(job_description)

score = tfidf_match_score(resume_clean, jd_clean)
print("TF-IDF match score:", score, "%")