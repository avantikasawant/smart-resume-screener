import { useEffect, useState } from 'react'
import { api } from './api'
import CandidateCard from './CandidateCard.jsx'

export default function App() {
  const [jobs, setJobs] = useState([])
  const [activeJobId, setActiveJobId] = useState(null)
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [files, setFiles] = useState([])
  const [candidates, setCandidates] = useState([])
  const [creating, setCreating] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    api.listJobs().then(setJobs).catch(() => {})
  }, [])

  useEffect(() => {
    if (activeJobId) {
      api.listCandidates(activeJobId).then(setCandidates).catch(() => {})
    } else {
      setCandidates([])
    }
  }, [activeJobId])

  async function handleCreateJob(e) {
    e.preventDefault()
    if (!title.trim() || !description.trim()) return
    setCreating(true)
    setError('')
    try {
      const job = await api.createJob(title.trim(), description.trim())
      setJobs([job, ...jobs])
      setActiveJobId(job.id)
      setTitle('')
      setDescription('')
    } catch (err) {
      setError(err.message)
    } finally {
      setCreating(false)
    }
  }

  async function handleUpload() {
    if (!activeJobId || files.length === 0) return
    setUploading(true)
    setError('')
    try {
      await api.uploadResumes(activeJobId, files)
      const updated = await api.listCandidates(activeJobId)
      setCandidates(updated)
      setFiles([])
    } catch (err) {
      setError(err.message)
    } finally {
      setUploading(false)
    }
  }

  const activeJob = jobs.find((j) => j.id === activeJobId)

  return (
    <div className="app">
      <header className="app-header">
        <h1>Smart Resume Screener</h1>
        <span className="eyebrow">LLM-scored candidate matching</span>
      </header>

      <div className="layout">
        <div>
          <div className="panel">
            <h2>1. Job description</h2>
            <form onSubmit={handleCreateJob}>
              <label htmlFor="title">Role title</label>
              <input
                id="title"
                type="text"
                placeholder="e.g. Backend Engineer"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
              />

              <label htmlFor="description">Description &amp; requirements</label>
              <textarea
                id="description"
                rows={7}
                placeholder="Paste the full job description here..."
                value={description}
                onChange={(e) => setDescription(e.target.value)}
              />

              <button className="primary" type="submit" disabled={creating}>
                {creating && <span className="spinner" />}
                {creating ? 'Creating...' : 'Create job'}
              </button>
            </form>
          </div>

          <div className="panel">
            <h2>2. Active job</h2>
            <label htmlFor="job-select">Screening for</label>
            <select
              id="job-select"
              value={activeJobId || ''}
              onChange={(e) => setActiveJobId(Number(e.target.value) || null)}
            >
              <option value="">Select a job...</option>
              {jobs.map((j) => (
                <option key={j.id} value={j.id}>
                  {j.title}
                </option>
              ))}
            </select>

            <label htmlFor="resume-files" style={{ marginBottom: 0 }}>
              Resumes (PDF or .txt)
            </label>
            <label className="file-drop" htmlFor="resume-files">
              {files.length > 0 ? `${files.length} file(s) selected` : 'Click to choose resume files'}
              <input
                id="resume-files"
                type="file"
                multiple
                accept=".pdf,.txt"
                onChange={(e) => setFiles(Array.from(e.target.files))}
              />
            </label>
            {files.length > 0 && (
              <div className="file-list">{files.map((f) => f.name).join(', ')}</div>
            )}

            <button
              className="primary"
              onClick={handleUpload}
              disabled={!activeJobId || files.length === 0 || uploading}
            >
              {uploading && <span className="spinner" />}
              {uploading ? 'Scoring resumes...' : 'Upload & score'}
            </button>

            {error && <div className="error">{error}</div>}
          </div>
        </div>

        <div>
          <div className="candidates-header">
            <h2>{activeJob ? `Candidates for ${activeJob.title}` : 'Candidates'}</h2>
            <span className="count-tag">{candidates.length} ranked</span>
          </div>

          {candidates.length === 0 ? (
            <div className="empty-state">
              {activeJobId
                ? 'No resumes scored yet. Upload some on the left to see ranked matches here.'
                : 'Create or select a job to start screening resumes.'}
            </div>
          ) : (
            candidates.map((c, i) => <CandidateCard key={c.id} candidate={c} rank={i + 1} />)
          )}
        </div>
      </div>
    </div>
  )
}
