import re
from sentence_transformers import util
from matcher import model
from preprocess import nlp, clean_text
from skills import extract_skills

# words that describe a requirement but are not the requirement itself
GENERIC = {
    "experience", "knowledge", "ability", "skill", "skills", "year", "years",
    "team", "requirement", "requirements", "role", "candidate", "company",
    "work", "job", "responsibility", "responsibilities", "opportunity",
    "plus", "understanding", "familiarity", "strong", "good", "excellent",
    "basic", "hands", "proficiency", "position", "environment",
    "website", "websites", "existing", "update", "maintain",
}


def extract_phrases(jd_raw, max_phrases=15):
    doc = nlp(jd_raw)
    seen, phrases = set(), []
    for chunk in doc.noun_chunks:
        words = [
            t.text.lower()
            for t in chunk
            if not t.is_stop
            and not t.is_punct
            and not t.like_num
            and t.text.lower() not in GENERIC
        ]
        phrase = clean_text(" ".join(words))
        if len(phrase) < 3 or phrase in seen:
            continue
        if extract_skills(phrase):   # the skill list already handles this one
            continue
        seen.add(phrase)
        phrases.append(phrase)
    return phrases[:max_phrases]


def check_requirements(resume_raw, jd_raw, threshold=0.5):
    phrases = extract_phrases(jd_raw)
    if not phrases:
        return []

    units = [l.strip() for l in resume_raw.splitlines() if len(l.split()) >= 2]
    if not units:
        return [{"phrase": p, "covered": False, "score": 0.0} for p in phrases]

    resume_clean = clean_text(resume_raw)
    unit_vecs = model.encode(units, convert_to_tensor=True)
    phrase_vecs = model.encode(phrases, convert_to_tensor=True)
    sims = util.cos_sim(phrase_vecs, unit_vecs)   # rows = phrases, columns = resume lines

    results = []
    for i, phrase in enumerate(phrases):
        literal = re.search(
            r"(?<![a-z0-9])" + re.escape(phrase) + r"(?![a-z0-9])", resume_clean
        ) is not None
        score = 1.0 if literal else max(sims[i].max().item(), 0)
        results.append({
            "phrase": phrase,
            "covered": score >= threshold,
            "score": round(score * 100, 1),
        })
    return results