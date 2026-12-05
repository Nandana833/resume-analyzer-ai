from extractor import extract_text
from skills import analyze_skills
from requirements import check_requirements

resume_raw = extract_text("sample_resume.pdf")

job_description = """
Maintain and update existing websites.
Requirements:
2-3 years of hands-on web development experience.
Strong knowledge of HTML, CSS, JavaScript, and responsive design.
Experience with Next,js and React.
Familiarity with website hosting, domains, and databases.
Knowledge of website speed optimization and basic SEO.
Good problem-solving and communication skills.
"""

skills = analyze_skills(resume_raw, job_description)
print("Matched :", skills["matched"])
print("Missing :", skills["missing"])
print("Coverage:", skills["skill_coverage"], "%")

print("\nOther requirements found:")
for r in check_requirements(resume_raw, job_description):
    mark = "OK     " if r["covered"] else "MISSING"
    print(f"  {mark} {r['score']:>5}%  {r['phrase']}")