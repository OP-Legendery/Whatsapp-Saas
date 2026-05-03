import { useEffect, useState } from 'react'
import Layout from '../components/Layout'
import api from '../api/client'

export default function RealAnalytics() {
  const [clients, setClients] = useState<any[]>([])
  const [pid, setPid] = useState('')
  const [days, setDays] = useState(30)
  const [summary, setSummary] = useState<any>(null)
  const [volume, setVolume] = useState<any[]>([])
  const [delivery, setDelivery] = useState<any>(null)
  const [conversion, setConversion] = useState<any>(null)
  const [revByDay, setRevByDay] = useState<any[]>([])
  const [revByPurpose, setRevByPurpose] = useState<any[]>([])
  const [campaigns, setCampaigns] = useState<any[]>([])

  useEffect(() => {
    api.get('/admin/clients').then(r => {
      const list = r.data.clients || []
      setClients(list)
      if (list.length > 0) setPid(list[0].phone_number_id)
    })
  }, [])

  useEffect(() => { if (pid) load() }, [pid, days])

  async function load() {
    const q = `?phone_number_id=${pid}&days=${days}`
    const [s, v, d, c, rd, rp, cp] = await Promise.all([
      api.get('/analytics/summary' + q),
      api.get('/analytics/volume' + q),
      api.get('/analytics/delivery' + q),
      api.get('/analytics/conversion' + q),
      api.get('/analytics/revenue-by-day' + q),
      api.get('/analytics/revenue-by-purpose' + q),
      api.get(`/analytics/campaigns?phone_number_id=${pid}`),
    ])
    setSummary(s.data)
    setVolume(v.data.volume || [])
    setDelivery(d.data)
    setConversion(c.data)
    setRevByDay(rd.data.rows || [])
    setRevByPurpose(rp.data.rows || [])
    setCampaigns(cp.data.rows || [])
  }

  const maxVol = Math.max(1, ...volume.map(v => v.inbound + v.outbound))
  const maxRev = Math.max(1, ...revByDay.map(r => r.amount_paise))

  return (
    <Layout>
      <div className="page-title">📊 Analytics</div>

      <div style={{ display: 'flex', gap: 12, marginBottom: 20, alignItems: 'center' }}>
        {clients.length > 1 && (
          <select className="client-sel" value={pid} onChange={e => setPid(e.target.value)}>
            {clients.map(c => (
              <option key={c.phone_number_id} value={c.phone_number_id}>
                {c.service_name || c.phone_number_id}
              </option>
            ))}
          </select>
        )}
        <select value={days} onChange={e => setDays(Number(e.target.value))}>
          <option value={7}>Last 7 days</option>
          <option value={30}>Last 30 days</option>
          <option value={90}>Last 90 days</option>
        </select>
      </div>

      {/* KPIs */}
      {summary && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 12, marginBottom: 20 }}>
          <Kpi label="Contacts (new)" value={summary.contacts.new} sub={`${summary.contacts.total} total`} />
          <Kpi label="Messages" value={summary.messages.total}
               sub={`${summary.messages.inbound} in / ${summary.messages.outbound} out`} />
          <Kpi label="Revenue" value={'₹' + (summary.revenue_paise / 100).toLocaleString('en-IN')}
               sub={`${summary.revenue_count} orders`} />
          <Kpi label="Bookings" value={summary.bookings} sub="confirmed + pending" />
        </div>
      )}

      {/* Volume chart */}
      <div className="card" style={{ marginBottom: 16 }}>
        <div style={{ fontWeight: 700, marginBottom: 12 }}>📈 Message volume</div>
        {volume.length === 0 ? <div style={{ color: '#94a3b8' }}>No data yet.</div> : (
          <div style={{ display: 'flex', alignItems: 'flex-end', gap: 2, height: 140 }}>
            {volume.map(v => {
              const h = ((v.inbound + v.outbound) / maxVol) * 100
              return (
                <div key={v.date} style={{ flex: 1, textAlign: 'center' }}>
                  <div style={{
                    height: `${h}%`,
                    background: 'linear-gradient(to top, #7c3aed, #a78bfa)',
                    borderRadius: '3px 3px 0 0',
                    minHeight: 2,
                  }} title={`${v.date}: ${v.inbound}/${v.outbound}`} />
                </div>
              )
            })}
          </div>
        )}
      </div>

      {/* Delivery funnel */}
      {delivery && (
        <div className="card" style={{ marginBottom: 16 }}>
          <div style={{ fontWeight: 700, marginBottom: 12 }}>📨 Delivery funnel</div>
          <FunnelRow label="Sent" value={delivery.sent} max={delivery.sent} colour="#7c3aed" />
          <FunnelRow label="Delivered" value={delivery.delivered} max={delivery.sent}
                     colour="#0ea5e9" suffix={`${delivery.delivered_rate.toFixed(1)}%`} />
          <FunnelRow label="Read" value={delivery.read} max={delivery.sent}
                     colour="#22c55e" suffix={`${delivery.read_rate.toFixed(1)}%`} />
        </div>
      )}

      {/* Conversion funnel */}
      {conversion && (
        <div className="card" style={{ marginBottom: 16 }}>
          <div style={{ fontWeight: 700, marginBottom: 12 }}>🎯 Conversion funnel</div>
          <FunnelRow label="Contacts" value={conversion.contacts} max={conversion.contacts || 1} colour="#7c3aed" />
          <FunnelRow label="Leads" value={conversion.leads} max={conversion.contacts || 1} colour="#8b5cf6" />
          <FunnelRow label="Qualified" value={conversion.qualified} max={conversion.contacts || 1} colour="#0ea5e9" />
          <FunnelRow label="Booked" value={conversion.booked} max={conversion.contacts || 1} colour="#06b6d4" />
          <FunnelRow label="Paid" value={conversion.paid} max={conversion.contacts || 1} colour="#22c55e" />
        </div>
      )}

      {/* Revenue by day */}
      <div className="card" style={{ marginBottom: 16 }}>
        <div style={{ fontWeight: 700, marginBottom: 12 }}>💰 Revenue by day</div>
        {revByDay.length === 0 ? <div style={{ color: '#94a3b8' }}>No revenue yet.</div> : (
          <div style={{ display: 'flex', alignItems: 'flex-end', gap: 2, height: 120 }}>
            {revByDay.map(r => {
              const h = (r.amount_paise / maxRev) * 100
              return (
                <div key={r.date} style={{ flex: 1 }}>
                  <div style={{
                    height: `${h}%`, background: '#22c55e',
                    borderRadius: '3px 3px 0 0', minHeight: 2,
                  }} title={`${r.date}: ₹${r.amount_paise / 100}`} />
                </div>
              )
            })}
          </div>
        )}
      </div>

      {/* Revenue by purpose */}
      {revByPurpose.length > 0 && (
        <div className="card" style={{ marginBottom: 16 }}>
          <div style={{ fontWeight: 700, marginBottom: 12 }}>🏷 Revenue by purpose</div>
          <table style={{ width: '100%', fontSize: '.85rem' }}>
            <thead><tr style={{ color: '#64748b', textAlign: 'left' }}>
              <th>Purpose</th><th>Count</th><th>Revenue</th></tr></thead>
            <tbody>
              {revByPurpose.map(r => (
                <tr key={r.purpose} style={{ borderTop: '1px solid #f1f5f9' }}>
                  <td>{r.purpose}</td>
                  <td>{r.count}</td>
                  <td>₹{(r.amount_paise / 100).toLocaleString('en-IN')}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Campaigns */}
      {campaigns.length > 0 && (
        <div className="card">
          <div style={{ fontWeight: 700, marginBottom: 12 }}>💧 Drip campaign performance</div>
          <table style={{ width: '100%', fontSize: '.85rem' }}>
            <thead><tr style={{ color: '#64748b', textAlign: 'left' }}>
              <th>Campaign</th><th>Enrolled</th><th>Completed</th><th>Cancelled</th><th>Completion %</th>
            </tr></thead>
            <tbody>
              {campaigns.map(c => (
                <tr key={c._id} style={{ borderTop: '1px solid #f1f5f9' }}>
                  <td><code>{c._id.slice(0, 8)}</code></td>
                  <td>{c.enrolled}</td>
                  <td>{c.completed}</td>
                  <td>{c.cancelled}</td>
                  <td>{c.enrolled ? ((c.completed / c.enrolled) * 100).toFixed(1) : '0'}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Layout>
  )
}

function Kpi({ label, value, sub }: { label: string, value: any, sub?: string }) {
  return (
    <div className="card">
      <div style={{ fontSize: '.75rem', color: '#64748b' }}>{label}</div>
      <div style={{ fontSize: '1.5rem', fontWeight: 800 }}>{value}</div>
      {sub && <div style={{ fontSize: '.75rem', color: '#94a3b8' }}>{sub}</div>}
    </div>
  )
}

function FunnelRow({ label, value, max, colour, suffix }:
  { label: string, value: number, max: number, colour: string, suffix?: string }) {
  const pct = max > 0 ? (value / max) * 100 : 0
  return (
    <div style={{ marginBottom: 8 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between',
                    fontSize: '.8rem', marginBottom: 4 }}>
        <span>{label}</span>
        <span>{value.toLocaleString('en-IN')} {suffix && <span style={{ color: '#94a3b8' }}>({suffix})</span>}</span>
      </div>
      <div style={{ height: 8, background: '#f1f5f9', borderRadius: 4 }}>
        <div style={{
          width: `${pct}%`, height: '100%',
          background: colour, borderRadius: 4,
        }} />
      </div>
    </div>
  )
}
