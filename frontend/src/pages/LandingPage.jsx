import React from 'react'

export default function LandingPage({ onSignIn, onGetStarted }) {
  return (
    <div style={{ maxWidth: 1080, margin: '0 auto', padding: '24px 24px 64px' }}>
      <header style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 64 }}>
        <div style={{ fontWeight: 800, fontSize: 20 }}>ForgeERP</div>
        <nav style={{ display: 'flex', gap: 28, alignItems: 'center', fontSize: 14 }}>
          <a href="#how-it-works" style={{ color: '#4f46e5', textDecoration: 'none', fontWeight: 500 }}>How it works</a>
          <a href="#features" style={{ color: '#4f46e5', textDecoration: 'none', fontWeight: 500 }}>Features</a>
          <a href="#industries" style={{ color: '#4f46e5', textDecoration: 'none', fontWeight: 500 }}>Industries</a>
          <a href="#safety" style={{ color: '#4f46e5', textDecoration: 'none', fontWeight: 500 }}>Safety</a>
          <button className="btn btn-outline" onClick={onSignIn}>Sign in</button>
        </nav>
      </header>

      <section style={{ textAlign: 'center', maxWidth: 680, margin: '0 auto 48px' }}>
        <h1 style={{ fontSize: 52, fontWeight: 800, lineHeight: 1.08, letterSpacing: '-0.03em', marginBottom: 18 }}>
          Your ERP, unstuck. Every change approved.
        </h1>
        <p style={{ fontSize: 17, color: 'var(--muted)', lineHeight: 1.6, marginBottom: 28 }}>
          AI agents find problems, draft fixes and test them across your ERP. You decide what goes live.
        </p>
        <div style={{ display: 'flex', gap: 14, justifyContent: 'center' }}>
          <button className="btn btn-primary" onClick={onGetStarted}>Get started</button>
          <a className="btn btn-outline" href="#how-it-works" style={{ textDecoration: 'none' }}>See how it works</a>
        </div>
      </section>

      <div className="card" style={{ maxWidth: 560, margin: '0 auto 72px' }}>
        <div style={{ fontWeight: 700, marginBottom: 16 }}>Why is invoice INV-1042 on hold?</div>
        <div style={{ display: 'flex', justifyContent: 'space-between', padding: '12px 0', borderBottom: '1px solid #f3f4f6', fontSize: 14 }}>
          <span style={{ color: 'var(--muted)' }}>Purchase order</span>
          <span style={{ color: '#15803d', fontWeight: 600 }}>Approved</span>
        </div>
        <div style={{ display: 'flex', justifyContent: 'space-between', padding: '12px 0', borderBottom: '1px solid #f3f4f6', fontSize: 14 }}>
          <span style={{ color: 'var(--muted)' }}>Goods received</span>
          <span style={{ color: '#b45309', fontWeight: 600 }}>20 units short</span>
        </div>
        <div style={{ display: 'flex', justifyContent: 'space-between', padding: '12px 0 4px', fontSize: 14 }}>
          <span style={{ color: 'var(--muted)' }}>Next step</span>
          <span style={{ color: '#4f46e5', fontWeight: 600 }}>Warehouse to confirm</span>
        </div>
      </div>

      <section id="how-it-works" style={{ marginBottom: 64 }}>
        <h2 style={{ textAlign: 'center', fontSize: 28, fontWeight: 700, marginBottom: 24 }}>How it works</h2>
        <div className="grid-4">
          {[
            ['1 · Connect', 'Link a test site. Access starts read-only.'],
            ['2 · Diagnose', 'Agents trace the cause and show evidence.'],
            ['3 · Approve', 'Review a dry run of the exact change.'],
            ['4 · Verify', 'The change is written, read back and tested.'],
          ].map(([title, desc]) => (
            <div key={title} className="card">
              <div style={{ fontWeight: 700, marginBottom: 8 }}>{title}</div>
              <p style={{ fontSize: 13, color: 'var(--muted)', lineHeight: 1.5 }}>{desc}</p>
            </div>
          ))}
        </div>
      </section>

      <section id="features" style={{ marginBottom: 64 }}>
        <h2 style={{ textAlign: 'center', fontSize: 28, fontWeight: 700, marginBottom: 24 }}>One platform, whole lifecycle</h2>
        <div className="grid-3">
          {[
            ['Why is this stuck?', 'Plain answers on held invoices and orders.'],
            ['Requirements register', 'Every line linked to its source.'],
            ['Migration', 'Map, clean, load and reconcile data.'],
            ['Testing', 'API and browser tests with evidence.'],
            ['Ask your data', 'Reports from a plain question.'],
            ['Upgrade impact', 'See what a release may break.'],
          ].map(([title, desc]) => (
            <div key={title} className="card">
              <div style={{ fontWeight: 700, marginBottom: 6 }}>{title}</div>
              <p style={{ fontSize: 13, color: 'var(--muted)', lineHeight: 1.5 }}>{desc}</p>
            </div>
          ))}
        </div>
      </section>

      <section id="industries" style={{ marginBottom: 56 }}>
        <h2 style={{ textAlign: 'center', fontSize: 28, fontWeight: 700, marginBottom: 24 }}>Built around your business</h2>
        <div className="grid-3">
          {[
            ['Retail', 'Stockouts, price errors, returns.'],
            ['Manufacturing', 'Material shortages, work orders, scrap. On the roadmap.'],
            ['Services', 'Timesheets, billing, project overruns. On the roadmap.'],
          ].map(([title, desc]) => (
            <div key={title} className="card">
              <div style={{ fontWeight: 700, marginBottom: 6 }}>{title}</div>
              <p style={{ fontSize: 13, color: 'var(--muted)', lineHeight: 1.5 }}>{desc}</p>
            </div>
          ))}
        </div>
      </section>

      <section
        id="safety"
        style={{
          background: '#0b0d17',
          color: '#ffffff',
          borderRadius: 24,
          padding: '44px 32px',
          textAlign: 'center',
        }}
      >
        <h2 style={{ fontSize: 28, fontWeight: 700, marginBottom: 12 }}>Safe by design</h2>
        <p style={{ color: '#cbd5e1', fontSize: 14, marginBottom: 24 }}>
          Read-only first · Test before production · One approval per exact change · Full audit trail
        </p>
        <button className="btn btn-primary" onClick={onGetStarted}>Start with a test site</button>
      </section>
    </div>
  )
}
