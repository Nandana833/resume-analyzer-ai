from extractor import extract_text
from requirements import check_requirements

resume_raw = extract_text("sample_resume.pdf")

job_description = """
Build landing pages and integrate a headless CMS.
Improve Lighthouse scores for client websites.
Integrate payment gateway APIs.
Experience with stakeholder management.
"""

for r in check_requirements(resume_raw, job_description):
    mark = "OK     " if r["covered"] else "MISSING"
    print(f"{mark} {r['score']:>5}%  {r['phrase']}")