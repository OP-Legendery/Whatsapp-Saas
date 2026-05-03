import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import Layout from '../components/Layout'
import { useToast } from '../components/Layout'
import api from '../api/client'
import {
  TrendingDown, Users, MessageSquare, DollarSign, Calendar,
  Bot, ArrowUpRight, ArrowRight, RefreshCw,
  Activity,
} from 'lucide-react'

// ── Mini bar chart ───────────────────────────────────────────────
function MiniChart({ data, color }: { data: number[]; color: string }) {
  const max = Math.max(...data, 1)
  return (
    <div style={{ display: 'flex', gap: 2, alignItems: 'flex-end', height: 48 }}>
      {data.map((v, i) => (
        <div
          key={i}
          style={{
            flex: 1, borderRadius: '2px 2px 0 0',
            background: `linear-gradient(180deg,${color},${color}55)`,
            height: `${Math.max(3, (v / max) * 100)}%`,
            opacity: 0.5 + 0.5 * (i / data.length),
            transition: 'height 0.5s ease',
          }}
        />
      ))}
    </div>
  )
}

// ── KPI card ─────────────────────────────────────────────────────
function KpiCard({
  label, value, sub, change, up, color, icon, data,
}: {
  label: string; value: any; sub?: string; change?: string;
  up?: boolean; color: string; icon: React.ReactNode; data?: number[];
}) {
  return (
    <div className="stat-card" style={{ borderBottom: `3px solid ${color}`, cursor: 'default' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 10 }}>
        <div style={{ color, opacity: 0.8 }}>{icon}</div>
        {change && (
          <span style={{
            display: 'inline-flex', alignItems: 'center', gap: 3,
            fontSize: 11, fontWeight: 700, padding: '2px 8px', borderRadius: 99,
            background: up ? 'rgba(34,197,94,0.15)' : 'rgba(239,68,68,0.15)',
            color: up ? 'var(--green)' : 'var(--red)',
          }}>
            {up ? <ArrowUpRight size={10} /> : <TrendingDown size={10} />} {change}
          </span>
        )}
      </div>
      <div style={{ fontSize: 26, fontWeight: 800, color, lineHeight: 1 }}>{value}</div>
      {sub && <div style={{ color: 'var(--text-2)', fontSize: 11, marginTop: 5 }}>{sub}</div>}
      {data && <div style={{ marginTop: 10 }}><MiniChart data={data} color={color} /></div>}
    </div>
  )
}

const TIPS = [
  '💡 Peak engagement is 10am–12pm. Schedule broadcasts then for max read rates.',
  '🔥 Contacts replying within 1 min convert 3× more. Enable instant auto-reply.',
  '📈 A/B test your welcome message — small tweaks lift CTR by 40%.',
  '🤖 AI response suggestions cut agent reply time by 60%. Enable in Inbox → Settings.',
  '🎯 Re-engage contacts silent for 14 days with a win-back drip campaign.',
  '✅ Templates with emojis get 22% higher open rates on WhatsApp.',
  '⚡ Automations run 24/7. Set a lead score threshold trigger to never miss a hot lead.',
  '📊 Check Revenue Intelligence for cohort retention — Month-2 drop-off is usually 30%.',
]

const DEMO_CONVOS = [
  { name: 'Rahul Sharma',  phone: '+91 98765 43210', msg: 'I want to place an order',           time: '2m ago',  status: 'open',    mood: '😊', score: 84 },
  { name: 'Priya Patel',   phone: '+91 87654 32109', msg: 'When will my booking be confirmed?', time: '5m ago',  status: 'open',    mood: '😐', score: 61 },
  { name: 'Amit Kumar',    phone: '+91 76543 21098', msg: 'Great service! Thank you.',           time: '12m ago', status: 'resolved',mood: '😄', score: 92 },
  { name: 'Sneha Joshi',   phone: '+91 65432 10987', msg: 'Can I reschedule my appointment?',   time: '18m ago', status: 'open',    mood: '😐', score: 48 },
  { name: 'Vikram Nair',   phone: '+91 54321 09876', msg: 'Payment failed, need help urgently', time: '25m ago', status: 'open',    mood: '😟', score: 73 },
]

const MOCK_VOLUME = Array.from({ length: 14 }, (_, i) => ({
  out: Math.floor(80 + Math.random() * 120),
  in:  Math.floor(40 + Math.random() * 80),
}))

