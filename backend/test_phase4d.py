from extractor import extract_text
from requirements import check_requirements

resume_raw = extract_text("sample_resume.pdf")

job_description = """
Experience with attendance management systems.
Knowledge of predictive modelling.
Hands-on exposure to biometric authentication.
Experience with accounting software.
"""

for r in check_requirements(resume_raw, job_description):
    mark = "OK     " if r["covered"] else "MISSING"
    print(f"{mark} {r['score']:>5}%  {r['phrase']}")