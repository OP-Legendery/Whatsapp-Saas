import { useState } from 'react'
import Layout from '../components/Layout'
import { Download, TrendingUp, Users, MessageCircle, DollarSign, Star, Target, Filter, Calendar } from 'lucide-react'

const REPORT_TYPES = [
  { id: 'overview', label: '📊 Overview', desc: 'KPIs, trends, top performers' },
  { id: 'campaigns', label: '📣 Campaigns', desc: 'Open rates, clicks, conversions' },
  { id: 'agents', label: '👥 Agents', desc: 'Response times, CSAT, resolution' },
  { id: 'revenue', label: '💰 Revenue', desc: 'Orders, GMV, payment funnel' },
  { id: 'contacts', label: '🧑‍🤝‍🧑 Contacts', desc: 'Growth, segments, engagement' },
]

const MONTHLY = [
  { month: 'Nov', msgs: 62000, revenue: 182000, contacts: 9200 },
  { month: 'Dec', msgs: 71000, revenue: 214000, contacts: 10100 },
  { month: 'Jan', msgs: 68000, revenue: 198000, contacts: 10800 },
  { month: 'Feb', msgs: 79000, revenue: 241000, contacts: 11600 },
  { month: 'Mar', msgs: 84230, revenue: 284500, contacts: 12840 },
]

const TOP_CAMPAIGNS = [
  { name: 'Diwali Sale 2024', sent: 8420, delivered: 8220, read: 5910, clicks: 1840, conversions: 312, revenue: 94000 },
  { name: 'New Year Offer',   sent: 6100, delivered: 5980, read: 4210, clicks: 1220, conversions: 198, revenue: 61000 },
  { name: 'Flash Sale Feb',   sent: 4820, delivered: 4760, read: 3140, clicks: 890,  conversions: 145, revenue: 43500 },
  { name: 'Product Launch',   sent: 3950, delivered: 3870, read: 2600, clicks: 720,  conversions: 98,  revenue: 29400 },
]

const TOP_AGENTS = [
  { name: 'Arjun Mehta',  chats: 284, avgReply: 2.1, resolved: 271, csat: 4.9 },
  { name: 'Priya Sharma', chats: 241, avgReply: 2.8, resolved: 228, csat: 4.7 },
  { name: 'Ravi Kumar',   chats: 198, avgReply: 3.4, resolved: 187, csat: 4.5 },
  { name: 'Neha Joshi',   chats: 176, avgReply: 4.1, resolved: 162, csat: 4.3 },
]

function MiniBar({ val, max, color }: { val: number; max: number; color: string }) {
  return (
    <div style={{ width: 60, height: 6, background: 'var(--panel-2)', borderRadius: 99, overflow: 'hidden' }}>
      <div style={{ width: `${(val / max) * 100}%`, height: '100%', background: color, borderRadius: 99 }} />
    </div>
  )
}

