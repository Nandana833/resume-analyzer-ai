from extractor import extract_text
from skills import analyze_skills

resume_raw = extract_text("sample_resume.pdf")

job_description = """
We are looking for a Frontend Developer with strong experience in React.js,
TypeScript, JavaScript, HTML5 and CSS3. You will build responsive web
applications with Next.js, integrate REST APIs, and work with Python (FastAPI)
on the backend. Experience with Docker, AWS and PostgreSQL is a plus.
Knowledge of Git and Agile practices is required.
"""

result = analyze_skills(resume_raw, job_description)

print("Matched skills :", result["matched"])
print("Missing skills :", result["missing"])
print("Extra skills   :", result["extra"])
print("Skill coverage :", result["skill_coverage"], "%")