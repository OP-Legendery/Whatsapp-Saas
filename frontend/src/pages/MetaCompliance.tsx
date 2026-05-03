import { useEffect, useState } from 'react'
import Layout from '../components/Layout'
import api from '../api/client'

interface Template {
  local_id: string
  name: string
  language: string
  category: string
  status: string
  reject_reason?: string | null
  submitted_at: string
}

const STATUS_STYLE: Record<string, string> = {
  APPROVED: '#22c55e',
  PENDING:  '#f59e0b',
  REJECTED: '#ef4444',
  ERROR:    '#ef4444',
}

export default function MetaCompliance() {
  const [clients, setClients] = useState<any[]>([])
  const [pid, setPid] = useState('')
  const [waba, setWaba] = useState('')
  const [token, setToken] = useState('')
  const [templates, setTemplates] = useState<Template[]>([])
  const [msg, setMsg] = useState('')
  const [loading, setLoading] = useState(false)

  // New template form
  const [tplName, setTplName] = useState('')
  const [tplLang, setTplLang] = useState('en_US')
  const [tplCat, setTplCat] = useState('MARKETING')
  const [tplBody, setTplBody] = useState('')

  // Opt-in form
  const [optPhone, setOptPhone] = useState('')
  const [optSource, setOptSource] = useState('manual')

  useEffect(() => {
    api.get('/admin/clients').then(r => {
      const list = r.data.clients || []
      setClients(list)
      if (list.length > 0) setPid(list[0].phone_number_id)
    }).catch(() => {})
  }, [])

  useEffect(() => {
    if (!pid) return
    refresh()
  }, [pid])

  async function refresh() {
    setLoading(true)
    try {
      const r = await api.get(`/templates?phone_number_id=${pid}`)
      setTemplates(r.data.templates || [])
    } catch { /* ignore */ }
    finally { setLoading(false) }
  }

  async function submitTemplate() {
    if (!waba || !token || !tplName || !tplBody) {
      setMsg('❌ Fill WABA id, token, template name and body')
      return
    }
    setMsg('')
    try {
      const r = await api.post('/templates/submit', {
        phone_number_id: pid,
        waba_id: waba,
        access_token: token,
        template_name: tplName,
        language: tplLang,
        category: tplCat,
        components: [
          { type: 'BODY', text: tplBody },
        ],
      })
      setMsg(r.data.ok ? '✅ Submitted' : `❌ ${r.data.reject_reason || r.data.status}`)
      setTplName(''); setTplBody('')
      await refresh()
    } catch (e: any) {
      setMsg('❌ ' + (e?.message || 'Submit failed'))
    }
  }

  async function syncTemplates() {
    if (!waba || !token) { setMsg('Need WABA id and access token to sync'); return }
    const r = await api.post('/templates/sync', { waba_id: waba, access_token: token })
    setMsg(`Synced: ${r.data.approved} approved, ${r.data.rejected} rejected`)
    await refresh()
  }

  async function recordOptIn() {
    if (!optPhone) return
    const r = await api.post('/optin', {
      phone_number_id: pid,
      user_phone: optPhone,
      source: optSource,
    })
    setMsg(r.data.ok ? `✅ Consent recorded (${r.data.consent_id})` : '❌ Error')
    setOptPhone('')
  }

  async function recordOptOut() {
    if (!optPhone) return
    const r = await api.post('/optout', {
      phone_number_id: pid,
      user_phone: optPhone,
      reason: 'admin_opt_out',
    })
    setMsg(r.data.ok ? '✅ Opt-out recorded' : '❌ Error')
    setOptPhone('')
  }

  return (
    <Layout>
      <div className="page-title">🛡️ Meta Compliance</div>
      <p style={{ color: '#64748b', marginBottom: 20, fontSize: '.875rem' }}>
        Meta requires template approval, opt-in consent, and rate-limited sending before any outbound message.
        Without these, your WABA gets flagged and messages never arrive.
      </p>

      {clients.length > 1 && (
        <div style={{ marginBottom: 20 }}>
          <select className="client-sel" value={pid} onChange={e => setPid(e.target.value)}>
            {clients.map(c => (
              <option key={c.phone_number_id} value={c.phone_number_id}>
                {c.service_name || c.phone_number_id}
              </option>
            ))}
          </select>
        </div>
      )}

      {msg && <div style={{ marginBottom: 16, padding: 10, borderRadius: 8,
        background: msg.startsWith('✅') ? '#dcfce7' : '#fee2e2' }}>{msg}</div>}

      {/* WABA creds */}
      <div className="card" style={{ marginBottom: 16 }}>
        <div style={{ fontWeight: 700, marginBottom: 12 }}>🔑 WABA Credentials</div>
        <div className="two-col">
          <div className="form-group">
            <label>WhatsApp Business Account ID (WABA ID)</label>
            <input value={waba} onChange={e => setWaba(e.target.value)}
                   placeholder="e.g. 12345678901234" />
          </div>
          <div className="form-group">
            <label>Permanent Access Token</label>
            <input value={token} onChange={e => setToken(e.target.value)} type="password"
                   placeholder="EAAG…" />
          </div>
        </div>
      </div>

      {/* Template submission */}
      <div className="card" style={{ marginBottom: 16 }}>
        <div style={{ fontWeight: 700, marginBottom: 12 }}>📝 Submit Template to Meta</div>
        <div className="two-col">
          <div className="form-group">
            <label>Template Name</label>
            <input value={tplName} onChange={e => setTplName(e.target.value)}
                   placeholder="e.g. welcome_v1 (lowercase_snake)" />
          </div>
          <div className="form-group">
            <label>Language</label>
            <select value={tplLang} onChange={e => setTplLang(e.target.value)}>
              <option value="en_US">English (US)</option>
              <option value="en">English</option>
              <option value="hi">Hindi</option>
              <option value="ta">Tamil</option>
              <option value="te">Telugu</option>
              <option value="bn">Bengali</option>
            </select>
          </div>
        </div>
        <div className="form-group">
          <label>Category</label>
          <select value={tplCat} onChange={e => setTplCat(e.target.value)}>
            <option value="MARKETING">Marketing</option>
            <option value="UTILITY">Utility</option>
            <option value="AUTHENTICATION">Authentication</option>
          </select>
        </div>
        <div className="form-group">
          <label>Body text (use &#123;&#123;1&#125;&#125; &#123;&#123;2&#125;&#125; for variables)</label>
          <textarea value={tplBody} onChange={e => setTplBody(e.target.value)} rows={4}
                    placeholder="Hi {{1}}! Thanks for signing up. Your OTP is {{2}}." />
        </div>
        <div style={{ display: 'flex', gap: 10 }}>
          <button className="btn btn-primary" onClick={submitTemplate}>Submit for approval</button>
          <button className="btn btn-secondary" onClick={syncTemplates}>Sync status from Meta</button>
        </div>
      </div>

      {/* Template list */}
      <div className="card" style={{ marginBottom: 16 }}>
        <div style={{ fontWeight: 700, marginBottom: 12 }}>📜 Your Templates</div>
        {loading ? <div>Loading…</div> : templates.length === 0 ? (
          <div style={{ color: '#94a3b8' }}>No templates submitted yet.</div>
        ) : (
          <table style={{ width: '100%', fontSize: '.875rem' }}>
            <thead>
              <tr style={{ textAlign: 'left', color: '#64748b' }}>
                <th>Name</th><th>Lang</th><th>Category</th><th>Status</th><th>Reason</th>
              </tr>
            </thead>
            <tbody>
              {templates.map(t => (
                <tr key={t.local_id} style={{ borderTop: '1px solid #f1f5f9' }}>
                  <td><code>{t.name}</code></td>
                  <td>{t.language}</td>
                  <td>{t.category}</td>
                  <td>
                    <span style={{
                      background: STATUS_STYLE[t.status] || '#64748b',
                      color: 'white', padding: '2px 8px', borderRadius: 6,
                      fontSize: '.7rem',
                    }}>{t.status}</span>
                  </td>
                  <td style={{ color: '#ef4444', fontSize: '.75rem' }}>{t.reject_reason || ''}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* Opt-in ledger */}
      <div className="card">
        <div style={{ fontWeight: 700, marginBottom: 12 }}>✅ Opt-In / Opt-Out Ledger</div>
        <p style={{ fontSize: '.8rem', color: '#64748b', marginBottom: 10 }}>
          You must prove consent before messaging any contact. Every broadcast, drip and retarget send is
          guarded against this ledger. Without it, Meta will ban the WABA.
        </p>
        <div className="two-col">
          <div className="form-group">
            <label>Phone (E.164, no +)</label>
            <input value={optPhone} onChange={e => setOptPhone(e.target.value)}
                   placeholder="e.g. 919876543210" />
          </div>
          <div className="form-group">
            <label>Source</label>
            <select value={optSource} onChange={e => setOptSource(e.target.value)}>
              <option value="manual">Manual</option>
              <option value="website_form">Website form</option>
              <option value="qr_code">QR code</option>
              <option value="import_csv">CSV import</option>
              <option value="facebook_ad">Facebook ad</option>
            </select>
          </div>
        </div>
        <div style={{ display: 'flex', gap: 10 }}>
          <button className="btn btn-primary" onClick={recordOptIn}>Record opt-in</button>
          <button className="btn btn-secondary" onClick={recordOptOut}>Record opt-out</button>
        </div>
      </div>
    </Layout>
  )
}
