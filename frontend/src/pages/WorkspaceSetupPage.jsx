import React, { useState } from 'react'
import { api } from '../services/api'

export default function WorkspaceSetupPage({ onComplete }) {
  const [streams, setStreams] = useState(['retail'])
  const [url, setUrl] = useState('https://test.yourcompany.com')
  const [apiKey, setApiKey] = useState('')
  const [statusMsg, setStatusMsg] = useState('')

  const toggleStream = (id) => {
    setStreams((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]))
  }

  const handleScan = async () => {
    try {
      await api.setupWorkspace({ streams, erp: 'ERPNext', test_site_url: url, api_key: apiKey || null })
      onComplete()
    } catch (err) {
      setStatusMsg(err.message)
    }
  }

  return (
    <div style={{ maxWidth: 1020, margin: '0 auto', padding: '40px 24px' }}>
      <h1 className="page-title">Set up your workspace</h1>
      <div style={{ fontWeight: 700, marginBottom: 14 }}>1. Choose your business streams</div>
      <div className="grid-3" style={{ marginBottom: 28 }}>
        {[
          ['retail', 'Retail', 'Buy, stock, sell, return'],
          ['manufacturing', 'Manufacturing', 'Plan, buy, produce, ship'],
          ['services', 'Services', 'Quote, staff, deliver, bill'],
        ].map(([id, title, sub]) => {
          const selected = streams.includes(id)
          return (
            <div key={id} className="card" style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between', gap: 16 }}>
              <div>
                <div style={{ fontWeight: 700, marginBottom: 6 }}>{title}</div>
                <div style={{ fontSize: 13, color: 'var(--muted)' }}>{sub}</div>
              </div>
              <button className={`btn ${selected ? 'btn-primary' : 'btn-outline-primary'}`} onClick={() => toggleStream(id)}>
                {selected ? 'Selected' : 'Select'}
              </button>
            </div>
          )
        })}
      </div>

      <div style={{ fontWeight: 700, marginBottom: 14 }}>2. Connect your ERP</div>
      <div className="card">
        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', marginBottom: 20 }}>
          <span className="btn btn-primary" style={{ padding: '8px 18px', fontSize: 13 }}>ERPNext</span>
          <span className="btn btn-outline-primary" style={{ padding: '8px 18px', fontSize: 13 }}>SAP · roadmap</span>
          <span className="btn btn-outline-primary" style={{ padding: '8px 18px', fontSize: 13 }}>Oracle · roadmap</span>
          <span className="btn btn-outline-primary" style={{ padding: '8px 18px', fontSize: 13 }}>Dynamics · roadmap</span>
        </div>
        <label style={{ display: 'block', fontSize: 13, fontWeight: 600, marginBottom: 6 }}>Test site address</label>
        <input className="input" style={{ marginBottom: 14 }} value={url} onChange={(e) => setUrl(e.target.value)} />
        <label style={{ display: 'block', fontSize: 13, fontWeight: 600, marginBottom: 6 }}>API key</label>
        <input className="input" type="password" placeholder="Stored encrypted" style={{ marginBottom: 12 }} value={apiKey} onChange={(e) => setApiKey(e.target.value)} />
        <div style={{ fontSize: 13, color: 'var(--muted)', marginBottom: 18 }}>Access starts read-only.</div>
        {statusMsg && <div style={{ color: '#b91c1c', fontSize: 13, marginBottom: 10 }}>{statusMsg}</div>}
        <button className="btn btn-primary" onClick={handleScan}>Scan my ERP</button>
      </div>
    </div>
  )
}
