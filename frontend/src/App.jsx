import { useEffect, useRef, useState } from "react";
import "./App.css";
import Improve from "./Improve";
import { KeywordsTab, AtsChecksTab } from "./AtsPanels";
import { API_BASE } from "./config";

const API_URL = `${API_BASE}/analyze`;

const STEPS = [
  "Reading your resume",
  "Matching meaning and keywords",
  "Checking skills and requirements",
  "Building your report",
];

const TABS = [
  "Overview", "Skills", "Keywords", "ATS Checks", "Requirements", "Tips", "Improve",
];

const SAMPLE_JD = `We are looking for a Frontend Developer with 2-3 years of experience.
Strong knowledge of HTML, CSS, JavaScript and responsive design.
Experience with React and Next.js.
Familiarity with REST APIs, Git and databases.
Knowledge of website speed optimization and basic SEO.
Good problem-solving and communication skills.`;

function scoreColor(score) {
  if (score >= 75) return "#16a34a";
  if (score >= 55) return "#65a30d";
  if (score >= 35) return "#d97706";
  return "#dc2626";
}

function useCountUp(target, duration = 1000) {
  const [value, setValue] = useState(0);
  useEffect(() => {
    let frame;
    const start = performance.now();
    const tick = (now) => {
      const progress = Math.min((now - start) / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      setValue(target * eased);
      if (progress < 1) frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [target, duration]);
  return value;
}

function ScoreMeter({ score }) {
  const animated = useCountUp(score);
  const radius = 72;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (animated / 100) * circumference;

  return (
    <svg width="190" height="190" viewBox="0 0 190 190">
      <circle cx="95" cy="95" r={radius} className="meter-track" />
      <circle
        cx="95" cy="95" r={radius} fill="none"
        stroke={scoreColor(score)} strokeWidth="14" strokeLinecap="round"
        strokeDasharray={circumference} strokeDashoffset={offset}
        transform="rotate(-90 95 95)"
      />
      <text x="95" y="107" textAnchor="middle" className="meter-text">
        {Math.round(animated)}%
      </text>
    </svg>
  );
}

function Bar({ label, value }) {
  const [width, setWidth] = useState(0);
  useEffect(() => {
    const id = requestAnimationFrame(() => setWidth(Math.min(value, 100)));
    return () => cancelAnimationFrame(id);
  }, [value]);

  return (
    <div className="bar-row">
      <div className="bar-label">
        <span>{label}</span>
        <span>{Math.round(value)}%</span>
      </div>
      <div className="bar-track">
        <div className="bar-fill" style={{ width: `${width}%` }} />
      </div>
    </div>
  );
}

function SkillGroup({ title, skills, type }) {
  return (
    <div className="skill-group">
      <h4>{title} ({skills.length})</h4>
      {skills.length === 0 ? (
        <p className="muted">None</p>
      ) : (
        <div className="chips">
          {skills.map((s) => (
            <span key={s} className={`chip ${type}`}>{s}</span>
          ))}
        </div>
      )}
    </div>
  );
}

function UploadBox({ file, onPick }) {
  const [drag, setDrag] = useState(false);
  const inputRef = useRef(null);

  return (
    <div
      className={`upload ${drag ? "drag" : ""} ${file ? "has-file" : ""}`}
      role="button"
      tabIndex={0}
      onClick={() => inputRef.current.click()}
      onKeyDown={(e) => e.key === "Enter" && inputRef.current.click()}
      onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
      onDragLeave={() => setDrag(false)}
      onDrop={(e) => {
        e.preventDefault();
        setDrag(false);
        onPick(e.dataTransfer.files[0]);
      }}
    >
      <input
        ref={inputRef} type="file" accept=".pdf,.docx" hidden
        onChange={(e) => onPick(e.target.files[0])}
      />
      <div className="upload-icon">{file ? "📄" : "⬆️"}</div>
      {file ? (
        <>
          <strong>{file.name}</strong>
          <span className="muted">Click or drop to replace</span>
        </>
      ) : (
        <>
          <strong>Drag and drop your resume</strong>
          <span className="muted">or click to browse (PDF or DOCX)</span>
        </>
      )}
    </div>
  );
}

export default function App() {
  const [file, setFile] = useState(null);
  const [jd, setJd] = useState("");
  const [jobTitle, setJobTitle] = useState("");
  const [loading, setLoading] = useState(false);
  const [step, setStep] = useState(0);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const [tab, setTab] = useState("Overview");
  const [editedText, setEditedText] = useState("");
  const [baseScore, setBaseScore] = useState(0);
  const [analysisId, setAnalysisId] = useState(0);
  const resultsRef = useRef(null);

  const [theme, setTheme] = useState(() => {
    const saved = localStorage.getItem("theme");
    if (saved) return saved;
    return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  });

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem("theme", theme);
  }, [theme]);

  useEffect(() => {
    fetch(API_BASE + "/").catch(() => {});
  }, []);

  // moves the progress steps forward while the server is working
  useEffect(() => {
    if (!loading) return;
    setStep(0);
    const id = setInterval(
      () => setStep((s) => Math.min(s + 1, STEPS.length - 1)),
      1800
    );
    return () => clearInterval(id);
  }, [loading]);

  // scrolls to the results after a new analysis (not after a re-analyze)
  useEffect(() => {
    if (analysisId > 0 && resultsRef.current) {
      resultsRef.current.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }, [analysisId]);

  function chooseFile(f) {
    if (!f) return;
    const name = f.name.toLowerCase();
    if (!name.endsWith(".pdf") && !name.endsWith(".docx")) {
      setError("Only PDF and DOCX files are supported.");
      return;
    }
    setError("");
    setFile(f);
  }

  async function handleAnalyze() {
    setError("");
    setResult(null);

    if (!file) return setError("Please choose a resume file (PDF or DOCX).");
    if (jd.trim().split(/\s+/).length < 10)
      return setError("Please paste a longer job description.");

    const formData = new FormData();
    formData.append("resume", file);
    formData.append("job_description", jd);
    formData.append("job_title", jobTitle);

    setLoading(true);
    try {
      const res = await fetch(API_URL, { method: "POST", body: formData });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(
          typeof data.detail === "string" ? data.detail : "Something went wrong."
        );
      }
      setResult(data);
      setTab("Overview");
      setEditedText(data.resume_text || "");
      setBaseScore(data.overall_score);
      setAnalysisId((n) => n + 1);
    } catch (err) {
      setError(
        err.message === "Failed to fetch"
          ? "Cannot reach the server. Is the backend running?"
          : err.message
      );
    } finally {
      setLoading(false);
    }
  }

  const matched = result ? result.skills.matched.length : 0;
  const totalJobSkills = result ? matched + result.skills.missing.length : 0;
  const requirements = result?.other_requirements || [];
  const color = result ? scoreColor(result.overall_score) : "#4f46e5";

  return (
    <>
      <nav className="nav">
        <div className="nav-inner">
          <div className="logo">◆ ResumeAI</div>
          <button
            className="icon-btn"
            onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
            aria-label="Toggle dark mode"
          >
            {theme === "dark" ? "☀️" : "🌙"}
          </button>
        </div>
      </nav>

      <main className="container">
        <section className="hero">
          <span className="badge">NLP · Embeddings · ATS report</span>
          <h1>
            See how well your resume <span className="gradient">fits the job</span>
          </h1>
          <p className="muted">
            Upload your resume, paste a job description, and get a match score,
            a skill gap report, ATS checks, and suggestions to improve.
          </p>
        </section>

        <section className="card">
          <div className="inputs">
            <div>
              <label className="field-label">Resume</label>
              <UploadBox file={file} onPick={chooseFile} />
            </div>
            <div>
              <div className="label-row">
                <label className="field-label">Job description</label>
                <button className="link-btn" onClick={() => setJd(SAMPLE_JD)}>
                  Use sample
                </button>
              </div>
              <textarea
                rows="9"
                placeholder="Paste the job description here..."
                value={jd}
                onChange={(e) => setJd(e.target.value)}
              />
              <span className="muted small">
                {jd.trim() ? jd.trim().split(/\s+/).length : 0} words
              </span>
            </div>
          </div>

          <div className="title-row">
            <label className="field-label">Job title (optional)</label>
            <input
              className="text-input"
              type="text"
              placeholder="e.g. React Developer (detected from the job description if empty)"
              value={jobTitle}
              onChange={(e) => setJobTitle(e.target.value)}
            />
          </div>

          {error && <div className="error">{error}</div>}

          <button className="primary-btn" onClick={handleAnalyze} disabled={loading}>
            {loading ? "Analyzing..." : "Analyze resume"}
          </button>
          <p className="muted small center-text">
            Your resume is analyzed on the server and is not stored.
          </p>

          {loading && (
            <ul className="steps">
              {STEPS.map((s, i) => (
                <li key={s} className={i < step ? "done" : i === step ? "active" : ""}>
                  <span className="step-dot">
                    {i < step ? "✓" : i === step ? <span className="spinner" /> : ""}
                  </span>
                  {s}
                </li>
              ))}
            </ul>
          )}
        </section>

        {result && (
          <section ref={resultsRef} className="results">
            <div className="card summary">
              <ScoreMeter score={result.overall_score} />
              <div className="summary-text">
                <span
                  className="verdict"
                  style={{ background: color + "22", color }}
                >
                  {result.verdict}
                </span>
                <h2>
                  {totalJobSkills > 0
                    ? `${matched} of ${totalJobSkills} job skills found on your resume`
                    : "No specific skills detected in this job description"}
                </h2>
                <p className="muted">
                  Check the tabs below for the full breakdown, ATS checks, missing
                  skills and suggestions.
                </p>
              </div>
            </div>

            <div className="card">
              <div className="tabs">
                {TABS.map((t) => (
                  <button
                    key={t}
                    className={`tab ${tab === t ? "active" : ""}`}
                    onClick={() => setTab(t)}
                  >
                    {t}
                  </button>
                ))}
              </div>

              {tab === "Overview" && (
                <div>
                  <h3>Score breakdown</h3>
                  <Bar label="Meaning similarity" value={result.breakdown.embedding_similarity} />
                  <Bar label="Keyword similarity" value={result.breakdown.tfidf_similarity} />
                  <Bar label="Skill coverage" value={result.breakdown.skill_coverage} />

                  <h3>Resume sections</h3>
                  <div className="chips">
                    {Object.entries(result.sections).map(([name, present]) => (
                      <span key={name} className={`chip ${present ? "good" : "bad"}`}>
                        {present ? "✓" : "✗"} {name}
                      </span>
                    ))}
                  </div>
                  <p className="muted">
                    Measurable achievements found: {result.achievements_found}
                  </p>
                </div>
              )}

              {tab === "Skills" && (
                <div>
                  <SkillGroup title="Matched" skills={result.skills.matched} type="good" />
                  <SkillGroup title="Missing" skills={result.skills.missing} type="bad" />
                  <SkillGroup title="Extra on your resume" skills={result.skills.extra} type="neutral" />
                </div>
              )}

              {tab === "Keywords" && <KeywordsTab rows={result.keyword_table} />}

              {tab === "ATS Checks" && <AtsChecksTab result={result} />}

              {tab === "Requirements" && (
                <div>
                  <p className="muted">
                    Other things the job mentions that are not in the skill list.
                    The score shows how close your resume is in meaning.
                  </p>
                  {requirements.length === 0 ? (
                    <p>No extra requirements found.</p>
                  ) : (
                    requirements.map((r) => (
                      <div key={r.phrase} className="req-row">
                        <div className="req-top">
                          <span className="req-phrase">{r.phrase}</span>
                          <span className={`chip ${r.covered ? "good" : "bad"}`}>
                            {r.covered ? "Covered" : "Not found"}
                          </span>
                        </div>
                        <Bar label="Closeness to your resume" value={r.score} />
                      </div>
                    ))
                  )}
                </div>
              )}

              {tab === "Tips" && (
                <ol className="tips">
                  {result.tips.map((t, i) => (
                    <li key={i}>{t}</li>
                  ))}
                </ol>
              )}

              {tab === "Improve" && (
                <Improve
                  result={result}
                  jd={jd}
                  text={editedText}
                  setText={setEditedText}
                  baseScore={baseScore}
                  onResult={setResult}
                  jobTitle={jobTitle}
                  filename={file ? file.name : ""}
                />
              )}
            </div>
          </section>
        )}
      </main>

      <footer className="footer">
        Built with React, FastAPI, scikit-learn and sentence-transformers
      </footer>
    </>
  );
}