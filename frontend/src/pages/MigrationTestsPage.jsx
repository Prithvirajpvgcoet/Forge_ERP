import React from 'react'
import StatusPill from '../components/StatusPill'

export default function MigrationTestsPage({ migration, onRunMockLoad }) {
  if (!migration) return null

  return (
    <>
      <h1 className="page-title">Migration and testing</h1>
      <div className="grid-3" style={{ marginBottom: 20 }}>
        <div className="card"><div className="stat-label">Records mapped</div><div className="stat-value">{migration.records_mapped.toLocaleString()}</div></div>
        <div className="card"><div className="stat-label">Needs cleaning</div><div className="stat-value">{migration.needs_cleaning}</div></div>
        <div className="card"><div className="stat-label">Tests passed</div><div className="stat-value">{migration.tests_passed}</div></div>
      </div>
      <div className="grid-2">
        <div className="card">
          <div style={{ fontWeight: 700, fontSize: 17, marginBottom: 14 }}>Field mapping</div>
          <table className="clean-table" style={{ marginBottom: 16 }}>
            <thead><tr><th>Old field</th><th>ERP field</th><th>Confidence</th></tr></thead>
            <tbody>
              {migration.field_mapping.map((f) => (
                <tr key={f.old_field}>
                  <td>{f.old_field}</td>
                  <td>{f.erp_field}</td>
                  <td>
                    <StatusPill variant={f.confidence === 'High' ? 'green' : 'amber'}>
                      {f.confidence}
                    </StatusPill>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <button className="btn btn-primary" onClick={onRunMockLoad}>Run mock load</button>
        </div>

        <div className="card">
          <div style={{ fontWeight: 700, fontSize: 17, marginBottom: 14 }}>Test runs</div>
          <table className="clean-table">
            <thead><tr><th>Case</th><th>Result</th></tr></thead>
            <tbody>
              {migration.test_runs.map((t) => (
                <tr key={t.id}>
                  <td>{t.case_name}</td>
                  <td>
                    <StatusPill variant={t.result === 'Fail' ? 'amber' : 'green'}>
                      {t.result}
                    </StatusPill>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </>
  )
}
