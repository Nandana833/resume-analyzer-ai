const ICONS = { pass: "✓", warn: "!", fail: "✗", info: "i" };

const KEYWORD_STATUS = {
  ok: ["good", "Good"],
  low: ["warn", "Use more"],
  missing: ["bad", "Missing"],
};
const TITLE_STATUS = {
  exact: ["good", "Found"],
  partial: ["warn", "Partly found"],
  missing: ["bad", "Not found"],
};
const EXP_STATUS = {
  meets: ["good", "Meets"],
  below: ["bad", "Below"],
  unknown: ["warn", "Unclear"],
  none: ["neutral", "Not specified"],
};

export function KeywordsTab({ rows }) {
  if (!rows || rows.length === 0) {
    return <p className="muted">No known skills were found in this job description.</p>;
  }
  return (
    <div>
      <p className="muted">
        How often each skill appears in the job description and in your resume.
        "Use more" means the job mentions it more often than your resume does.
      </p>
      <div className="table-wrap">
        <table className="kw-table">
          <thead>
            <tr>
              <th>Skill</th>
              <th>Resume</th>
              <th>Job</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => {
              const [cls, text] = KEYWORD_STATUS[r.status];
              return (
                <tr key={r.skill}>
                  <td>
                    {r.skill}
                    {r.type === "soft" && <span className="soft-tag">soft</span>}
                  </td>
                  <td>{r.resume}</td>
                  <td>{r.job}</td>
                  <td><span className={`chip ${cls}`}>{text}</span></td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export function AtsChecksTab({ result }) {
  const t = result.title_check;
  const e = result.experience_check;

  const groups = {};
  (result.searchability || []).forEach((item) => {
    (groups[item.group] = groups[item.group] || []).push(item);
  });

  return (
    <div>
      <div className="check-card">
        <div className="check-head">
          <h3>Job title match</h3>
          {t && (
            <span className={`chip ${TITLE_STATUS[t.status][0]}`}>
              {TITLE_STATUS[t.status][1]}
            </span>
          )}
        </div>
        {t ? (
          <>
            <p className="check-title">{t.title}</p>
            <p>{t.message}</p>
            {t.source === "detected" && (
              <p className="muted small">
                Detected from the job description. Type a job title in the form to override it.
              </p>
            )}
          </>
        ) : (
          <p className="muted">
            No job title was entered or detected. Add one in the form to check it.
          </p>
        )}
      </div>

      {e && (
        <div className="check-card">
          <div className="check-head">
            <h3>Experience level</h3>
            <span className={`chip ${EXP_STATUS[e.status][0]}`}>
              {EXP_STATUS[e.status][1]}
            </span>
          </div>
          <p>{e.message}</p>
        </div>
      )}

      {Object.entries(groups).map(([group, items]) => (
        <div className="check-card" key={group}>
          <div className="check-head"><h3>{group}</h3></div>
          {items.map((item) => (
            <div className="check-row" key={item.label}>
              <span className={`check-icon ${item.status}`}>{ICONS[item.status]}</span>
              <div>
                <strong>{item.label}</strong>
                <div className="muted">{item.message}</div>
              </div>
            </div>
          ))}
        </div>
      ))}
    </div>
  );
}