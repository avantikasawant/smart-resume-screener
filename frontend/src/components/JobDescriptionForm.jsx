import { useState } from 'react'

export default function JobDescriptionForm({ jds, activeJdId, onSelectJd, onCreateJd }) {
  const [title, setTitle] = useState('')
  const [text, setText] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const handleSubmit = async () => {
    if (!text.trim()) return
    setSubmitting(true)
    await onCreateJd(title, text)
    setTitle('')
    setText('')
    setSubmitting(false)
  }

  return (
    <div className="panel">
      <p className="panel-title">Job Description</p>

      {jds.length > 0 && (
        <div className="jd-select-row">
          {jds.map((jd) => (
            <button
              key={jd.id}
              className={`jd-chip ${jd.id === activeJdId ? 'active' : ''}`}
              onClick={() => onSelectJd(jd.id)}
              type="button"
            >
              {jd.title}
            </button>
          ))}
        </div>
      )}

      <label className="field-label" htmlFor="jd-title">Role title</label>
      <input
        id="jd-title"
        type="text"
        placeholder="e.g. Backend Engineer, FastAPI"
        value={title}
        onChange={(e) => setTitle(e.target.value)}
        style={{ marginBottom: 12 }}
      />

      <label className="field-label" htmlFor="jd-text">Description</label>
      <textarea
        id="jd-text"
        rows={8}
        placeholder="Paste the full job description here…"
        value={text}
        onChange={(e) => setText(e.target.value)}
      />

      <button className="primary" onClick={handleSubmit} disabled={!text.trim() || submitting}>
        {submitting ? 'Saving…' : 'Save job description'}
      </button>
    </div>
  )
}
