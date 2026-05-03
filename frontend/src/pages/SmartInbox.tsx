import { useState } from 'react'
import Layout from '../components/Layout'
import { Bot, Sparkles, Filter, Tag, Clock, User, CheckCircle, AlertCircle, Search, Zap } from 'lucide-react'

const SMART_CONVOS = [
  { id: 'c1', name: 'Rahul Sharma', phone: '+919876543210', lastMsg: 'I want to place an order for 3 units', time: '2m', status: 'open', intent: 'purchase', score: 92, label: 'hot-lead', unread: 3, agent: null, aiDraft: 'Thank you Rahul! I can help you with 3 units. Our pricing is ₹2,999/unit. Would you like to proceed with payment now?' },
  { id: 'c2', name: 'Priya Patel', phone: '+918765432109', lastMsg: 'When will my booking confirm?', time: '5m', status: 'open', intent: 'support', score: 45, label: 'booking', unread: 1, agent: 'Arjun', aiDraft: 'Hi Priya! Your booking is confirmed for tomorrow 3 PM. A reminder will be sent 1 hour before. See you!' },
  { id: 'c3', name: 'Vikram Nair', phone: '+915432109876', lastMsg: 'Payment failed! Amount deducted!', time: '8m', status: 'urgent', intent: 'complaint', score: 10, label: 'urgent', unread: 5, agent: null, aiDraft: 'I sincerely apologize Vikram. Your payment of ₹2,999 will be refunded within 5-7 business days. Reference: TXN#8834.' },
  { id: 'c4', name: 'Sneha Joshi', phone: '+916543210987', lastMsg: 'Can I reschedule my appointment?', time: '15m', status: 'open', intent: 'support', score: 61, label: 'booking', unread: 2, agent: null, aiDraft: 'Of course Sneha! Here are the available slots for rescheduling: Tomorrow 10 AM, 2 PM, or 4 PM. Which works best?' },
  { id: 'c5', name: 'Kavya Reddy', phone: '+914321098765', lastMsg: 'Do you have this in blue color?', time: '22m', status: 'open', intent: 'sales', score: 78, label: 'sales', unread: 0, agent: 'Priya', aiDraft: 'Yes Kavya! We have the product in Blue, Navy, and Royal Blue. All variants are in stock. Should I send you the catalog?' },
  { id: 'c6', name: 'Amit Kumar', phone: '+917654321098', lastMsg: 'Great service! Really happy 😊', time: '1h', status: 'resolved', intent: 'positive', score: 96, label: 'resolved', unread: 0, agent: 'Priya', aiDraft: '' },
]

const LABEL_STYLE: Record<string, { bg: string; color: string }> = {
  'hot-lead': { bg: 'rgba(244,63,94,0.12)', color: '#fb7185' },
  'booking':  { bg: 'rgba(59,130,246,0.12)', color: '#60a5fa' },
  'urgent':   { bg: 'rgba(244,63,94,0.15)', color: '#fb7185' },
  'sales':    { bg: 'rgba(245,158,11,0.12)', color: '#fbbf24' },
  'resolved': { bg: 'rgba(16,185,129,0.12)', color: '#34d399' },
}

const INTENT_EMOJI: Record<string, string> = {
  purchase: '🛒', support: '🎯', complaint: '⚠️', sales: '💰', positive: '😊',
}

