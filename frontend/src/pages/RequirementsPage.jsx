import React from 'react'
import StatusPill from '../components/StatusPill'

export default function RequirementsPage({
  requirements,
  onUploadNotes,
  onExportCsv,
  onAskClient,
  onTraceToTests,
}) {
  return (
    <>
      <h1 className="page-title">Requirements register</h1>
      <div style={{ display: 'flex', gap: 12, marginBottom: 20 }}>
        <button className="btn btn-primary" onClick={onUploadNotes}>
          Upload meeting notes
        </button>
        <button className="btn btn-outline-primary" onClick={onExportCsv}>
          Export CSV
        </button>
      </div>
      <div className="card" style={{ marginBottom: 20 }}>
        <table className="clean-table">
          <thead><tr><th>ID</th><th>Requirement</th><th>Source</th><th>Status</th></tr></thead>
          <tbody>
            {requirements.map((r) => (
              <tr key={r.id}>
                <td>{r.id}</td>
                <td>{r.text}</td>
                <td>{r.source}</td>
                <td>
                  <StatusPill variant={r.status === 'Signed off' ? 'green' : 'amber'}>
                    {r.status}
                  </StatusPill>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="card">
        <div style={{ fontWeight: 700, fontSize: 17, marginBottom: 8 }}>Contradiction to resolve</div>
        <p style={{ fontSize: 14, color: 'var(--muted)', marginBottom: 16 }}>Is the return window 15 or 30 days?</p>
        <div style={{ display: 'flex', gap: 12 }}>
          <button className="btn btn-primary" onClick={onAskClient}>Ask the client</button>
          <button className="btn btn-outline-primary" onClick={onTraceToTests}>Trace to tests</button>
        </div>
      </div>
    </>
  )
}
