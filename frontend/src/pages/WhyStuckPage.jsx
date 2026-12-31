import React from 'react'
import StatusPill from '../components/StatusPill'

export default function WhyStuckPage({
  query,
  onChangeQuery,
  onDiagnose,
  result,
  onSendForApproval,
  onNotifyWarehouse,
}) {
  return (
    <>
      <h1 className="page-title">Why is this stuck?</h1>
      <div className="card" style={{ marginBottom: 20 }}>
        <div style={{ fontWeight: 700, marginBottom: 12 }}>Ask about any order, invoice or payment</div>
        <input className="input" style={{ marginBottom: 14 }} value={query} onChange={(e) => onChangeQuery(e.target.value)} />
        <button className="btn btn-primary" onClick={() => onDiagnose(query)}>Diagnose</button>
      </div>

      {result && (
        <div className="grid-2">
          <div className="card">
            <div style={{ fontWeight: 700, fontSize: 17, marginBottom: 8 }}>Cause found</div>
            <p style={{ fontSize: 14, color: 'var(--muted)', marginBottom: 16 }}>{result.cause_summary}</p>
            <table className="clean-table">
              <thead><tr><th>Check</th><th>Result</th></tr></thead>
              <tbody>
                {result.checks.map((c) => (
                  <tr key={c.check}>
                    <td>{c.check}</td>
                    <td>
                      <StatusPill variant={c.passed ? 'green' : 'amber'}>{c.result}</StatusPill>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
            <div>
              <div style={{ fontWeight: 700, fontSize: 17, marginBottom: 6 }}>Who acts next</div>
              <p style={{ fontSize: 14, color: 'var(--muted)' }}>{result.who_acts_next}</p>
            </div>
            {result.proposed_fix && (
              <div>
                <div style={{ fontWeight: 700, fontSize: 17, marginBottom: 6 }}>Proposed fix</div>
                <p style={{ fontSize: 14, color: 'var(--muted)', marginBottom: 16 }}>{result.proposed_fix.summary}</p>
                <button className="btn btn-primary" style={{ width: '100%', marginBottom: 10 }} onClick={onSendForApproval}>
                  Send for approval
                </button>
                <button className="btn btn-outline-primary" style={{ width: '100%' }} onClick={onNotifyWarehouse}>
                  Notify warehouse
                </button>
              </div>
            )}
          </div>
        </div>
      )}
    </>
  )
}
