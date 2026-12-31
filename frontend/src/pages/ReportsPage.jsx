import React from 'react'
import StatusPill from '../components/StatusPill'

export default function ReportsPage({
  question,
  onChangeQuestion,
  onAsk,
  reportData,
  onSaveReport,
  onSetAlert,
}) {
  return (
    <>
      <h1 className="page-title">Ask your data</h1>
      <div className="card" style={{ marginBottom: 20 }}>
        <div style={{ fontWeight: 700, marginBottom: 12 }}>Question</div>
        <input className="input" style={{ marginBottom: 14 }} value={question} onChange={(e) => onChangeQuestion(e.target.value)} />
        <button className="btn btn-primary" onClick={() => onAsk(question)}>Show report</button>
      </div>

      {reportData && (
        <>
          <div className="card" style={{ marginBottom: 20 }}>
            <div style={{ fontWeight: 700, fontSize: 17, marginBottom: 18 }}>{reportData.title}</div>
            {reportData.bars.map((b) => (
              <div key={b.region} style={{ display: 'flex', alignItems: 'center', gap: 16, marginBottom: 12 }}>
                <div style={{ width: 64, fontSize: 14 }}>{b.region}</div>
                <div style={{ flex: 1, maxWidth: 520, display: 'flex', alignItems: 'center', gap: 12 }}>
                  <div style={{ height: 28, width: `${(b.value / 8.4) * 100}%`, background: 'var(--primary)', borderRadius: 8 }} />
                  <span style={{ fontSize: 13, fontWeight: 600 }}>{b.label}</span>
                </div>
              </div>
            ))}
          </div>
          <div className="card">
            <div style={{ display: 'flex', gap: 10, marginBottom: 16 }}>
              <StatusPill variant="blue">Read-only query</StatusPill>
              <StatusPill variant="blue">Definition: {reportData.definition}</StatusPill>
            </div>
            <div style={{ display: 'flex', gap: 12 }}>
              <button className="btn btn-outline-primary" onClick={onSaveReport}>Save report</button>
              <button className="btn btn-outline-primary" onClick={onSetAlert}>Set alert</button>
            </div>
          </div>
        </>
      )}
    </>
  )
}
