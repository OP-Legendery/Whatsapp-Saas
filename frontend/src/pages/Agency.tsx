import { useState } from 'react'
import Layout from '../components/Layout'

const CLIENTS = [
  { id:'cl1', name:'FoodieHub',       plan:'Pro',        phone:'+91 98765 00001', msgs:12400, status:'active',  revenue:35000, health:92, joined:'Mar 1',  logo:'🍔' },
  { id:'cl2', name:'QuickFix Services',plan:'Growth',    phone:'+91 98765 00002', msgs:4200,  status:'active',  revenue:15000, health:78, joined:'Mar 10', logo:'🔧' },
  { id:'cl3', name:'MegaMart Retail', plan:'Enterprise', phone:'+91 98765 00003', msgs:89000, status:'active',  revenue:120000,health:95, joined:'Feb 5',  logo:'🏪' },
  { id:'cl4', name:'Sunrise Hotels',  plan:'Enterprise', phone:'+91 98765 00004', msgs:31000, status:'active',  revenue:200000,health:88, joined:'Jan 20', logo:'🏨' },
  { id:'cl5', name:'StyleHouse',      plan:'Starter',    phone:'+91 98765 00005', msgs:890,   status:'trial',   revenue:0,     health:45, joined:'Apr 18', logo:'👗' },
  { id:'cl6', name:'OldSchool Co.',   plan:'Starter',    phone:'+91 98765 00006', msgs:120,   status:'churned', revenue:0,     health:12, joined:'Feb 28', logo:'📦' },
]

const PLAN_COLOR: Record<string,string> = { Starter:'#64748b', Growth:'#22c55e', Pro:'#6366f1', Enterprise:'#f59e0b' }
const STATUS_COLOR: Record<string,string> = { active:'#22c55e', trial:'#f59e0b', churned:'#ef4444' }

function HealthBar({ val }: { val: number }) {
  const color = val > 70 ? '#22c55e' : val > 40 ? '#f59e0b' : '#ef4444'
  return (
    <div style={{ display:'flex', alignItems:'center', gap:6 }}>
      <div style={{ width:60, height:5, background:'#1e293b', borderRadius:3 }}>
        <div style={{ height:'100%', background:color, borderRadius:3, width:`${val}%` }} />
      </div>
      <span style={{ fontSize:11, color }}>{val}</span>
    </div>
  )
}

const WHITE_LABEL = {
  brand_name: 'MyBotPlatform',
  primary_color: '#6366f1',
  logo_url: 'https://example.com/logo.png',
  custom_domain: 'app.mybotplatform.com',
  hide_botsphere: true,
}