export default function SmartInbox() {
  const [active, setActive] = useState('c1')
  const [filter, setFilter] = useState('all')
  const [search, setSearch] = useState('')
  const [aiMode, setAiMode] = useState(true)
  const [draft, setDraft] = useState(SMART_CONVOS[0].aiDraft)

  const convo = SMART_CONVOS.find(c => c.id === active)!

  const filtered = SMART_CONVOS.filter(c => {
    if (filter !== 'all' && c.status !== filter && c.intent !== filter) return false
    if (search && !c.name.toLowerCase().includes(search.toLowerCase())) return false
    return true
  })

  return (
    <Layout>
      <div className="page-header">
        <div>
          <h1 className="page-title" style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <span style={{ background: 'linear-gradient(135deg,#a855f7,#3b82f6)', borderRadius: 10, width: 34, height: 34, display: 'inline-flex', alignItems: 'center', justifyContent: 'center', fontSize: 18, flexShrink: 0 }}>✨</span>
            Smart Inbox
          </h1>
          <div className="page-subtitle">AI-powered inbox with intent detection, auto-drafts & lead scoring</div>
        </div>
        <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
          <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 13, fontWeight: 600, cursor: 'pointer' }}>
            <label className="toggle">
              <input type="checkbox" checked={aiMode} onChange={e => setAiMode(e.target.checked)} />
              <span className="toggle-slider" />
            </label>
            AI Copilot
          </label>
          <button className="btn btn-sm btn-ghost" style={{ gap: 5 }}><Filter size={13} /> Filter</button>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '340px 1fr 260px', gap: 0, height: 'calc(100vh - 180px)', borderRadius: 14, overflow: 'hidden', border: '1px solid var(--border)' }}>
        {/* Conversation list */}
        <div style={{ background: 'var(--panel-2)', borderRight: '1px solid var(--border)', display: 'flex', flexDirection: 'column' }}>
          {/* Filters */}
          <div style={{ padding: '12px 14px', borderBottom: '1px solid var(--border)' }}>
            <div style={{ position: 'relative', marginBottom: 10 }}>
              <Search size={12} style={{ position: 'absolute', left: 10, top: '50%', transform: 'translateY(-50%)', color: 'var(--muted)' }} />
              <input value={search} onChange={e => setSearch(e.target.value)} placeholder="Search conversations…" style={{ paddingLeft: 30, height: 32, fontSize: 12 }} />
            </div>
            <div className="tabs" style={{ padding: 0, background: 'none', border: 'none', gap: 2 }}>
              {['all', 'open', 'urgent', 'resolved'].map(f => (
                <button key={f} className={`tab${filter === f ? ' active' : ''}`} style={{ fontSize: 11, padding: '4px 8px' }} onClick={() => setFilter(f)}>{f}</button>
              ))}
            </div>
          </div>

          {/* Convo items */}
          <div style={{ flex: 1, overflowY: 'auto' }}>
            {filtered.map(c => (
              <div
                key={c.id}
                onClick={() => { setActive(c.id); setDraft(c.aiDraft) }}
                style={{
                  padding: '12px 14px', cursor: 'pointer',
                  borderBottom: '1px solid var(--border)',
                  background: active === c.id ? 'rgba(59,130,246,0.08)' : 'transparent',
                  borderLeft: active === c.id ? '2px solid var(--accent)' : '2px solid transparent',
                  transition: 'all 0.1s',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 6, marginBottom: 4 }}>
                  <div style={{ fontWeight: 600, fontSize: 13 }}>{c.name}</div>
                  <div style={{ display: 'flex', gap: 4, alignItems: 'center', flexShrink: 0 }}>
                    {c.unread > 0 && <span className="notif-dot" style={{ width: 14, height: 14, fontSize: 8 }}>{c.unread}</span>}
                    <span style={{ fontSize: 10, color: 'var(--muted)' }}>{c.time}</span>
                  </div>
                </div>
                <div className="truncate" style={{ fontSize: 12, color: 'var(--text-2)', marginBottom: 6 }}>{c.lastMsg}</div>
                <div style={{ display: 'flex', gap: 5, alignItems: 'center' }}>
                  <span style={{ fontSize: 10, fontWeight: 700, padding: '2px 7px', borderRadius: 99, ...LABEL_STYLE[c.label] }}>{c.label}</span>
                  <span style={{ fontSize: 11 }}>{INTENT_EMOJI[c.intent]}</span>
                  <span style={{ fontSize: 10, color: c.score >= 70 ? 'var(--success)' : c.score >= 40 ? 'var(--warning)' : 'var(--danger)', fontWeight: 700, marginLeft: 'auto' }}>Score: {c.score}</span>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Chat window */}
        <div style={{ display: 'flex', flexDirection: 'column', background: 'var(--panel)' }}>
          {/* Convo header */}
          <div style={{ padding: '14px 18px', borderBottom: '1px solid var(--border)', display: 'flex', alignItems: 'center', gap: 12 }}>
            <div style={{ width: 36, height: 36, background: 'var(--grad-brand)', borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center', fontWeight: 700, fontSize: 14, flexShrink: 0 }}>{convo.name[0]}</div>
            <div style={{ flex: 1 }}>
              <div style={{ fontWeight: 700, fontSize: 14 }}>{convo.name}</div>
              <div style={{ fontSize: 11, color: 'var(--text-2)' }}>{convo.phone}</div>
            </div>
            <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
              <span style={{ fontSize: 10, fontWeight: 700, padding: '3px 8px', borderRadius: 99, ...LABEL_STYLE[convo.label] }}>{convo.label}</span>
              {convo.agent
                ? <span className="chip" style={{ fontSize: 11 }}>👤 {convo.agent}</span>
                : <button className="btn btn-xs btn-ghost" style={{ gap: 4 }}><User size={11} /> Assign</button>}
            </div>
          </div>

          {/* Messages area */}
          <div style={{ flex: 1, overflowY: 'auto', padding: '20px 18px', display: 'flex', flexDirection: 'column', gap: 12 }}>
            <div className="bubble-in">Hi! I want to place an order for 3 units</div>
            <div className="bubble-ai" style={{ maxWidth: '70%' }}>
              <div style={{ fontSize: 10, color: 'var(--accent-3)', fontWeight: 700, marginBottom: 4 }}>🤖 Bot Response</div>
              Hello! Thanks for reaching out. I'll connect you with our sales team right away.
            </div>
            <div className="bubble-in">{convo.lastMsg}</div>

            {aiMode && convo.aiDraft && (
              <div style={{ background: 'linear-gradient(135deg, rgba(168,85,247,0.08), rgba(59,130,246,0.06))', border: '1px dashed rgba(168,85,247,0.3)', borderRadius: 12, padding: '12px 14px' }}>
                <div style={{ fontSize: 10, color: 'var(--accent-3)', fontWeight: 700, marginBottom: 6, display: 'flex', alignItems: 'center', gap: 5 }}>
                  <Sparkles size={11} /> AI SUGGESTED REPLY
                </div>
                <div style={{ fontSize: 13, color: 'var(--text-2)', lineHeight: 1.55 }}>{convo.aiDraft}</div>
                <div style={{ marginTop: 8, display: 'flex', gap: 6 }}>
                  <button className="btn btn-xs" onClick={() => setDraft(convo.aiDraft)} style={{ gap: 4 }}><Zap size={10} /> Use this</button>
                  <button className="btn btn-ghost btn-xs">Edit</button>
                  <button className="btn btn-ghost btn-xs">Regenerate</button>
                </div>
              </div>
            )}
          </div>

          {/* Reply input */}
          <div style={{ padding: '12px 16px', borderTop: '1px solid var(--border)', background: 'var(--panel-2)' }}>
            <textarea
              value={draft}
              onChange={e => setDraft(e.target.value)}
              rows={3}
              placeholder="Type a reply…"
              style={{ width: '100%', resize: 'none', borderRadius: 10, fontSize: 13.5 }}
            />
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 8 }}>
              <div style={{ display: 'flex', gap: 6 }}>
                <button className="btn btn-ghost btn-xs">📎 Attach</button>
                <button className="btn btn-ghost btn-xs">📋 Canned</button>
              </div>
              <button className="btn btn-sm" style={{ gap: 5 }}>Send Reply →</button>
            </div>
          </div>
        </div>

        {/* Right panel */}
        <div style={{ background: 'var(--panel-2)', borderLeft: '1px solid var(--border)', overflowY: 'auto', padding: '16px' }}>
          <div style={{ fontWeight: 700, fontSize: 13, marginBottom: 14 }}>Contact Info</div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: 10, marginBottom: 16 }}>
            <div style={{ background: 'var(--panel)', borderRadius: 10, padding: '12px 14px' }}>
              <div style={{ fontSize: 10, color: 'var(--muted)', fontWeight: 700, textTransform: 'uppercase', marginBottom: 8 }}>Lead Score</div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                <div style={{ fontSize: 28, fontFamily: "'Syne', sans-serif", fontWeight: 800, color: convo.score >= 70 ? 'var(--success)' : convo.score >= 40 ? 'var(--warning)' : 'var(--danger)' }}>{convo.score}</div>
                <div>
                  <div style={{ fontSize: 11, fontWeight: 700, color: convo.score >= 70 ? 'var(--success)' : 'var(--warning)' }}>{convo.score >= 70 ? 'Hot Lead 🔥' : convo.score >= 40 ? 'Warm Lead' : 'Cold Lead'}</div>
                  <div style={{ fontSize: 11, color: 'var(--muted)' }}>Intent: {convo.intent}</div>
                </div>
              </div>
            </div>

            {[
              { label: 'Status', val: convo.status },
              { label: 'Label', val: convo.label },
              { label: 'Agent', val: convo.agent || 'Unassigned' },
              { label: 'Wait Time', val: convo.time + ' ago' },
            ].map(f => (
              <div key={f.label} style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, padding: '6px 0', borderBottom: '1px solid var(--border)' }}>
                <span style={{ color: 'var(--muted)' }}>{f.label}</span>
                <span style={{ fontWeight: 600 }}>{f.val}</span>
              </div>
            ))}
          </div>

          <div style={{ fontWeight: 700, fontSize: 12, marginBottom: 8 }}>Quick Actions</div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
            {['✅ Resolve', '👤 Assign Agent', '🏷️ Add Label', '📋 Create Task', '💰 Send Payment Link'].map(a => (
              <button key={a} className="btn btn-ghost btn-xs" style={{ justifyContent: 'flex-start', textAlign: 'left' }}>{a}</button>
            ))}
          </div>
        </div>
      </div>
    </Layout>
  )
}
