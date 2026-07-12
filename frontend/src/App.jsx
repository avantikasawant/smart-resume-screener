import { useEffect, useState } from 'react'
import ResumeUpload from './components/ResumeUpload.jsx'
import JobDescriptionForm from './components/JobDescriptionForm.jsx'
import CandidateResults from './components/CandidateResults.jsx'

const API_BASE = '/api'

export default function App() {
  const [resumes, setResumes] = useState([])
  const [jds, setJds] = useState([])
  const [activeJdId, setActiveJdId] = useState(null)
  const [results, setResults] = useState([])
  const [uploading, setUploading] = useState(0)
  const [scanning, setScanning] = useState(false)
  const [apiOnline, setApiOnline] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    checkHealth()
    refreshResumes()
    refreshJds()
  }, [])

  const checkHealth = async () => {
    try {
      const res = await fetch(`${API_BASE}/health`)
      setApiOnline(res.ok)
    } catch {
      setApiOnline(false)
    }
  }

  const refreshResumes = async () => {
    try {
      const res = await fetch(`${API_BASE}/resumes`)
      if (res.ok) setResumes(await res.json())
    } catch { /* handled by health check */ }
  }

  const refreshJds = async () => {
    try {
      const res = await fetch(`${API_BASE}/job-descriptions`)
      if (res.ok) {
        const data = await res.json()
        setJds(data)
        if (data.length && !activeJdId) setActiveJdId(data[0].id)
      }
    } catch { /* handled by health check */ }
  }

  const handleUpload = async (files) => {
    setError('')
    setUploading(files.length)
    for (const file of files) {
      const formData = new FormData()
      formData.append('file', file)
      try {
        const res = await fetch(`${API_BASE}/resumes`, { method: 'POST', body: formData })
        if (!res.ok) {
          const body = await res.json().catch(() => ({}))
          throw new Error(body.detail || `Failed to parse ${file.name}`)
        }
      } catch (e) {
        setError(e.message)
      }
    }
    setUploading(0)
    refreshResumes()
  }

  const handleCreateJd = async (title, text) => {
    setError('')
    try {
      const res = await fetch(`${API_BASE}/job-descriptions`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title, text }),
      })
      if (!res.ok) throw new Error('Failed to save job description')
      const jd = await res.json()
      setJds((prev) => [jd, ...prev])
      setActiveJdId(jd.id)
      setResults([])
    } catch (e) {
      setError(e.message)
    }
  }

  const handleRunMatching = async () => {
    if (!activeJdId) return
    setError('')
    setScanning(true)
    setResults([])
    try {
      const res = await fetch(`${API_BASE}/match-all`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ jd_id: activeJdId }),
      })
      if (!res.ok) throw new Error('Matching failed. Check that ANTHROPIC_API_KEY is set on the backend.')
      setResults(await res.json())
    } catch (e) {
      setError(e.message)
    }
    setScanning(false)
  }

  return (
    <div className="app-shell">
      <header className="app-header">
        <div>
          <p className="eyebrow">Candidate Signal Analysis</p>
          <h1 className="app-title">Smart Resume Screener</h1>
          <p className="app-subtitle">
            Parse resumes, extract structured candidate data, and rank fit against a job
            description using LLM-driven semantic matching.
          </p>
        </div>
        <div className="status-pill">
          <span className={`status-dot ${apiOnline === false ? 'offline' : ''}`} />
          {apiOnline === null ? 'checking API…' : apiOnline ? 'backend online' : 'backend offline'}
        </div>
      </header>

      {error && <div className="error-banner">{error}</div>}

      <div className="layout-grid">
        <div>
          <ResumeUpload resumes={resumes} onUpload={handleUpload} uploading={uploading} />
          <JobDescriptionForm
            jds={jds}
            activeJdId={activeJdId}
            onSelectJd={(id) => { setActiveJdId(id); setResults([]) }}
            onCreateJd={handleCreateJd}
          />
        </div>

        <CandidateResults
          results={results}
          scanning={scanning}
          hasJd={!!activeJdId}
          hasResumes={resumes.length > 0}
          onRunMatching={handleRunMatching}
        />
      </div>
    </div>
  )
}
