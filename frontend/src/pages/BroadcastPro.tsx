import { useState } from 'react'
import Layout from '../components/Layout'
import { Zap, Users, BarChart2, Play, Pause, Plus, Copy, ChevronRight } from 'lucide-react'

const CAMPAIGNS_LIST = [
  { id: 1, name: 'Diwali Flash Sale 🪔', status: 'running', sent: 4210, opened: 2940, clicked: 840, converted: 210, revenue: '₹63,000', ab: true, variant: 'A' },
  { id: 2, name: 'New Year Offer 2025 🎉', status: 'completed', sent: 6100, opened: 4200, clicked: 1220, converted: 312, revenue: '₹94,000', ab: true, variant: 'B' },
  { id: 3, name: 'Product Restock Alert', status: 'draft', sent: 0, opened: 0, clicked: 0, converted: 0, revenue: '—', ab: false, variant: null },
  { id: 4, name: 'Win-Back: 30-Day Inactive', status: 'scheduled', sent: 0, opened: 0, clicked: 0, converted: 0, revenue: '—', ab: false, variant: null },
]

const STATUS_BADGE: Record<string, string> = {
  running: 'badge-green', completed: 'badge-blue', draft: 'badge-yellow', scheduled: 'badge-purple',
}

const AB_TEMPLATES = [
  { variant: 'A', preview: 'Hi {{1}}! 🎉 Exclusive 40% OFF just for you. Shop now: {{2}} | Reply STOP to opt out', metrics: { open: '68%', click: '24%', conv: '8.2%' } },
  { variant: 'B', preview: '{{1}}, your special deal expires tonight ⏰ Get 40% discount: {{2}} | Reply STOP to unsubscribe', metrics: { open: '71%', click: '27%', conv: '9.8%' } },
]

