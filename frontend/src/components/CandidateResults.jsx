function bandFor(score) {
  if (score >= 7) return 'high'
  if (score >= 4) return 'mid'
  return 'low'
}

function SignalMeter({ score }) {
  const band = bandFor(score)
  const label = band === 'high' ? 'Strong fit' : band === 'mid' ? 'Partial fit' : 'Weak fit'
  return (
    <div className="signal-meter">
      <div className={`signal-score score-${band}`}>
        {score}<span className="max">/10</span>
      </div>
      <div className="signal-bar-track">
        <div className={`signal-bar-fill bar-${band}`} style={{ width: `${score * 10}%` }} />
      </div>
      <div className={`signal-label score-${band}`}>{label}</div>
    </div>
  )
}

export default function CandidateResults({ results, scanning, hasJd, hasResumes, onRunMatching }) {
  return (
    <div className="panel">
      <p className="panel-title">
        Ranked Candidates <span className="count">[{results.length}]</span>
      </p>

      {hasJd && hasResumes && (
        <button className="primary" onClick={onRunMatching} disabled={scanning} style={{ marginTop: 0, marginBottom: 18 }}>
          {scanning ? 'Scanning…' : 'Run matching against selected role'}
        </button>
      )}

      {scanning && (
        <div className="scanning-row">
          <span className="scan-pulse" />
          scoring resumes against job description…
        </div>
      )}

      {!scanning && results.length === 0 && (
        <div className="empty-state">
          <div className="glyph">{'{ }'}</div>
          {!hasResumes && <p>Upload at least one resume to begin.</p>}
          {hasResumes && !hasJd && <p>Save a job description to run matching.</p>}
          {hasResumes && hasJd && <p>Run matching to see ranked candidates here.</p>}
        </div>
      )}

      {results.length > 0 && (
        <div className="candidate-list">
          {results.map((r) => (
            <div className="candidate-card" key={r.resume_id}>
              <div>
                <p className="candidate-name">{r.candidate_name || r.filename}</p>
                <p className="candidate-filename">{r.filename}</p>
              </div>
              <SignalMeter score={r.score} />
              <p className="candidate-justification">{r.justification}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
