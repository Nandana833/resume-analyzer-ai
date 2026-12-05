import json
from extractor import extract_text
from ats_checks import run_ats_checks

resume_raw = extract_text("sample_resume.pdf")

jd = """Next.js / React Developer
We are looking for a Next.js / React Developer to build fast web applications and user interfaces.
Requirements:
2-3 years of experience in web development
Strong JavaScript (ES6), HTML5, CSS3 and Bootstrap
Node.js, Git, JSON, REST APIs, server-side basics
Understanding of web security
Friendly and collaborative"""

result = run_ats_checks(resume_raw, jd, job_title="", filename="My Resume (1).pdf")
print(json.dumps(result, indent=2))