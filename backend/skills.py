import os
import re
from preprocess import clean_text

SKILLS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "skills_list.txt")


def load_skills(path=SKILLS_FILE):
    skills = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            name, _, aliases = line.partition("|")
            name = name.strip()
            alias_list = [a.strip() for a in aliases.split(",") if a.strip()]
            skills[name] = [name] + alias_list
    return skills


def _build_pattern(alias):
    # clean the alias the same way the text is cleaned,
    # so "ci/cd" and "scikit-learn" can actually match
    alias = clean_text(alias)
    return re.compile(r"(?<![a-z0-9+#.])" + re.escape(alias) + r"(?![a-z0-9+#])")


def _combined_pattern(aliases):
    # one pattern per skill, longest alias first, so "react.js" counts once
    cleaned = sorted({clean_text(a) for a in aliases if clean_text(a)}, key=len, reverse=True)
    body = "|".join(re.escape(a) for a in cleaned)
    return re.compile(r"(?<![a-z0-9+#.])(?:" + body + r")(?![a-z0-9+#])")


SKILLS = load_skills()
PATTERNS = {
    skill: [_build_pattern(alias) for alias in aliases]
    for skill, aliases in SKILLS.items()
}
COUNT_PATTERNS = {skill: _combined_pattern(aliases) for skill, aliases in SKILLS.items()}

SOFT_SKILLS = {
    "communication", "problem solving", "teamwork",
    "leadership", "time management", "critical thinking",
}


def extract_skills(text):
    text = clean_text(text)
    found = set()
    for skill, patterns in PATTERNS.items():
        if any(p.search(text) for p in patterns):
            found.add(skill)
    return found


def count_skills(text, skills):
    cleaned = clean_text(text)
    return {s: len(COUNT_PATTERNS[s].findall(cleaned)) for s in skills}


def analyze_skills(resume_text, jd_text):
    resume_skills = extract_skills(resume_text)
    jd_skills = extract_skills(jd_text)

    matched = resume_skills & jd_skills
    missing = jd_skills - resume_skills
    extra = resume_skills - jd_skills

    # coverage counts technical skills only; soft skills still appear in the lists.
    # If the job lists only soft skills, fall back to counting everything.
    hard_jd = jd_skills - SOFT_SKILLS
    basis = hard_jd if hard_jd else jd_skills
    coverage = round(len(matched & basis) / len(basis) * 100, 2) if basis else 0.0

    return {
        "matched": sorted(matched),
        "missing": sorted(missing),
        "extra": sorted(extra),
        "skill_coverage": coverage,
    }