import os
import re
from datetime import date

from preprocess import nlp, clean_text
from skills import SOFT_SKILLS, count_skills, extract_skills

# =====================================================================
# Section detection (used by several checks)
# =====================================================================

SECTION_GROUPS = [
    ("summary", ["summary", "objective", "profile", "about me"]),
    ("skills", ["skills", "technologies", "core competencies"]),
    ("experience", ["experience", "employment", "work history", "internships"]),
    ("projects", ["projects"]),
    ("education", ["education", "academic", "qualifications"]),
    ("other", ["certifications", "certification", "achievements", "awards", "languages",
               "publications", "patents", "patent", "interests", "references", "volunteer"]),
]
SECTION_RES = [
    (group, re.compile(r"^(?:[a-z&]+ ){0,2}(?:" + "|".join(map(re.escape, keys)) + r")\b"))
    for group, keys in SECTION_GROUPS
]
EXACT_HEADINGS = {"internship": "experience", "project": "projects"}


def heading_group(line):
    head, sep, tail = line.partition(":")
    if sep and tail.strip():          # "Languages: Python, JS" is content, not a heading
        return None
    s = re.sub(r"[^a-z& ]", " ", line.lower())
    s = re.sub(r"\s+", " ", s).strip()
    if not s or len(s.split()) > 4:
        return None
    if s in EXACT_HEADINGS:
        return EXACT_HEADINGS[s]
    for group, pattern in SECTION_RES:
        if pattern.search(s):
            return group
    return None


def split_sections(resume_raw):
    sections = {}
    current = None
    for raw in resume_raw.splitlines():
        line = raw.strip()
        if not line:
            continue
        group = heading_group(line)
        if group:
            current = group
            entry = sections.setdefault(group, {"headings": [], "lines": []})
            entry["headings"].append(line.rstrip(":").strip())
        elif current:
            sections[current]["lines"].append(line)
    return sections


# =====================================================================
# 1. Keyword counts
# =====================================================================

def keyword_table(resume_raw, jd_raw):
    jd_skills = sorted(extract_skills(jd_raw))
    resume_counts = count_skills(resume_raw, jd_skills)
    jd_counts = count_skills(jd_raw, jd_skills)

    order = {"missing": 0, "low": 1, "ok": 2}
    rows = []
    for skill in jd_skills:
        r, j = resume_counts[skill], jd_counts[skill]
        if r == 0:
            status = "missing"
        elif r < j:
            status = "low"          # the job mentions it more often than your resume does
        else:
            status = "ok"
        rows.append({
            "skill": skill,
            "type": "soft" if skill in SOFT_SKILLS else "hard",
            "resume": r,
            "job": j,
            "status": status,
        })
    rows.sort(key=lambda x: (x["type"] == "soft", order[x["status"]], -x["job"], x["skill"]))
    return rows


# =====================================================================
# 2. Job title match
# =====================================================================

ROLE_WORDS = (
    "developer|engineer|analyst|designer|manager|intern|consultant|architect|"
    "administrator|specialist|scientist|programmer|tester|executive|associate|"
    "officer|coordinator"
)
TITLE_RE = re.compile(
    r"(?:(?:[A-Za-z][A-Za-z.+#-]*|[/&])\s+){0,4}(?:" + ROLE_WORDS + r")s?\b",
    re.I,
)
LEAD_STOP = {
    "a", "an", "the", "for", "as", "we", "are", "is", "our", "looking", "hiring",
    "seeking", "need", "needs", "to", "hire", "join", "be", "with", "talented",
    "passionate", "experienced", "skilled", "motivated", "dynamic", "creative",
    "strong", "highly", "great", "new",
}


def guess_title(jd_raw):
    head = " ".join(jd_raw.split())[:400]
    m = TITLE_RE.search(head)
    if not m:
        return ""
    words = m.group(0).split()
    while words and (words[0].lower() in LEAD_STOP or words[0] in ("/", "&")):
        words.pop(0)
    return " ".join(words).strip()[:60]


def _has_phrase(text, phrase):
    return re.search(r"(?<![a-z0-9])" + re.escape(phrase) + r"(?![a-z0-9])", text) is not None


def title_check(resume_raw, jd_raw, job_title=""):
    title = (job_title or "").strip()
    source = "input"
    if not title:
        title = guess_title(jd_raw)
        source = "detected"
    title_clean = clean_text(title)
    if not title_clean:
        return None

    resume_clean = clean_text(resume_raw)
    if _has_phrase(resume_clean, title_clean):
        status = "exact"
        message = f"Your resume contains the job title '{title}'."
    else:
        words = [w for w in title_clean.split() if len(w) > 1 and w not in ("and", "or", "the")]
        hits = [w for w in words if _has_phrase(resume_clean, w)]
        if words and len(hits) / len(words) >= 0.5:
            status = "partial"
            message = (f"Your resume only partly matches the job title '{title}'. Recruiters "
                       "often search by exact title, so add it to your summary or headline "
                       "if it honestly describes the role you are targeting.")
        else:
            status = "missing"
            message = (f"The job title '{title}' was not found in your resume. Recruiters "
                       "search by title, so mention it in your summary or headline if it "
                       "honestly describes the role you are targeting.")
    return {"title": title, "source": source, "status": status, "message": message}


