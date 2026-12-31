import React from 'react'
import StatusPill from '../components/StatusPill'

export default function ApprovalsPage({ activeChange, audit, onApprove, onReject }) {
  if (!activeChange) return null

  return (
    <>
      <h1 className="page-title">Change approval</h1>
      <div className="grid-2">
        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
            <div style={{ fontWeight: 700, fontSize: 17 }}>{activeChange.title}</div>
            <StatusPill variant={activeChange.status === 'Executed' ? 'green' : 'amber'}>
              {activeChange.status}
            </StatusPill>
          </div>
          <table className="clean-table" style={{ marginBottom: 16 }}>
            <thead><tr><th>Setting</th><th>Before</th><th>After (dry run)</th></tr></thead>
            <tbody>
              {Object.keys(activeChange.after).map((k) => (
                <tr key={k}>
                  <td style={{ textTransform: 'capitalize' }}>{k.replaceAll('_', ' ')}</td>
                  <td>{String(activeChange.before[k] ?? 'None')}</td>
                  <td>{String(activeChange.after[k])}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p style={{ fontSize: 13, color: 'var(--muted)', marginBottom: 18 }}>{activeChange.test_summary}</p>
          <div style={{ display: 'flex', gap: 12 }}>
            <button className="btn btn-primary" onClick={() => onApprove(activeChange.id)}>Approve change</button>
            <button className="btn btn-outline-primary" onClick={() => onReject(activeChange.id)}>Reject</button>
          </div>
        </div>

        <div className="card">
          <div style={{ fontWeight: 700, fontSize: 17, marginBottom: 14 }}>Audit trail</div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12, fontSize: 13, color: 'var(--muted)' }}>
            {audit.slice(0, 6).map((a) => (
              <div key={a.seq}>
                <span style={{ fontWeight: 600, color: '#374151', marginRight: 8 }}>
                  {new Date(a.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                </span>
                {a.detail}
              </div>
            ))}
          </div>
        </div>
      </div>
    </>
  )
}
