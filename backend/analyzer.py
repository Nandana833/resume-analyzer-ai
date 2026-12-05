import re
from preprocess import preprocess, clean_text
from matcher import tfidf_match_score, embedding_match_score
from skills import analyze_skills
from requirements import check_requirements
from ats_checks import run_ats_checks

SECTION_KEYWORDS = {
    "summary": ["summary", "objective", "profile", "about me"],
    "skills": ["skills", "technical skills", "technologies"],
    "experience": ["experience", "work experience", "employment", "internship"],
    "projects": ["projects", "project"],
    "education": ["education", "academic"],
}


def check_sections(resume_raw):
    # a heading is a short line (4 words or fewer) that starts with a keyword
    lines = [l.strip().lower() for l in resume_raw.splitlines() if l.strip()]
    found = {}
    for section, keywords in SECTION_KEYWORDS.items():
        found[section] = any(
            len(line.split()) <= 4 and any(line.startswith(k) for k in keywords)
            for line in lines
        )
    return found


def count_achievements(text):
    # percentages, or numbers next to words like users / clients / projects
    pattern = (
        r"\d+(?:\.\d+)?\s*%"
        r"|\b\d+\+?\s*(?:users|clients|projects|applications|apps|customers|websites|pages)\b"
    )
    return len(re.findall(pattern, text.lower()))


def overall_score(embedding, tfidf, coverage, has_skills):
    # TF-IDF scores run low even for good matches, so scale it up (capped at 100)
    tfidf_scaled = min(tfidf * 2.5, 100)
    if has_skills:
        score = 0.45 * coverage + 0.40 * embedding + 0.15 * tfidf_scaled
    else:
        # the job lists no skills from our dictionary, so skill coverage can't be used
        score = 0.75 * embedding + 0.25 * tfidf_scaled
    return round(score, 2)


def verdict(score):
    if score >= 75:
        return "Strong match"
    if score >= 55:
        return "Good match"
    if score >= 35:
        return "Fair match"
    return "Low match"


def build_tips(skill_result, sections, achievements, word_count, embedding,
               uncovered=None, extra_tips=None):
    tips = []

    if skill_result["missing"]:
        top = ", ".join(skill_result["missing"][:6])
        tips.append(f"The job asks for skills not found on your resume: {top}. "
                    "Add them only if you genuinely have them.")

    tips.extend(extra_tips or [])

    missing_sections = [name for name, present in sections.items() if not present]
    if missing_sections:
        tips.append("Your resume seems to be missing these sections: "
                    + ", ".join(missing_sections) + ".")

    if achievements < 5:
        found = ("No measurable results found." if achievements == 0
                 else f"Only {achievements} measurable result(s) found.")
        tips.append(f"{found} Aim for at least 5, like 'improved page load time by 40%' "
                    "or 'built 5 client websites'.")

    if word_count < 250:
        tips.append("Your resume is quite short. Add more detail about your projects and impact.")
    elif word_count > 900:
        tips.append("Your resume is long. Aim for 1 to 2 pages and keep it focused.")

    if embedding < 40:
        tips.append("The overall content is not very close to this job. "
                    "Reword your summary and project descriptions to reflect the job's focus.")

    if uncovered:
        tips.append("The job also mentions: " + ", ".join(uncovered[:5])
                    + ". Check whether your resume shows experience with these.")

    if not tips:
        tips.append("Your resume looks well matched. Keep it tailored for each job.")
    return tips

def analyze_resume(resume_raw, jd_raw, job_title="", filename=None):
    resume_pre = preprocess(resume_raw)
    jd_pre = preprocess(jd_raw)

    tfidf = tfidf_match_score(resume_pre, jd_pre)
    embedding = embedding_match_score(clean_text(resume_raw), clean_text(jd_raw))
    skill_result = analyze_skills(resume_raw, jd_raw)
    requirements = check_requirements(resume_raw, jd_raw)
    uncovered = [r["phrase"] for r in requirements if not r["covered"]]
    ats = run_ats_checks(resume_raw, jd_raw, job_title, filename)

    has_skills = bool(skill_result["matched"] or skill_result["missing"])
    score = overall_score(embedding, tfidf, skill_result["skill_coverage"], has_skills)

    sections = check_sections(resume_raw)
    achievements = count_achievements(resume_raw)
    word_count = len(resume_raw.split())

    return {
        "overall_score": score,
        "verdict": verdict(score),
        "breakdown": {
            "embedding_similarity": embedding,
            "tfidf_similarity": tfidf,
            "skill_coverage": skill_result["skill_coverage"],
        },
        "skills": {
            "matched": skill_result["matched"],
            "missing": skill_result["missing"],
            "extra": skill_result["extra"],
        },
        "sections": sections,
        "other_requirements": requirements,
        "keyword_table": ats["keyword_table"],
        "title_check": ats["title_check"],
        "experience_check": ats["experience_check"],
        "searchability": ats["searchability"],
        "achievements_found": achievements,
        "tips": build_tips(skill_result, sections, achievements, word_count,
                           embedding, uncovered, ats["tips"]),
    }