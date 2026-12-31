import React from 'react'

const NAV_ITEMS = [
  { id: 'dashboard', label: 'Dashboard' },
  { id: 'why-stuck', label: 'Why stuck?' },
  { id: 'approvals', label: 'Approvals' },
  { id: 'requirements', label: 'Requirements' },
  { id: 'migration', label: 'Migration & tests' },
  { id: 'reports', label: 'Reports' },
]

export default function AppShell({
  activeTab,
  onSelectTab,
  userEmail,
  mode,
  banner,
  onDismissBanner,
  onSearch,
  onSignOut,
  children,
}) {
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="sidebar-brand">ForgeERP</div>
        {NAV_ITEMS.map((item) => (
          <button
            key={item.id}
            className={`nav-item ${activeTab === item.id ? 'active' : ''}`}
            onClick={() => onSelectTab(item.id)}
          >
            {item.label}
          </button>
        ))}
        <div style={{ marginTop: 'auto', paddingTop: 20, fontSize: 12, color: '#94a3b8' }}>
          <div>{userEmail || 'consultant@retail.example'}</div>
          <button
            style={{
              background: 'none',
              border: 'none',
              color: '#818cf8',
              cursor: 'pointer',
              marginTop: 6,
              fontSize: 12,
            }}
            onClick={onSignOut}
          >
            Sign out
          </button>
        </div>
      </aside>

      <main className="main-area">
        <div className="topbar">
          <input
            className="input topbar-search"
            placeholder="Search orders, invoices, vendors"
            onKeyDown={(e) => {
              if (e.key === 'Enter' && e.target.value.trim()) onSearch(e.target.value.trim())
            }}
          />
          <div className="topbar-status">Retail · Test site · {mode || 'Read-only'}</div>
        </div>

        {banner && (
          <div
            className="card"
            style={{
              marginBottom: 18,
              padding: '12px 18px',
              background: '#eef2ff',
              borderColor: '#c7d2fe',
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
            }}
          >
            <span style={{ fontSize: 13, fontWeight: 500 }}>{banner}</span>
            <button
              style={{ background: 'none', border: 'none', cursor: 'pointer', fontWeight: 700 }}
              onClick={onDismissBanner}
            >
              ×
            </button>
          </div>
        )}

        {children}
      </main>
    </div>
  )
}
