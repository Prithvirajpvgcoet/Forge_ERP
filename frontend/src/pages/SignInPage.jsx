import React, { useState } from 'react'
import { api, setToken } from '../services/api'

export default function SignInPage({ onSignedIn, onBack }) {
  const [email, setEmail] = useState('consultant@retail.example')
  const [password, setPassword] = useState('demo-password')
  const [error, setError] = useState('')

  const handleSubmit = async (e, overrideEmail) => {
    if (e) e.preventDefault()
    setError('')
    try {
      const data = await api.login(overrideEmail || email, overrideEmail ? 'sso-bypass-demo' : password)
      setToken(data.access_token)
      onSignedIn(data.user)
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', minHeight: '100vh' }}>
      <div
        style={{
          background: 'radial-gradient(circle at 25% 25%, #2e2a72 0%, #0b0d17 60%, #082f3a 100%)',
          color: '#ffffff',
          padding: 48,
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'space-between',
        }}
      >
        <div style={{ fontWeight: 700, fontSize: 20 }}>ForgeERP</div>
        <div style={{ fontSize: 44, fontWeight: 700, lineHeight: 1.15 }}>
          Diagnose.<br />Approve.<br />Verify.
        </div>
        <div style={{ border: '1px solid rgba(255,255,255,0.2)', borderRadius: 12, padding: '14px 18px', fontSize: 13, color: '#cbd5e1' }}>
          Nothing is written to your ERP without your approval.
        </div>
      </div>

      <div style={{ background: '#ffffff', display: 'flex', alignItems: 'center', justifyContent: 'center', padding: 40 }}>
        <form onSubmit={handleSubmit} style={{ width: '100%', maxWidth: 380 }}>
          <h2 style={{ fontSize: 28, fontWeight: 700, marginBottom: 20 }}>Welcome back</h2>
          <button
            type="button"
            className="btn btn-outline"
            style={{ width: '100%', marginBottom: 16 }}
            onClick={() => handleSubmit(null, 'consultant@retail.example')}
          >
            Continue with company SSO
          </button>
          <div style={{ textAlign: 'center', fontSize: 12, color: 'var(--muted)', marginBottom: 16 }}>or use email</div>
          <label style={{ display: 'block', fontSize: 13, fontWeight: 600, marginBottom: 6 }}>Work email</label>
          <input className="input" style={{ marginBottom: 14 }} value={email} onChange={(e) => setEmail(e.target.value)} />
          <label style={{ display: 'block', fontSize: 13, fontWeight: 600, marginBottom: 6 }}>Password</label>
          <input className="input" type="password" style={{ marginBottom: 18 }} value={password} onChange={(e) => setPassword(e.target.value)} />
          {error && <div style={{ color: '#b91c1c', fontSize: 13, marginBottom: 12 }}>{error}</div>}
          <button type="submit" className="btn btn-primary" style={{ width: '100%', marginBottom: 14 }}>Sign in</button>
          <div style={{ textAlign: 'center' }}>
            <button type="button" onClick={onBack} style={{ background: 'none', border: 'none', color: 'var(--primary)', cursor: 'pointer', fontSize: 13 }}>
              Back to home
            </button>
          </div>
          <div style={{ marginTop: 20, fontSize: 12, color: 'var(--muted)', textAlign: 'center' }}>
            Demo accounts: <code>consultant@retail.example</code> or <code>approver@retail.example</code> (password: <code>demo-password</code>)
          </div>
        </form>
      </div>
    </div>
  )
}