export default function Agency() {
  const [clients] = useState(CLIENTS)
  const [tab, setTab] = useState<'clients'|'whitelabel'|'billing'>('clients')
  const [wl, setWl] = useState(WHITE_LABEL)
  const [showAdd, setShowAdd] = useState(false)
  const [selected, setSelected] = useState<any>(null)

  const totalRevenue = clients.reduce((s,c)=>s+c.revenue,0)
  const activeClients = clients.filter(c=>c.status==='active').length
  const totalMsgs = clients.reduce((s,c)=>s+c.msgs,0)

  return (
    <Layout>
      <div style={{ display:'flex', justifyContent:'space-between', alignItems:'center', marginBottom:20 }}>
        <div>
          <h1 style={{ margin:0 }}>Agency Dashboard</h1>
          <div style={{ color:'#64748b', fontSize:12 }}>Manage all client accounts from one place</div>
        </div>
        <button className="btn btn-sm" onClick={()=>setShowAdd(true)}>➕ Add Client</button>
      </div>

      {/* KPIs */}
      <div style={{ display:'grid', gridTemplateColumns:'repeat(4,1fr)', gap:12, marginBottom:20 }}>
        <div className="card" style={{ textAlign:'center' }}>
          <div style={{ fontSize:26, fontWeight:700, color:'#22c55e' }}>{activeClients}</div>
          <div style={{ fontSize:11, color:'#64748b' }}>Active Clients</div>
        </div>
        <div className="card" style={{ textAlign:'center' }}>
          <div style={{ fontSize:26, fontWeight:700, color:'#6366f1' }}>₹{(totalRevenue/100000).toFixed(1)}L</div>
          <div style={{ fontSize:11, color:'#64748b' }}>Total Client Revenue</div>
        </div>
        <div className="card" style={{ textAlign:'center' }}>
          <div style={{ fontSize:26, fontWeight:700, color:'#f59e0b' }}>{(totalMsgs/1000).toFixed(0)}k</div>
          <div style={{ fontSize:11, color:'#64748b' }}>Messages Sent</div>
        </div>
        <div className="card" style={{ textAlign:'center' }}>
          <div style={{ fontSize:26, fontWeight:700, color:'#ef4444' }}>{clients.filter(c=>c.status==='churned').length}</div>
          <div style={{ fontSize:11, color:'#64748b' }}>Churned</div>
        </div>
      </div>

      {/* Tabs */}
      <div style={{ display:'flex', gap:0, borderBottom:'1px solid #334155', marginBottom:20 }}>
        {[['clients','👥 Clients'],['whitelabel','🎨 White Label'],['billing','💰 Agency Billing']].map(([k,l]) => (
          <button key={k} onClick={()=>setTab(k as any)}
            style={{ padding:'8px 16px', background:'none', border:'none', cursor:'pointer', fontSize:13,
              color:tab===k?'#6366f1':'#94a3b8', borderBottom:tab===k?'2px solid #6366f1':'2px solid transparent', fontWeight:tab===k?700:400 }}>
            {l}
          </button>
        ))}
      </div>

      {/* CLIENTS */}
      {tab === 'clients' && (
        <div>
          {showAdd && (
            <div className="card" style={{ marginBottom:16, border:'1px solid #6366f1' }}>
              <div style={{ fontWeight:700, marginBottom:12 }}>➕ Add Client Account</div>
              <div style={{ display:'grid', gridTemplateColumns:'repeat(3,1fr)', gap:10 }}>
                <input placeholder="Business name" />
                <input placeholder="Phone number (+91...)" />
                <input placeholder="Contact email" />
                <select>
                  <option>Starter</option><option>Growth</option><option>Pro</option><option>Enterprise</option>
                </select>
                <input placeholder="WhatsApp Phone Number ID" />
                <input placeholder="Access Token" type="password" />
              </div>
              <div style={{ display:'flex', gap:8, marginTop:10 }}>
                <button className="btn btn-sm">Create Client</button>
                <button className="btn btn-sm btn-secondary" onClick={()=>setShowAdd(false)}>Cancel</button>
              </div>
            </div>
          )}

          <div style={{ display:'grid', gridTemplateColumns:selected?'1fr 320px':'1fr', gap:16 }}>
            <div className="card" style={{ padding:0 }}>
              <table>
                <thead><tr><th>Client</th><th>Plan</th><th>Messages</th><th>Revenue</th><th>Health</th><th>Status</th><th>Actions</th></tr></thead>
                <tbody>
                  {clients.map(c => (
                    <tr key={c.id} style={{ cursor:'pointer', background:selected?.id===c.id?'#1e293b':'' }} onClick={()=>setSelected(selected?.id===c.id?null:c)}>
                      <td>
                        <div style={{ display:'flex', alignItems:'center', gap:8 }}>
                          <span style={{ fontSize:22 }}>{c.logo}</span>
                          <div>
                            <div style={{ fontWeight:700 }}>{c.name}</div>
                            <div style={{ fontSize:11, color:'#64748b' }}>Joined {c.joined}</div>
                          </div>
                        </div>
                      </td>
                      <td><span style={{ fontSize:11, fontWeight:700, color:PLAN_COLOR[c.plan] }}>{c.plan}</span></td>
                      <td style={{ fontWeight:600 }}>{c.msgs.toLocaleString()}</td>
                      <td style={{ color:'#22c55e', fontWeight:600 }}>₹{c.revenue.toLocaleString('en-IN')}</td>
                      <td><HealthBar val={c.health} /></td>
                      <td><span style={{ fontSize:11, color:STATUS_COLOR[c.status], fontWeight:600 }}>● {c.status}</span></td>
                      <td>
                        <div style={{ display:'flex', gap:4 }}>
                          <button className="btn btn-sm btn-secondary" style={{ fontSize:10 }}>Login As</button>
                          <button className="btn btn-sm btn-secondary" style={{ fontSize:10 }}>📊</button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {selected && (
              <div className="card" style={{ position:'sticky', top:0 }}>
                <div style={{ display:'flex', justifyContent:'space-between', marginBottom:12 }}>
                  <div style={{ fontWeight:700 }}>Client Profile</div>
                  <button onClick={()=>setSelected(null)} style={{ background:'none', border:'none', cursor:'pointer', color:'#64748b', fontSize:18 }}>×</button>
                </div>
                <div style={{ textAlign:'center', marginBottom:16 }}>
                  <div style={{ fontSize:48 }}>{selected.logo}</div>
                  <div style={{ fontWeight:700, fontSize:16 }}>{selected.name}</div>
                  <div style={{ fontSize:11, color:PLAN_COLOR[selected.plan], fontWeight:700 }}>{selected.plan} Plan</div>
                </div>
                {[
                  { label:'Phone', val:selected.phone },
                  { label:'Messages', val:selected.msgs.toLocaleString() },
                  { label:'Revenue', val:'₹'+selected.revenue.toLocaleString('en-IN') },
                  { label:'Health', val:selected.health+'/100' },
                  { label:'Status', val:selected.status },
                  { label:'Joined', val:selected.joined },
                ].map(r => (
                  <div key={r.label} style={{ display:'flex', justifyContent:'space-between', padding:'6px 0', borderBottom:'1px solid #1e293b', fontSize:12 }}>
                    <span style={{ color:'#64748b' }}>{r.label}</span><span style={{ fontWeight:600 }}>{r.val}</span>
                  </div>
                ))}
                <div style={{ display:'flex', flexDirection:'column', gap:6, marginTop:14 }}>
                  <button className="btn btn-sm">🔐 Login As Client</button>
                  <button className="btn btn-sm btn-secondary">📊 Full Analytics</button>
                  <button className="btn btn-sm btn-secondary">📨 Send Message</button>
                  <button className="btn btn-sm btn-danger">⬆ Upgrade Plan</button>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* WHITE LABEL */}
      {tab === 'whitelabel' && (
        <div style={{ maxWidth:560 }}>
          <div className="card" style={{ border:'1px solid #6366f1', marginBottom:16 }}>
            <div style={{ fontWeight:700, marginBottom:4 }}>🎨 White-Label Configuration</div>
            <p style={{ color:'#64748b', fontSize:12, margin:'0 0 16px' }}>
              Customize BotSphere to appear as your own branded platform. Your clients will see your brand, not ours.
            </p>
            <div style={{ display:'flex', flexDirection:'column', gap:12 }}>
              {[
                { label:'Brand Name',     key:'brand_name',    type:'text' },
                { label:'Custom Domain',  key:'custom_domain', type:'text' },
                { label:'Logo URL',       key:'logo_url',      type:'text' },
                { label:'Primary Color',  key:'primary_color', type:'color' },
              ].map(f => (
                <div key={f.key}>
                  <label style={{ fontSize:11, color:'#64748b', display:'block', marginBottom:4 }}>{f.label}</label>
                  <div style={{ display:'flex', gap:8, alignItems:'center' }}>
                    <input type={f.type} value={(wl as any)[f.key]}
                      onChange={e=>setWl({...wl,[f.key]:e.target.value})}
                      style={{ flex:1, ...(f.type==='color'?{ width:50, height:36, padding:2 }:{}) }} />
                    {f.key==='custom_domain' && <span style={{ fontSize:11, color:'#22c55e' }}>✓ DNS Verified</span>}
                  </div>
                </div>
              ))}
              <div style={{ display:'flex', alignItems:'center', gap:10 }}>
                <div style={{ width:44, height:24, borderRadius:99, background:wl.hide_botsphere?'#22c55e':'#334155', cursor:'pointer', position:'relative' }}
                  onClick={()=>setWl({...wl,hide_botsphere:!wl.hide_botsphere})}>
                  <div style={{ width:18, height:18, borderRadius:'50%', background:'white', position:'absolute', top:3, left:wl.hide_botsphere?22:3, transition:'left 0.2s' }} />
                </div>
                <span style={{ fontSize:13 }}>Hide "Powered by BotSphere"</span>
              </div>
              <button className="btn btn-sm" style={{ alignSelf:'flex-start', marginTop:4 }}>💾 Save White-Label Config</button>
            </div>
          </div>

          {/* Preview */}
          <div className="card" style={{ background:'#0b1220' }}>
            <div style={{ fontSize:11, color:'#64748b', marginBottom:10, fontWeight:700 }}>PREVIEW</div>
            <div style={{ background:'#1e293b', borderRadius:10, padding:16, border:'1px solid #334155' }}>
              <div style={{ fontWeight:700, fontSize:16, color:wl.primary_color }}>
                {wl.brand_name || 'Your Brand'} ✨
              </div>
              <div style={{ fontSize:11, color:'#64748b' }}>{wl.custom_domain}</div>
              <div style={{ marginTop:10, display:'flex', gap:6 }}>
                <div style={{ width:10, height:10, borderRadius:'50%', background:wl.primary_color }} />
                <span style={{ fontSize:11, color:'#94a3b8' }}>Branded navigation, login, and emails</span>
              </div>
              {!wl.hide_botsphere && <div style={{ fontSize:9, color:'#64748b', marginTop:8 }}>Powered by BotSphere AI</div>}
            </div>
          </div>
        </div>
      )}

      {/* AGENCY BILLING */}
      {tab === 'billing' && (
        <div>
          <div className="card" style={{ marginBottom:16 }}>
            <div style={{ fontWeight:700, marginBottom:12 }}>💰 Agency Revenue Summary</div>
            <div style={{ display:'grid', gridTemplateColumns:'repeat(3,1fr)', gap:12 }}>
              {[
                { label:'MRR (Your cut)', val:'₹37,500', sub:'25% margin on client plans', color:'#22c55e' },
                { label:'This Month',     val:'₹37,500', sub:'3 invoices paid',            color:'#6366f1' },
                { label:'Pending',        val:'₹12,500', sub:'2 invoices due',             color:'#f59e0b' },
              ].map(s => (
                <div key={s.label} style={{ textAlign:'center', padding:16, background:'#0b1220', borderRadius:10 }}>
                  <div style={{ fontSize:24, fontWeight:700, color:s.color }}>{s.val}</div>
                  <div style={{ fontWeight:600, fontSize:13 }}>{s.label}</div>
                  <div style={{ fontSize:11, color:'#64748b' }}>{s.sub}</div>
                </div>
              ))}
            </div>
          </div>
          <div className="card" style={{ padding:0 }}>
            <div style={{ padding:'12px 16px', borderBottom:'1px solid #334155', fontWeight:700 }}>Client Billing</div>
            <table>
              <thead><tr><th>Client</th><th>Plan</th><th>Monthly Bill</th><th>Your Margin</th><th>Status</th></tr></thead>
              <tbody>
                {clients.filter(c=>c.status!=='churned').map(c => {
                  const bill = c.plan==='Enterprise'?15000:c.plan==='Pro'?5000:c.plan==='Growth'?2500:999
                  return (
                    <tr key={c.id}>
                      <td style={{ fontWeight:600 }}>{c.name}</td>
                      <td><span style={{ color:PLAN_COLOR[c.plan], fontWeight:700, fontSize:12 }}>{c.plan}</span></td>
                      <td>₹{bill.toLocaleString('en-IN')}</td>
                      <td style={{ color:'#22c55e', fontWeight:600 }}>₹{Math.round(bill*0.25).toLocaleString('en-IN')}</td>
                      <td><span className="badge ok">Paid</span></td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </Layout>
  )
}
