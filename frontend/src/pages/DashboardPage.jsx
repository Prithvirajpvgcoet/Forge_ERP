import React from 'react'
import StatusPill from '../components/StatusPill'

export default function DashboardPage({ dash, onDiagnoseProblem }) {
  if (!dash) return null

  return (
    <>
      <h1 className="page-title">Retail operations today</h1>
      <div className="grid-3" style={{ marginBottom: 16 }}>
        <div className="card"><div className="stat-label">Stuck transactions</div><div className="stat-value">{dash.stats.stuck_transactions}</div></div>
        <div className="card"><div className="stat-label">Stockout risks</div><div className="stat-value">{dash.stats.stockout_risks}</div></div>
        <div className="card"><div className="stat-label">Unreconciled items</div><div className="stat-value">{dash.stats.unreconciled_items}</div></div>
      </div>
      <div className="card" style={{ marginBottom: 20 }}>
        <div className="stat-label">Awaiting approval</div>
        <div className="stat-value">{dash.stats.awaiting_approval}</div>
      </div>

      <div className="grid-2">
        <div className="card">
          <div style={{ fontWeight: 700, fontSize: 17, marginBottom: 14 }}>Problems ranked by impact</div>
          <table className="clean-table">
            <thead>
              <tr><th>Problem</th><th>Impact</th><th>Owner</th><th></th></tr>
            </thead>
            <tbody>
              {dash.problems.map((p) => (
                <tr key={p.id} className="clickable" onClick={() => onDiagnoseProblem(p.query)}>
                  <td>{p.problem}</td>
                  <td>{p.impact}</td>
                  <td>{p.owner}</td>
                  <td>
                    <StatusPill variant={p.badge === 'Forecast' ? 'blue' : 'amber'}>
                      {p.badge}
                    </StatusPill>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="card">
          <div style={{ fontWeight: 700, fontSize: 17, marginBottom: 16 }}>Month-end close</div>
          {dash.month_end_close.map((m) => (
            <div key={m.label} style={{ marginBottom: 16 }}>
              <div style={{ fontSize: 14, marginBottom: 8 }}>{m.label}</div>
              <div
                style={{
                  padding: '8px 14px',
                  borderRadius: 10,
                  fontSize: 13,
                  fontWeight: 600,
                  background: m.status === 'Done' ? 'var(--green-bg)' : 'var(--amber-bg)',
                  color: m.status === 'Done' ? 'var(--green-fg)' : 'var(--amber-fg)',
                }}
              >
                {m.status}
              </div>
            </div>
          ))}
        </div>
      </div>
    </>
  )
}