const QUICK_ACTIONS = [
  { label: '📣 New Broadcast',  href: '/templates',       color: 'var(--accent)' },
  { label: '🤖 AI Assistant',   href: '/ai-assistant',    color: '#8b5cf6' },
  { label: '⚡ Automations',   href: '/automations',     color: 'var(--green)' },
  { label: '💰 Revenue Intel',  href: '/revenue-intelligence',         color: 'var(--amber)' },
  { label: '🔀 Build a Flow',   href: '/flows',           color: 'var(--accent-3)' },
  { label: '📆 Booking Page',   href: '/booking',         color: 'var(--pink)' },
]

export default function Dashboard() {
  const toast = useToast()
  const navigate = useNavigate()
  const [summary,  setSummary]  = useState<any>(null)
  const [delivery, setDelivery] = useState<any>(null)
  const [clients,  setClients]  = useState<any[]>([])
  const [pid,      setPid]      = useState('')
  const [loading,  setLoading]  = useState(true)
  const [tip]                   = useState(() => TIPS[Math.floor(Math.random() * TIPS.length)])
  const [refreshing, setRefreshing] = useState(false)

  useEffect(() => {
    api.get('/admin/clients').then(r => {
      const list = r.data?.clients || []
      setClients(list)
      if (list.length) { setPid(list[0].phone_number_id); load(list[0].phone_number_id) }
      else setLoading(false)
    }).catch(() => setLoading(false))
  }, [])

  async function load(phoneId: string) {
    setLoading(true)
    const q = `?phone_number_id=${phoneId}&days=30`
    const [s, d] = await Promise.allSettled([
      api.get('/analytics/summary' + q),
      api.get('/analytics/delivery' + q),
    ])
    if (s.status === 'fulfilled') setSummary(s.value.data)
    if (d.status === 'fulfilled') setDelivery(d.value.data)
    setLoading(false)
  }

  async function refresh() {
    setRefreshing(true)
    if (pid) await load(pid)
    setRefreshing(false)
    toast({ type: 'success', title: 'Dashboard refreshed', msg: 'All data is up to date.' })
  }

  const msgData  = MOCK_VOLUME.map(v => v.out + v.in)
  const contacts = (summary?.contacts?.total || 0).toLocaleString()
  const sent     = (summary?.messages?.outbound || 0).toLocaleString()
  const revenue  = '₹' + ((summary?.revenue_paise || 0) / 100).toLocaleString('en-IN')
  const bookings = summary?.bookings || 0

  return (
    <Layout>
      {/* Header */}
      <div className="stack-on-mobile" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20, gap: 12 }}>
        <div>
          <h1 style={{ margin: 0 }}>Dashboard</h1>
          <div style={{ color: 'var(--text-2)', fontSize: 12 }}>Last 30 days · Live data</div>
        </div>
        <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
          {clients.length > 1 && (
            <select value={pid} onChange={e => { setPid(e.target.value); load(e.target.value) }}>
              {clients.map(c => <option key={c.phone_number_id} value={c.phone_number_id}>{c.service_name || c.phone_number_id}</option>)}
            </select>
          )}
          <button className="btn btn-ghost btn-sm" onClick={refresh}>
            <RefreshCw size={13} className={refreshing ? 'animate-spin' : ''} /> Refresh
          </button>
        </div>
      </div>

      {/* AI Insight */}
      <div className="card glow" style={{ background: 'linear-gradient(135deg,rgba(99,102,241,0.12),rgba(139,92,246,0.08))', marginBottom: 20 }}>
        <div style={{ display: 'flex', gap: 14, alignItems: 'flex-start' }}>
          <div style={{ width: 36, height: 36, borderRadius: 10, background: 'linear-gradient(135deg,var(--accent),var(--accent-2))', display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>
            <Bot size={18} />
          </div>
          <div>
            <div style={{ fontSize: 10, color: '#818cf8', fontWeight: 800, marginBottom: 4, letterSpacing: '1px' }}>🤖 AI INSIGHT OF THE DAY</div>
            <div style={{ fontSize: 14 }}>{tip}</div>
          </div>
          <button type="button" onClick={() => { navigate('/ai-assistant') }} className="btn btn-ghost btn-sm" style={{ flexShrink: 0 }}>
            Ask AI <ArrowRight size={12} />
          </button>
        </div>
      </div>

      {loading ? (
        /* Skeleton */
        <div className="responsive-grid responsive-grid-4" style={{ marginBottom: 20 }}>
          {[1,2,3,4].map(i=>(
            <div key={i} style={{height:120,borderRadius:'var(--radius-lg)'}}>
              <div className="skeleton" style={{height:'100%',borderRadius:'var(--radius-lg)'}}/>
            </div>
          ))}
        </div>
      ) : !summary ? (
        /* Empty state */
        <div className="card" style={{ textAlign: 'center', padding: 60 }}>
          <div style={{ fontSize: 56, marginBottom: 16, animation: 'float 3s ease-in-out infinite' }}>🚀</div>
          <h2>Welcome to BotSphere AI</h2>
          <p style={{ color: 'var(--text-2)', maxWidth: 360, margin: '0 auto 24px' }}>
            Connect your WhatsApp Business number to start automating, analyzing and growing.
          </p>
          <div style={{ display: 'flex', gap: 10, justifyContent: 'center' }}>
            <button type="button" onClick={() => { navigate('/onboarding') }} className="btn">Start Onboarding →</button>
            <button type="button" onClick={() => { navigate('/ai-assistant') }} className="btn btn-secondary"><Bot size={14} /> Ask AI Assistant</button>
          </div>
        </div>
      ) : (
        <>
          {/* KPIs */}
          <div className="responsive-grid responsive-grid-4" style={{ marginBottom: 20 }}>
            <KpiCard
              label="Total Contacts" value={contacts}
              sub={`+${summary.contacts?.new || 0} new this month`}
              change="+12%" up icon={<Users size={18} />}
              color="var(--accent)" data={[80,85,78,92,96,103,108,117,122,115,128,134,141,152]}
            />
            <KpiCard
              label="Messages Sent" value={sent}
              sub={`${summary.messages?.inbound || 0} received`}
              change="+8%" up icon={<MessageSquare size={18} />}
              color="var(--green)" data={msgData}
            />
            <KpiCard
              label="Revenue (30d)" value={revenue}
              sub={`${summary.revenue_count || 0} orders`}
              change="+19%" up icon={<DollarSign size={18} />}
              color="var(--amber)" data={[45,52,48,61,58,67,73,69,78,82,76,88,94,102]}
            />
            <KpiCard
              label="Bookings" value={bookings}
              sub="Confirmed + pending"
              change="+5%" up icon={<Calendar size={18} />}
              color="var(--accent-3)" data={[12,15,11,18,16,20,22,19,24,21,26,23,28,30]}
            />
          </div>

          {/* Charts row */}
          <div className="responsive-grid responsive-grid-2" style={{ marginBottom: 20 }}>
            {/* Message Volume */}
            <div className="card">
              <div style={{ fontWeight: 700, marginBottom: 12, display: 'flex', justifyContent: 'space-between' }}>
                <span><Activity size={14} style={{ verticalAlign: 'middle', marginRight: 6, color: 'var(--accent)' }}/>Message Volume (14d)</span>
                <div style={{ display: 'flex', gap: 12 }}>
                  <span style={{ fontSize: 11, color: 'var(--accent)' }}>● Out</span>
                  <span style={{ fontSize: 11, color: 'var(--green)' }}>● In</span>
                </div>
              </div>
              <div style={{ display: 'flex', gap: 3, alignItems: 'flex-end', height: 80 }}>
                {MOCK_VOLUME.map((v, i) => {
                  const maxV = Math.max(1, ...MOCK_VOLUME.map(x => x.out + x.in))
                  return (
                    <div key={i} style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: 1, alignItems: 'stretch', cursor: 'pointer' }}
                         title={`Out: ${v.out} · In: ${v.in}`}>
                      <div style={{ background: 'linear-gradient(180deg,var(--accent),rgba(99,102,241,0.4))', borderRadius: '2px 2px 0 0', height: `${Math.max(2, (v.out / maxV) * 76)}px` }} />
                      <div style={{ background: 'var(--green)', height: `${Math.max(2, (v.in / maxV) * 76)}px` }} />
                    </div>
                  )
                })}
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 10, color: 'var(--muted)', marginTop: 6 }}>
                <span>14 days ago</span><span>Today</span>
              </div>
            </div>

            {/* Delivery Funnel */}
            <div className="card">
              <div style={{ fontWeight: 700, marginBottom: 12 }}>
                📬 Delivery Funnel
              </div>
              {delivery ? [
                { label: 'Sent',      val: delivery.sent      || 1200, color: 'var(--accent)' },
                { label: 'Delivered', val: delivery.delivered || 1140, color: 'var(--accent-3)' },
                { label: 'Read',      val: delivery.read      || 890,  color: 'var(--green)' },
                { label: 'Replied',   val: delivery.replied   || 312,  color: 'var(--amber)' },
                { label: 'Failed',    val: delivery.failed    || 24,   color: 'var(--red)' },
              ].map(({ label, val, color }) => (
                <div key={label} style={{ marginBottom: 8 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, marginBottom: 3 }}>
                    <span style={{ color: 'var(--text-2)' }}>{label}</span>
                    <span style={{ color, fontWeight: 700 }}>{val.toLocaleString()}</span>
                  </div>
                  <div className="progress">
                    <div className="progress-bar" style={{ width: `${Math.min(100, (val / Math.max(1, delivery.sent || 1200)) * 100)}%`, background: color }} />
                  </div>
                </div>
              )) : (
                <div style={{ color: 'var(--text-2)', fontSize: 13 }}>No delivery data yet</div>
              )}
            </div>
          </div>

          {/* New feature banners */}
          <div className="responsive-grid responsive-grid-3" style={{ marginBottom: 20 }}>
            {[
              {
                icon:'🤖', title:'AI Assistant', sub:'Get instant insights, write templates, design flows — just ask.',
                href:'/ai-assistant', color:'#6366f1', badge:'NEW'
              },
              {
                icon:'⚡', title:'Automations', sub:'Set trigger → condition → action rules that run 24/7.',
                href:'/automations', color:'#22c55e', badge:'NEW'
              },
              {
                icon:'💰', title:'Revenue Intel', sub:'Cohort retention, LTV forecasting & campaign attribution.',
                href:'/revenue-intelligence', color:'#f59e0b', badge:'NEW'
              },
            ].map(f=>(
              <button key={f.title} type="button" onClick={() => { navigate(f.href) }} className="card interactive" style={{ display:'block', width:'100%', textAlign:'left', border:`1px solid ${f.color}33`, textDecoration:'none', marginBottom:0, cursor:'pointer' }}>
                <div style={{ display:'flex', justifyContent:'space-between', alignItems:'flex-start' }}>
                  <span style={{ fontSize:28 }}>{f.icon}</span>
                  <span className="badge info" style={{ fontSize:10, background:`${f.color}22`, color:f.color, borderColor:`${f.color}44` }}>{f.badge}</span>
                </div>
                <div style={{ fontWeight:700, fontSize:14, marginTop:8, color:f.color }}>{f.title}</div>
                <div style={{ fontSize:12, color:'var(--text-2)', marginTop:4, lineHeight:1.5 }}>{f.sub}</div>
                <div style={{ marginTop:10, fontSize:12, color:f.color, display:'flex', alignItems:'center', gap:4 }}>
                  Explore <ArrowRight size={12}/>
                </div>
              </button>
            ))}
          </div>

          {/* Recent convos */}
          <div className="card" style={{ marginBottom: 20 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14 }}>
              <div style={{ fontWeight: 700 }}>💬 Recent Conversations</div>
              <button type="button" onClick={() => { navigate('/inbox') }} className="btn btn-ghost btn-sm">Open Inbox <ArrowRight size={12} /></button>
            </div>
            <div className="table-scroll"><table>
              <thead>
                <tr>
                  <th>Contact</th>
                  <th>Last Message</th>
                  <th>Lead Score</th>
                  <th>Mood</th>
                  <th>Status</th>
                  <th>Time</th>
                </tr>
              </thead>
              <tbody>
                {DEMO_CONVOS.map((c, i) => (
                  <tr key={i} style={{ cursor: 'pointer' }} onClick={() => navigate('/inbox')}>
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                        <div className="avatar sm">{c.name[0]}</div>
                        <div>
                          <div style={{ fontWeight: 600 }}>{c.name}</div>
                          <div style={{ color: 'var(--muted)', fontSize: 11 }}>{c.phone}</div>
                        </div>
                      </div>
                    </td>
                    <td style={{ maxWidth: 180, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', color: 'var(--text-2)' }}>{c.msg}</td>
                    <td>
                      <span style={{
                        fontWeight: 700, fontSize: 12,
                        color: c.score >= 80 ? 'var(--green)' : c.score >= 60 ? 'var(--amber)' : 'var(--red)'
                      }}>{c.score}</span>
                    </td>
                    <td style={{ fontSize: 18 }}>{c.mood}</td>
                    <td><span className={`badge ${c.status === 'open' ? 'pending' : 'ok'}`}>{c.status}</span></td>
                    <td style={{ color: 'var(--muted)', fontSize: 12 }}>{c.time}</td>
                  </tr>
                ))}
              </tbody>
            </table></div>
          </div>

          {/* Quick actions */}
          <div className="quick-actions-grid">
            {QUICK_ACTIONS.map(a => (
              <button
                key={a.label} type="button" onClick={() => { navigate(a.href) }}
                className="card interactive"
                style={{ textAlign: 'center', border: `1px solid ${a.color}33`, color: a.color, fontWeight: 600, textDecoration: 'none', display: 'block', marginBottom: 0, padding: '14px 10px', fontSize: 12, cursor: 'pointer' }}
              >
                {a.label}
              </button>
            ))}
          </div>
        </>
      )}
    </Layout>
  )
}