export default function Reports() {
  const [active, setActive] = useState('overview')
  const [dateRange, setDateRange] = useState('30')
  const maxRevenue = Math.max(...MONTHLY.map(m => m.revenue))
  const maxMsgs = Math.max(...MONTHLY.map(m => m.msgs))

  return (
    <Layout>
      <div className="page-header">
        <div>
          <h1 className="page-title">Reports & Analytics</h1>
          <div className="page-subtitle">Comprehensive business intelligence dashboard</div>
        </div>
        <div style={{ display: 'flex', gap: 8 }}>
          <select value={dateRange} onChange={e => setDateRange(e.target.value)} style={{ height: 36, fontSize: 13 }}>
            <option value="7">Last 7 days</option>
            <option value="30">Last 30 days</option>
            <option value="90">Last 90 days</option>
            <option value="365">Last year</option>
          </select>
          <button className="btn btn-ghost btn-sm" style={{ gap: 5 }}><Download size={13} /> Export PDF</button>
          <button className="btn btn-sm" style={{ gap: 5 }}><Download size={13} /> Export CSV</button>
        </div>
      </div>

      {/* Report type tabs */}
      <div className="tabs" style={{ marginBottom: 20 }}>
        {REPORT_TYPES.map(r => (
          <button key={r.id} className={`tab${active === r.id ? ' active' : ''}`} onClick={() => setActive(r.id)}>
            {r.label}
          </button>
        ))}
      </div>

      {/* Summary KPIs */}
      <div className="grid grid-4" style={{ marginBottom: 20 }}>
        {[
          { label: 'Total Messages', val: '84.2K', change: '+22%', color: 'var(--accent)', icon: <MessageCircle size={16} /> },
          { label: 'New Contacts', val: '+2,847', change: '+14%', color: 'var(--accent-2)', icon: <Users size={16} /> },
          { label: 'Revenue (GMV)', val: '₹2.84L', change: '+31%', color: 'var(--accent-4)', icon: <DollarSign size={16} /> },
          { label: 'Avg CSAT', val: '4.7 / 5', change: '+0.3', color: '#fbbf24', icon: <Star size={16} /> },
        ].map(k => (
          <div key={k.label} className="kpi-card" style={{ borderTopColor: k.color, borderTopWidth: 2, borderTopStyle: 'solid' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 8 }}>
              <div className="kpi-label">{k.label}</div>
              <span style={{ color: k.color, opacity: 0.7 }}>{k.icon}</span>
            </div>
            <div className="kpi-value" style={{ color: k.color }}>{k.val}</div>
            <div style={{ marginTop: 6 }}>
              <span className="kpi-trend up">{k.change} vs prev period</span>
            </div>
          </div>
        ))}
      </div>

      {/* Charts */}
      <div className="grid grid-2" style={{ marginBottom: 20 }}>
        {/* Revenue trend */}
        <div className="card">
          <div style={{ fontWeight: 700, fontSize: 14, marginBottom: 16 }}>💰 Monthly Revenue (₹)</div>
          <div style={{ display: 'flex', gap: 8, alignItems: 'flex-end', height: 100 }}>
            {MONTHLY.map(m => (
              <div key={m.month} style={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 4 }}>
                <div style={{ fontSize: 9, color: 'var(--muted)', fontWeight: 600 }}>{(m.revenue / 1000).toFixed(0)}K</div>
                <div style={{ width: '100%', background: 'linear-gradient(0deg, var(--accent), var(--accent-3))', borderRadius: '4px 4px 0 0', height: `${(m.revenue / maxRevenue) * 85}px`, opacity: 0.9 }} />
                <div style={{ fontSize: 11, color: 'var(--text-2)' }}>{m.month}</div>
              </div>
            ))}
          </div>
        </div>

        {/* Message volume */}
        <div className="card">
          <div style={{ fontWeight: 700, fontSize: 14, marginBottom: 16 }}>📨 Monthly Messages</div>
          <div style={{ display: 'flex', gap: 8, alignItems: 'flex-end', height: 100 }}>
            {MONTHLY.map(m => (
              <div key={m.month} style={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 4 }}>
                <div style={{ fontSize: 9, color: 'var(--muted)', fontWeight: 600 }}>{(m.msgs / 1000).toFixed(0)}K</div>
                <div style={{ width: '100%', background: 'linear-gradient(0deg, var(--accent-2), #06d6a0)', borderRadius: '4px 4px 0 0', height: `${(m.msgs / maxMsgs) * 85}px`, opacity: 0.9 }} />
                <div style={{ fontSize: 11, color: 'var(--text-2)' }}>{m.month}</div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Campaign performance table */}
      <div className="card" style={{ marginBottom: 20 }}>
        <div style={{ fontWeight: 700, fontSize: 14, marginBottom: 14 }}>📣 Top Campaign Performance</div>
        <table>
          <thead>
            <tr>
              <th>Campaign</th><th>Sent</th><th>Delivered</th>
              <th>Read Rate</th><th>Click Rate</th><th>Conversions</th><th>Revenue</th>
            </tr>
          </thead>
          <tbody>
            {TOP_CAMPAIGNS.map(c => {
              const readRate = Math.round((c.read / c.delivered) * 100)
              const clickRate = Math.round((c.clicks / c.delivered) * 100)
              return (
                <tr key={c.name}>
                  <td style={{ fontWeight: 600, fontSize: 13 }}>{c.name}</td>
                  <td style={{ color: 'var(--text-2)' }}>{c.sent.toLocaleString()}</td>
                  <td>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                      {c.delivered.toLocaleString()}
                      <MiniBar val={c.delivered} max={c.sent} color="var(--accent-2)" />
                    </div>
                  </td>
                  <td>
                    <span style={{ fontWeight: 600, color: readRate > 60 ? 'var(--success)' : readRate > 40 ? 'var(--warning)' : 'var(--danger)' }}>{readRate}%</span>
                  </td>
                  <td><span style={{ fontWeight: 600, color: 'var(--accent)' }}>{clickRate}%</span></td>
                  <td><span className="badge badge-green">{c.conversions}</span></td>
                  <td><span style={{ fontWeight: 700, color: 'var(--accent-4)' }}>₹{c.revenue.toLocaleString()}</span></td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>

      {/* Agent performance */}
      <div className="card">
        <div style={{ fontWeight: 700, fontSize: 14, marginBottom: 14 }}>👥 Agent Performance</div>
        <table>
          <thead>
            <tr><th>Agent</th><th>Conversations</th><th>Avg Reply Time</th><th>Resolved</th><th>Resolution Rate</th><th>CSAT</th></tr>
          </thead>
          <tbody>
            {TOP_AGENTS.map(a => {
              const resRate = Math.round((a.resolved / a.chats) * 100)
              return (
                <tr key={a.name}>
                  <td style={{ fontWeight: 600 }}>{a.name}</td>
                  <td>{a.chats}</td>
                  <td><span style={{ color: a.avgReply < 3 ? 'var(--success)' : a.avgReply < 5 ? 'var(--warning)' : 'var(--danger)', fontWeight: 600 }}>{a.avgReply}m</span></td>
                  <td>{a.resolved}</td>
                  <td>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                      <span style={{ fontWeight: 600 }}>{resRate}%</span>
                      <MiniBar val={resRate} max={100} color="var(--accent)" />
                    </div>
                  </td>
                  <td>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
                      <Star size={12} style={{ color: '#fbbf24' }} />
                      <span style={{ fontWeight: 700, color: '#fbbf24' }}>{a.csat}</span>
                    </div>
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </Layout>
  )
}