export default function BroadcastPro() {
  const [view, setView] = useState<'list' | 'create' | 'ab'>('list')
  const [name, setName] = useState('')
  const [template, setTemplate] = useState('')
  const [audience, setAudience] = useState('all')
  const [abMode, setAbMode] = useState(false)
  const [templateB, setTemplateB] = useState('')

  return (
    <Layout>
      <div className="page-header">
        <div>
          <h1 className="page-title">Broadcast Pro</h1>
          <div className="page-subtitle">Advanced campaigns with A/B testing, audience segmentation & analytics</div>
        </div>
        <div style={{ display: 'flex', gap: 8 }}>
          <div className="tabs" style={{ padding: 0, background: 'none', border: 'none' }}>
            {(['list', 'create', 'ab'] as const).map(v => (
              <button key={v} className={`tab${view === v ? ' active' : ''}`} onClick={() => setView(v)}>
                {v === 'list' ? '📋 Campaigns' : v === 'create' ? '➕ New Campaign' : '🧪 A/B Testing'}
              </button>
            ))}
          </div>
        </div>
      </div>

      {view === 'list' && (
        <>
          {/* Stats */}
          <div className="grid grid-4" style={{ marginBottom: 20 }}>
            {[
              { label: 'Total Sent', val: '10.3K', color: 'var(--accent)' },
              { label: 'Avg Open Rate', val: '68.4%', color: 'var(--accent-2)' },
              { label: 'Avg Click Rate', val: '22.1%', color: 'var(--accent-4)' },
              { label: 'Total Revenue', val: '₹1.57L', color: '#fbbf24' },
            ].map(s => (
              <div key={s.label} className="card" style={{ padding: '14px 16px' }}>
                <div style={{ fontSize: 10, color: 'var(--muted)', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.5px', marginBottom: 6 }}>{s.label}</div>
                <div style={{ fontSize: 24, fontFamily: "'Syne', sans-serif", fontWeight: 800, color: s.color }}>{s.val}</div>
              </div>
            ))}
          </div>

          <div className="card">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14 }}>
              <div style={{ fontWeight: 700, fontSize: 14 }}>All Campaigns</div>
              <button className="btn btn-sm" onClick={() => setView('create')} style={{ gap: 6 }}><Plus size={13} /> New Campaign</button>
            </div>
            <table>
              <thead>
                <tr><th>Campaign</th><th>Status</th><th>A/B</th><th>Sent</th><th>Opens</th><th>Clicks</th><th>Conv.</th><th>Revenue</th><th>Actions</th></tr>
              </thead>
              <tbody>
                {CAMPAIGNS_LIST.map(c => (
                  <tr key={c.id}>
                    <td style={{ fontWeight: 600 }}>{c.name}</td>
                    <td><span className={`badge ${STATUS_BADGE[c.status]}`}>{c.status}</span></td>
                    <td>{c.ab ? <span className="badge badge-purple" style={{ fontSize: 10 }}>A/B · {c.variant} wins</span> : <span style={{ color: 'var(--muted)', fontSize: 11 }}>—</span>}</td>
                    <td>{c.sent.toLocaleString()}</td>
                    <td>{c.opened > 0 ? <span style={{ color: 'var(--accent)' }}>{Math.round((c.opened / c.sent) * 100) || 0}%</span> : '—'}</td>
                    <td>{c.clicked > 0 ? <span style={{ color: 'var(--accent-2)' }}>{Math.round((c.clicked / c.sent) * 100) || 0}%</span> : '—'}</td>
                    <td>{c.converted > 0 ? <span className="badge badge-green">{c.converted}</span> : '—'}</td>
                    <td style={{ fontWeight: 600, color: 'var(--accent-4)' }}>{c.revenue}</td>
                    <td>
                      <div style={{ display: 'flex', gap: 4 }}>
                        <button className="btn btn-ghost btn-xs"><Copy size={11} /></button>
                        {c.status === 'running' ? <button className="btn btn-ghost btn-xs"><Pause size={11} /></button> : c.status === 'scheduled' ? <button className="btn btn-xs btn-success"><Play size={11} /></button> : null}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      {view === 'create' && (
        <div className="grid grid-2" style={{ gap: 20, alignItems: 'flex-start' }}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
            <div className="card">
              <h3 style={{ marginBottom: 14 }}>📣 Campaign Details</h3>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
                <div>
                  <label style={{ fontSize: 12, fontWeight: 600, color: 'var(--text-2)', display: 'block', marginBottom: 6 }}>Campaign Name</label>
                  <input value={name} onChange={e => setName(e.target.value)} placeholder="e.g. Diwali Sale 2025" />
                </div>
                <div>
                  <label style={{ fontSize: 12, fontWeight: 600, color: 'var(--text-2)', display: 'block', marginBottom: 6 }}>Target Audience</label>
                  <select value={audience} onChange={e => setAudience(e.target.value)}>
                    <option value="all">All Contacts (12,840)</option>
                    <option value="active">Active last 30d (8,420)</option>
                    <option value="inactive">Inactive 14–30d (1,840)</option>
                    <option value="leads">Hot Leads Score ≥70 (640)</option>
                    <option value="purchasers">Previous Purchasers (2,100)</option>
                  </select>
                </div>
                <div>
                  <label style={{ fontSize: 12, fontWeight: 600, color: 'var(--text-2)', display: 'block', marginBottom: 6 }}>Message Template (Variant A)</label>
                  <textarea rows={4} value={template} onChange={e => setTemplate(e.target.value)} placeholder="Hi {{1}}! 🎉 Your exclusive offer awaits..." />
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                  <label className="toggle">
                    <input type="checkbox" checked={abMode} onChange={e => setAbMode(e.target.checked)} />
                    <span className="toggle-slider" />
                  </label>
                  <span style={{ fontSize: 13, fontWeight: 600 }}>Enable A/B Testing</span>
                  <span className="badge badge-purple" style={{ fontSize: 10 }}>Recommended</span>
                </div>
                {abMode && (
                  <div>
                    <label style={{ fontSize: 12, fontWeight: 600, color: 'var(--text-2)', display: 'block', marginBottom: 6 }}>Message Template (Variant B)</label>
                    <textarea rows={4} value={templateB} onChange={e => setTemplateB(e.target.value)} placeholder="Different angle for the same offer..." />
                  </div>
                )}
                <button className="btn btn-gradient" style={{ gap: 8 }}><Zap size={14} /> Launch Campaign</button>
              </div>
            </div>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
            <div className="card">
              <h3 style={{ marginBottom: 12 }}>📱 Message Preview</h3>
              <div style={{ background: '#075e54', borderRadius: 14, padding: 16, minHeight: 120 }}>
                <div style={{ background: '#dcf8c6', borderRadius: '12px 12px 2px 12px', padding: '10px 14px', fontSize: 13.5, color: '#111', maxWidth: '85%', marginLeft: 'auto' }}>
                  {template || <span style={{ color: '#aaa' }}>Your message will appear here…</span>}
                </div>
              </div>
            </div>
            <div className="card">
              <h3 style={{ marginBottom: 12 }}>📊 Estimated Reach</h3>
              {[
                { label: 'Recipients', val: audience === 'all' ? '12,840' : audience === 'active' ? '8,420' : '640', color: 'var(--accent)' },
                { label: 'Est. Opens', val: '~8,700', color: 'var(--accent-2)' },
                { label: 'Est. Clicks', val: '~2,400', color: 'var(--accent-4)' },
                { label: 'Est. Revenue', val: '₹72,000+', color: '#fbbf24' },
              ].map(s => (
                <div key={s.label} style={{ display: 'flex', justifyContent: 'space-between', padding: '8px 0', borderBottom: '1px solid var(--border)' }}>
                  <span style={{ color: 'var(--text-2)', fontSize: 13 }}>{s.label}</span>
                  <span style={{ fontWeight: 700, color: s.color }}>{s.val}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {view === 'ab' && (
        <div>
          <div className="insight-banner" style={{ marginBottom: 20 }}>
            <div style={{ fontSize: 24 }}>🧪</div>
            <div>
              <div style={{ fontWeight: 700, marginBottom: 4 }}>A/B Testing — Beat Your Own Best</div>
              <div style={{ fontSize: 13, color: 'var(--text-2)' }}>Split your audience 50/50. The winning variant is auto-selected after 4h based on open rate.</div>
            </div>
          </div>
          <div className="grid grid-2" style={{ gap: 20 }}>
            {AB_TEMPLATES.map(t => (
              <div key={t.variant} className="card" style={{ border: t.variant === 'B' ? '1px solid rgba(16,185,129,0.4)' : '1px solid var(--border)', position: 'relative' }}>
                {t.variant === 'B' && (
                  <div style={{ position: 'absolute', top: -1, right: 16, background: 'var(--success)', color: 'white', fontSize: 10, fontWeight: 800, padding: '3px 10px', borderRadius: '0 0 8px 8px' }}>WINNER 🏆</div>
                )}
                <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 14 }}>
                  <span style={{ width: 32, height: 32, background: t.variant === 'A' ? 'var(--accent)' : 'var(--success)', borderRadius: 8, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: "'Syne', sans-serif", fontWeight: 800, color: 'white', fontSize: 15 }}>{t.variant}</span>
                  <span style={{ fontWeight: 700, fontSize: 15 }}>Variant {t.variant}</span>
                </div>
                <div style={{ background: 'var(--panel-2)', borderRadius: 10, padding: '12px 14px', fontSize: 13, color: 'var(--text-2)', marginBottom: 14, lineHeight: 1.6 }}>{t.preview}</div>
                <div className="grid grid-3" style={{ gap: 10 }}>
                  {Object.entries(t.metrics).map(([k, v]) => (
                    <div key={k} style={{ textAlign: 'center', padding: '10px', background: 'var(--panel-2)', borderRadius: 8 }}>
                      <div style={{ fontSize: 10, color: 'var(--muted)', textTransform: 'uppercase', fontWeight: 700, marginBottom: 4 }}>{k === 'open' ? 'Open' : k === 'click' ? 'Click' : 'Conv.'}</div>
                      <div style={{ fontSize: 18, fontWeight: 800, fontFamily: "'Syne', sans-serif", color: t.variant === 'B' ? 'var(--success)' : 'var(--accent)' }}>{v}</div>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </Layout>
  )
}