# =====================================================================
# 3. Experience level (years)
# =====================================================================

WORD_NUMS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
             "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
NUM = r"(\d{1,2}(?:\.\d)?|one|two|three|four|five|six|seven|eight|nine|ten)"
YEARS_RE = re.compile(
    r"\b" + NUM + r"\s*(?:-|–|—|to)?\s*(?:" + NUM + r")?\s*\+?\s*(?:years?|yrs?)\b",
    re.I,
)

MONTHS = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
          "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12}
MON = (r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|"
       r"sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?")
YEAR = r"(?:19|20)\d{2}"
RANGE_RE = re.compile(
    r"(?:(" + MON + r")[,\s]+)?(" + YEAR + r")\s*(?:-|–|—|to)\s*"
    r"(?:(?:(" + MON + r")[,\s]+)?(" + YEAR + r")|(present|current|now|till date|ongoing))",
    re.I,
)


def _num(s):
    s = s.lower()
    return WORD_NUMS[s] if s in WORD_NUMS else float(s)


def find_years(text):
    """Finds things like '2-3 years', '3+ years', 'five years' next to the word experience."""
    results = []
    for m in YEARS_RE.finditer(text):
        window = text[max(0, m.start() - 30): m.end() + 60].lower()
        if "experience" not in window:
            continue
        lo = _num(m.group(1))
        hi = _num(m.group(2)) if m.group(2) else None
        if hi is not None and hi < lo:
            hi = None
        results.append((lo, hi, m.group().strip()))
    return results


def _month_index(year, month, default_month):
    month_number = MONTHS[month.lower()[:3]] if month else default_month
    return int(year) * 12 + month_number - 1


def estimate_months(exp_text):
    """Adds up the date ranges in the experience section (overlaps counted once)."""
    today = date.today()
    now = today.year * 12 + today.month - 1
    spans = []
    for m in RANGE_RE.finditer(exp_text):
        start_month, start_year, end_month, end_year, present = m.groups()
        start = _month_index(start_year, start_month, 6)      # no month given: mid-year
        end = now if present else _month_index(end_year, end_month, 6)
        end = min(end, now)
        if end >= start:
            spans.append((start, max(end, start + 1)))
    if not spans:
        return None
    spans.sort()
    total = 0
    cur_start, cur_end = spans[0]
    for s, e in spans[1:]:
        if s <= cur_end:
            cur_end = max(cur_end, e)
        else:
            total += cur_end - cur_start
            cur_start, cur_end = s, e
    total += cur_end - cur_start
    return total


def experience_check(resume_raw, jd_raw, sections):
    required = find_years(jd_raw)
    if not required:
        return {
            "status": "none", "required": None, "resume_years": None, "source": None,
            "message": "The job description does not state a required number of years of experience.",
        }
    lo, hi, label = required[0]          # if several are listed, the first one is used

    exp_text = "\n".join(sections.get("experience", {}).get("lines", []))
    months = estimate_months(exp_text)
    years, source = None, None
    if months is not None:
        years, source = round(months / 12, 1), "dates"
    else:
        stated = find_years(resume_raw)
        if stated:
            years, source = float(max(s[0] for s in stated)), "stated"

    if years is None:
        status = "unknown"
        message = (f"The job asks for {label}, but we could not estimate your experience. "
                   "Use dates like 'Jan 2024 – Mar 2025' in your experience section.")
    else:
        how = ("estimated from the dates in your experience section"
               if source == "dates" else "as stated in your resume")
        if years >= lo:
            status = "meets"
            message = f"The job asks for {label}; your resume shows about {years:g} years ({how})."
        else:
            status = "below"
            message = (f"The job asks for {label}; your resume shows about {years:g} years ({how}). "
                       "Make internships, freelance work and dated projects easy to find.")
    return {"status": status, "required": label, "resume_years": years,
            "source": source, "message": message}


# =====================================================================
# 4. Searchability checks
# =====================================================================

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE_RE = re.compile(r"(?<!\d)\+?\d[\d ().-]{8,16}\d(?!\d)")
POSTAL_RE = re.compile(r"(?<!\d)(?:\d{6}|\d{5}(?:-\d{4})?)(?!\d)")
URL_RE = re.compile(r"(?:https?://|www\.)\S+|\b[\w-]+\.(?:com|in|io|dev|app|me|org)\b\S*", re.I)


def has_phone(text):
    for m in PHONE_RE.finditer(text):
        digits = re.sub(r"\D", "", m.group())
        looks_like_dates = re.search(r"(?:19|20)\d{2}\s*-\s*(?:19|20)\d{2}", m.group())
        if 10 <= len(digits) <= 13 and not looks_like_dates:
            return True
    return False


