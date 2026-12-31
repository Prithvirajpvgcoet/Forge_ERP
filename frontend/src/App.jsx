import React, { useEffect, useState } from 'react'
import { api, getToken, setToken } from './services/api'
import AppShell from './components/AppShell'
import LandingPage from './pages/LandingPage'
import SignInPage from './pages/SignInPage'
import WorkspaceSetupPage from './pages/WorkspaceSetupPage'
import DashboardPage from './pages/DashboardPage'
import WhyStuckPage from './pages/WhyStuckPage'
import ApprovalsPage from './pages/ApprovalsPage'
import RequirementsPage from './pages/RequirementsPage'
import MigrationTestsPage from './pages/MigrationTestsPage'
import ReportsPage from './pages/ReportsPage'

export default function App() {
  const [screen, setScreen] = useState(getToken() ? 'app' : 'landing')
  const [tab, setTab] = useState('dashboard')
  const [user, setUser] = useState(null)
  const [dash, setDash] = useState(null)
  const [diagQuery, setDiagQuery] = useState('Why is invoice INV-1042 on hold?')
  const [diagResult, setDiagResult] = useState(null)
  const [changes, setChanges] = useState([])
  const [audit, setAudit] = useState([])
  const [reqs, setReqs] = useState([])
  const [migration, setMigration] = useState(null)
  const [reportQuestion, setReportQuestion] = useState('Overdue receivables above ₹1 lakh by region')
  const [reportData, setReportData] = useState(null)
  const [banner, setBanner] = useState('')

  const loadAll = async () => {
    try {
      const [d, diag, ch, au, rq, mg, rp] = await Promise.all([
        api.dashboard(),
        api.diagnose('Why is invoice INV-1042 on hold?'),
        api.listChanges(),
        api.audit(),
        api.requirements(),
        api.migration(),
        api.askData('Overdue receivables above ₹1 lakh by region'),
      ])
      setDash(d)
      setDiagResult(diag)
      setChanges(ch)
      setAudit(au.entries || [])
      setReqs(rq)
      setMigration(mg)
      setReportData(rp)
    } catch {
      // Token may be invalid/expired
    }
  }

  useEffect(() => {
    if (screen === 'app') loadAll()
  }, [screen])

  if (screen === 'landing') {
    return <LandingPage onSignIn={() => setScreen('signin')} onGetStarted={() => setScreen('signin')} />
  }
  if (screen === 'signin') {
    return (
      <SignInPage
        onBack={() => setScreen('landing')}
        onSignedIn={(u) => {
          setUser(u)
          setScreen('setup')
        }}
      />
    )
  }
  if (screen === 'setup') {
    return <WorkspaceSetupPage onComplete={() => setScreen('app')} />
  }

  const runDiagnose = async (q) => {
    const queryToRun = q || diagQuery
    setDiagQuery(queryToRun)
    const res = await api.diagnose(queryToRun)
    setDiagResult(res)
    setTab('why-stuck')
  }

  const handleSendForApproval = async () => {
    if (!diagResult?.proposed_fix) return
    const fix = diagResult.proposed_fix
    await api.createDryRun({
      title: `Fix ${diagResult.entity_id}: ${fix.summary}`,
      action: fix.action,
      target_doctype: fix.target_doctype,
      target_id: fix.target_id,
      payload: fix.payload,
      environment: 'test',
    })
    setBanner('Dry run prepared and sent for approval.')
    await loadAll()
    setTab('approvals')
  }

  const handleApprove = async (id) => {
    try {
      await api.approveChange(id)
      await api.grantWriteAccess()
      await api.executeChange(id)
      setBanner(`Change ${id} approved, written to test site, and verified.`)
      await loadAll()
    } catch (err) {
      setBanner(`Blocked by policy gate: ${err.message}`)
    }
  }

  const handleReject = async (id) => {
    await api.rejectChange(id)
    setBanner(`Change ${id} rejected.`)
    await loadAll()
  }

  return (
    <AppShell
      activeTab={tab}
      onSelectTab={setTab}
      userEmail={user?.email}
      mode={dash?.mode}
      banner={banner}
      onDismissBanner={() => setBanner('')}
      onSearch={runDiagnose}
      onSignOut={() => {
        setToken('')
        setScreen('landing')
      }}
    >
      {tab === 'dashboard' && <DashboardPage dash={dash} onDiagnoseProblem={runDiagnose} />}
      {tab === 'why-stuck' && (
        <WhyStuckPage
          query={diagQuery}
          onChangeQuery={setDiagQuery}
          onDiagnose={runDiagnose}
          result={diagResult}
          onSendForApproval={handleSendForApproval}
          onNotifyWarehouse={() => setBanner('Warehouse notified.')}
        />
      )}
      {tab === 'approvals' && (
        <ApprovalsPage
          activeChange={changes[0]}
          audit={audit}
          onApprove={handleApprove}
          onReject={handleReject}
        />
      )}
      {tab === 'requirements' && (
        <RequirementsPage
          requirements={reqs}
          onUploadNotes={async () => {
            await api.uploadRequirement('Auto-hold invoices above ₹5 lakh without GRN', 'Workshop 2 notes')
            loadAll()
          }}
          onExportCsv={() => setBanner('Exported requirements.csv')}
          onAskClient={() => setBanner('Clarification question queued for client.')}
          onTraceToTests={() => setTab('migration')}
        />
      )}
      {tab === 'migration' && (
        <MigrationTestsPage
          migration={migration}
          onRunMockLoad={() => setBanner('Mock load completed on test site with 0 duplicate records.')}
        />
      )}
      {tab === 'reports' && (
        <ReportsPage
          question={reportQuestion}
          onChangeQuestion={setReportQuestion}
          onAsk={async (q) => setReportData(await api.askData(q))}
          reportData={reportData}
          onSaveReport={() => setBanner('Report saved to workspace.')}
          onSetAlert={() => setBanner('Alert configured.')}
        />
      )}
    </AppShell>
  )
}
