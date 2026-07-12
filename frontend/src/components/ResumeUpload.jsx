import { useState, useRef } from 'react'

export default function ResumeUpload({ resumes, onUpload, uploading }) {
  const [dragging, setDragging] = useState(false)
  const inputRef = useRef(null)

  const handleFiles = (fileList) => {
    const files = Array.from(fileList).filter(
      (f) => f.name.endsWith('.pdf') || f.name.endsWith('.txt')
    )
    if (files.length) onUpload(files)
  }

  return (
    <div className="panel">
      <p className="panel-title">
        Resumes <span className="count">[{resumes.length}]</span>
      </p>

      <div
        className={`dropzone ${dragging ? 'dragging' : ''}`}
        onClick={() => inputRef.current?.click()}
        onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault()
          setDragging(false)
          handleFiles(e.dataTransfer.files)
        }}
      >
        <strong>Drop resumes here</strong> or click to browse
        <div className="helper-text">Accepts .pdf and .txt — multiple files supported</div>
      </div>

      <input
        ref={inputRef}
        type="file"
        accept=".pdf,.txt"
        multiple
        hidden
        onChange={(e) => { handleFiles(e.target.files); e.target.value = '' }}
      />

      {resumes.length > 0 && (
        <ul className="file-list">
          {resumes.map((r) => (
            <li key={r.id} className="file-row done">
              <span className="name">{r.candidate_name || r.filename}</span>
              <span>{r.skills?.length || 0} skills parsed</span>
            </li>
          ))}
        </ul>
      )}

      {uploading > 0 && (
        <div className="scanning-row">
          <span className="scan-pulse" />
          parsing {uploading} resume{uploading > 1 ? 's' : ''}…
        </div>
      )}
    </div>
  )
}
