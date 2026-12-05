import { useState } from "react";
import { API_BASE } from "./config";

const ANALYZE_URL = `${API_BASE}/analyze-text`;
const BUILD_URL = `${API_BASE}/generate-resume`;
const HEADING = "Additional Skills:";

// whole-word check, so "git" does not match "digital"
function hasKeyword(text, kw) {
  const escaped = kw.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  return new RegExp(`(^|[^a-z0-9])${escaped}($|[^a-z0-9])`, "i").test(text);
}

// adds the keyword to an "Additional Skills:" line, creating it if needed
function addKeyword(text, kw) {
  const lines = text.split("\n");
  const idx = lines.findIndex((l) =>
    l.trim().toLowerCase().startsWith(HEADING.toLowerCase())
  );
  if (idx === -1) {
    return text.replace(/\s+$/, "") + `\n\n${HEADING} ${kw}`;
  }
  const base = lines[idx].replace(/[\s,]+$/, "");
  lines[idx] = base.endsWith(":") ? `${base} ${kw}` : `${base}, ${kw}`;
  return lines.join("\n");
}

function saveBlob(blob, filename) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

export default function Improve({
  result, jd, text, setText, baseScore, onResult, jobTitle, filename,
}) {
  const [loading, setLoading] = useState(false);
  const [building, setBuilding] = useState(false);
  const [error, setError] = useState("");
  const [copied, setCopied] = useState(false);

  const uncovered = (result.other_requirements || [])
    .filter((r) => !r.covered)
    .map((r) => r.phrase);
  const keywords = [...new Set([...result.skills.missing, ...uncovered])];

  const delta = Math.round((result.overall_score - baseScore) * 10) / 10;

  function friendlyError(err) {
    return err.message === "Failed to fetch"
      ? "Cannot reach the server. Is the backend running?"
      : err.message;
  }

  function addAll() {
    let t = text;
    keywords.forEach((kw) => {
      if (!hasKeyword(t, kw)) t = addKeyword(t, kw);
    });
    setText(t);
  }

  async function reanalyze() {
    setError("");
    setLoading(true);
    try {
      const res = await fetch(ANALYZE_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          resume_text: text,
          job_description: jd,
          job_title: jobTitle,
          filename: filename,
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(
          typeof data.detail === "string" ? data.detail : "Something went wrong."
        );
      }
      onResult(data);
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setLoading(false);
    }
  }

  async function downloadDocx() {
    setError("");
    setBuilding(true);
    try {
      const res = await fetch(BUILD_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ resume_text: text }),
      });
      if (!res.ok) {
        const data = await res.json();
        throw new Error(
          typeof data.detail === "string" ? data.detail : "Could not build the file."
        );
      }
      saveBlob(await res.blob(), "improved_resume.docx");
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setBuilding(false);
    }
  }

  function downloadTxt() {
    saveBlob(new Blob([text], { type: "text/plain" }), "edited_resume.txt");
  }

  async function copy() {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      setError("Could not copy. Select the text and copy it manually.");
    }
  }

  return (
    <div>
      <div className="improve-note">
        Only add keywords for skills you genuinely have. They work best when they
        also appear in your project or experience bullets, not only in a skills list.
      </div>

      <h3>Keywords the job wants</h3>
      {keywords.length === 0 ? (
        <p className="muted">Nothing missing. Your resume covers everything we detected.</p>
      ) : (
        <>
          <button
            className="secondary-btn"
            onClick={addAll}
            style={{ marginBottom: 12 }}
          >
            Add all missing keywords
          </button>
          <div className="chips">
            {keywords.map((kw) => {
              const added = hasKeyword(text, kw);
              return (
                <button
                  key={kw}
                  className={`kw-chip ${added ? "added" : ""}`}
                  disabled={added}
                  onClick={() => setText(addKeyword(text, kw))}
                >
                  {added ? "✓" : "+"} {kw}
                </button>
              );
            })}
          </div>
        </>
      )}

      <h3>Edit your resume text</h3>
      <p className="muted small">
        This is the plain text extracted from your file, so the layout is not
        shown. Edit it freely, then re-analyze or download it as a Word file.
      </p>
      <textarea
        className="editor"
        value={text}
        onChange={(e) => setText(e.target.value)}
        spellCheck={false}
      />

      {error && <div className="error">{error}</div>}

      <div className="btn-row">
        <button className="primary-btn inline" onClick={reanalyze} disabled={loading}>
          {loading ? "Re-analyzing..." : "Re-analyze"}
        </button>
        <button className="secondary-btn" onClick={downloadDocx} disabled={building}>
          {building ? "Building..." : "Download as DOCX"}
        </button>
        <button className="secondary-btn" onClick={copy}>
          {copied ? "Copied!" : "Copy text"}
        </button>
        <button className="secondary-btn" onClick={downloadTxt}>
          Download .txt
        </button>
      </div>

      <p className="delta">
        Score: {Math.round(baseScore)}% → <strong>{Math.round(result.overall_score)}%</strong>
        {delta !== 0 && (
          <span className={delta > 0 ? "up" : "down"}>
            {" "}({delta > 0 ? "+" : ""}{delta})
          </span>
        )}
      </p>
    </div>
  );
}