import re
from preprocess import clean_text

# canonical skill name -> other ways people write it
SKILLS = {
    # languages
    "python": ["python"],
    "javascript": ["javascript", "js", "es6"],
    "typescript": ["typescript"],
    "java": ["java"],
    "c++": ["c++"],
    "c#": ["c#"],
    "php": ["php"],
    "sql": ["sql"],
    # frontend
    "html": ["html", "html5"],
    "css": ["css", "css3"],
    "react": ["react", "react.js", "reactjs"],
    "react native": ["react native"],
    "angular": ["angular", "angularjs"],
    "vue": ["vue", "vue.js", "vuejs"],
    "next.js": ["next.js", "nextjs"],
    "tailwind": ["tailwind", "tailwind css"],
    "bootstrap": ["bootstrap"],
    "redux": ["redux"],
    "responsive design": ["responsive design", "responsive web"],
    # backend
    "node.js": ["node.js", "nodejs", "node"],
    "express": ["express", "express.js"],
    "fastapi": ["fastapi"],
    "flask": ["flask"],
    "django": ["django"],
    "rest api": ["rest api", "rest apis", "restful", "restful api"],
    "graphql": ["graphql"],
    "wordpress": ["wordpress"],
    # databases
    "mysql": ["mysql"],
    "postgresql": ["postgresql", "postgres"],
    "mongodb": ["mongodb", "mongo"],
    "firebase": ["firebase"],
    # tools and cloud
    "git": ["git", "github"],
    "github": ["github"],
    "docker": ["docker"],
    "kubernetes": ["kubernetes", "k8s"],
    "aws": ["aws", "amazon web services"],
    "azure": ["azure"],
    "linux": ["linux"],
    "ci/cd": ["ci/cd", "cicd"],
    "figma": ["figma"],
    "postman": ["postman"],
    # AI / data
    "machine learning": ["machine learning", "ml"],
    "deep learning": ["deep learning"],
    "nlp": ["nlp", "natural language processing"],
    "computer vision": ["computer vision"],
    "opencv": ["opencv"],
    "tensorflow": ["tensorflow"],
    "pytorch": ["pytorch"],
    "scikit-learn": ["scikit-learn", "sklearn"],
    "pandas": ["pandas"],
    "numpy": ["numpy"],
    "data analysis": ["data analysis", "data analytics"],
    # practices
    "agile": ["agile", "scrum"],
    "unit testing": ["unit testing", "jest", "pytest"],
}


def _build_pattern(alias):
    # the boundary rules keep "java" from matching inside "javascript"
    # and keep "c++" and "node.js" intact
    return re.compile(r"(?<![a-z0-9+#.])" + re.escape(alias) + r"(?![a-z0-9+#])")


PATTERNS = {
    skill: [_build_pattern(alias) for alias in aliases]
    for skill, aliases in SKILLS.items()
}


def extract_skills(text):
    text = clean_text(text)
    found = set()
    for skill, patterns in PATTERNS.items():
        if any(p.search(text) for p in patterns):
            found.add(skill)
    return found


def analyze_skills(resume_text, jd_text):
    resume_skills = extract_skills(resume_text)
    jd_skills = extract_skills(jd_text)

    matched = resume_skills & jd_skills
    missing = jd_skills - resume_skills
    extra = resume_skills - jd_skills

    if jd_skills:
        coverage = round(len(matched) / len(jd_skills) * 100, 2)
    else:
        coverage = 0.0

    return {
        "matched": sorted(matched),
        "missing": sorted(missing),
        "extra": sorted(extra),
        "skill_coverage": coverage,
    }