def has_location(resume_raw):
    lines = [l.strip() for l in resume_raw.splitlines() if l.strip()][:8]
    header = "\n".join(lines[1:])            # skip the first line (the name)
    for pattern in (EMAIL_RE, URL_RE, PHONE_RE):
        header = pattern.sub(" ", header)
    if POSTAL_RE.search(header):
        return True
    return any(ent.label_ in ("GPE", "LOC") for ent in nlp(header).ents)


def searchability_checks(resume_raw, sections, filename=None):
    items = []

    def add(group, label, status, message):
        items.append({"group": group, "label": label, "status": status, "message": message})

    # ---- contact ----
    if EMAIL_RE.search(resume_raw):
        add("Contact", "Email", "pass", "Email address found.")
    else:
        add("Contact", "Email", "fail", "No email address found. Recruiters need it to contact you.")

    if has_phone(resume_raw):
        add("Contact", "Phone", "pass", "Phone number found.")
    else:
        add("Contact", "Phone", "warn", "No phone number found.")

    if has_location(resume_raw):
        add("Contact", "Location", "pass", "A location was found near the top of your resume.")
    else:
        add("Contact", "Location", "warn",
            "No city or address found near your contact details. Recruiters use location to "
            "match you to jobs, so add 'City, State' under your name.")

    # ---- links ----
    no_email = EMAIL_RE.sub(" ", resume_raw)
    if re.search(r"linkedin\.com/", no_email, re.I):
        add("Links", "LinkedIn", "pass", "LinkedIn link found.")
    else:
        add("Links", "LinkedIn", "warn", "No LinkedIn link found. Recruiters often check it.")

    if re.search(r"github\.com/", no_email, re.I):
        add("Links", "GitHub", "pass", "GitHub link found.")
    else:
        add("Links", "GitHub", "info", "No GitHub link found. For technical roles it helps show your work.")

    others = [u for u in URL_RE.findall(no_email)
              if "linkedin.com" not in u.lower() and "github.com" not in u.lower()]
    if others:
        add("Links", "Website", "pass", "A website or portfolio link was found.")
    else:
        add("Links", "Website", "info", "No portfolio or website link found.")

    # ---- headings ----
    exp = sections.get("experience")
    if not exp:
        add("Headings", "Work experience", "warn",
            "No experience section found. If you have internships or freelance work, add a "
            "'Work Experience' section.")
    else:
        name = exp["headings"][0]
        if re.search(r"work experience|professional experience|work history|employment history",
                     name.lower()):
            add("Headings", "Work experience", "pass", f"The section '{name}' is clearly named.")
        else:
            add("Headings", "Work experience", "warn",
                f"Your section is called '{name}'. 'Work Experience' or 'Professional Experience' "
                "is the most widely recognized name.")

    for key, label, missing_status, missing_msg in [
        ("education", "Education", "fail", "No education section found."),
        ("skills", "Skills", "fail", "No skills section found. ATS systems look there for keywords."),
        ("summary", "Summary", "info", "No summary found. A short summary helps recruiters."),
    ]:
        if key in sections:
            add("Headings", label, "pass", f"{label} section found.")
        else:
            add("Headings", label, missing_status, missing_msg)

    # ---- dates ----
    if exp:
        if RANGE_RE.search("\n".join(exp["lines"])):
            add("Dates", "Date format", "pass", "Dates in your experience section are readable.")
        else:
            add("Dates", "Date format", "warn",
                "No dates like 'Jan 2024 – Mar 2025' found in your experience section. "
                "ATS systems use them to work out your experience.")

    # ---- file name ----
    if filename:
        if re.search(r"[^A-Za-z0-9_.-]", filename):
            add("File", "File name", "warn",
                "Remove spaces and special characters such as ( ) from the file name, for "
                "example FirstName_LastName_Resume.pdf. Some ATS systems struggle with them.")
        else:
            add("File", "File name", "pass", "The file name is clean and readable.")

    return items


# =====================================================================
# Tips and the main entry point
# =====================================================================

def build_ats_tips(table, title, experience, search):
    tips = []
    low = [r["skill"] for r in table if r["status"] == "low" and r["type"] == "hard"]
    if low:
        tips.append("The job mentions these skills more often than your resume does: "
                    + ", ".join(low[:5])
                    + ". Work them naturally into your project and experience bullets.")
    if title and title["status"] != "exact":
        tips.append(title["message"])
    if experience["status"] in ("below", "unknown"):
        tips.append(experience["message"])
    issues = sum(1 for i in search if i["status"] in ("fail", "warn"))
    if issues:
        tips.append(f"{issues} searchability issue(s) found. Open the ATS Checks tab for details.")
    return tips


def run_ats_checks(resume_raw, jd_raw, job_title="", filename=None):
    sections = split_sections(resume_raw)
    table = keyword_table(resume_raw, jd_raw)
    title = title_check(resume_raw, jd_raw, job_title)
    experience = experience_check(resume_raw, jd_raw, sections)
    search = searchability_checks(resume_raw, sections, filename)
    return {
        "keyword_table": table,
        "title_check": title,
        "experience_check": experience,
        "searchability": search,
        "tips": build_ats_tips(table, title, experience, search),
    }