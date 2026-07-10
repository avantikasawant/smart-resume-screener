function scoreClass(score) {
  if (score >= 7) return 'score-high'
  if (score >= 4) return 'score-mid'
  return 'score-low'
}

export default function CandidateCard({ candidate, rank }) {
  return (
    <div className="candidate-card">
      <div className="rank">#{rank}</div>

      <div>
        <p className="candidate-name">{candidate.filename}</p>

        {candidate.skills.length > 0 && (
          <div className="tag-row">
            {candidate.skills.slice(0, 8).map((skill) => (
              <span className="tag" key={skill}>
                {skill}
              </span>
            ))}
          </div>
        )}

        <p className="justification">{candidate.justification}</p>

        {(candidate.experience.length > 0 || candidate.education.length > 0) && (
          <details className="education-block">
            <summary>Experience &amp; education</summary>
            <ul>
              {candidate.experience.map((e, i) => (
                <li key={`exp-${i}`}>{e}</li>
              ))}
              {candidate.education.map((e, i) => (
                <li key={`edu-${i}`}>{e}</li>
              ))}
            </ul>
          </details>
        )}
      </div>

      <div className={`score-badge ${scoreClass(candidate.match_score)}`}>
        {candidate.match_score.toFixed(1)}
        <span>/ 10</span>
      </div>
    </div>
  )
}
