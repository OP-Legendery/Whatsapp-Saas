import { useState } from 'react'
import { Link } from 'react-router-dom'
import Layout from '../components/Layout'
import AIKeysPanel from '../components/AIKeysPanel'

const TABS = ['Profile','Business Hours','Team & RBAC','API Keys','AI Keys','Notifications','Security','Billing','Danger Zone']

const AGENTS = [
  { id:1, name:'Arjun Sharma',  email:'arjun@biz.com',  role:'admin',   status:'active',  created:'Mar 1'  },
  { id:2, name:'Priya Patel',   email:'priya@biz.com',  role:'manager', status:'active',  created:'Mar 5'  },
  { id:3, name:'Ravi Kumar',    email:'ravi@biz.com',   role:'agent',   status:'active',  created:'Mar 10' },
  { id:4, name:'Meena Singh',   email:'meena@biz.com',  role:'agent',   status:'invited', created:'Apr 20' },
]

const ROLE_COLOR: Record<string,string> = { admin:'#ef4444', manager:'#f59e0b', agent:'#22c55e' }
const DAYS = ['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday']

const API_KEYS = [
  { id:'k1', name:'Production API', key:'bs_live_****_****_****_abc1', created:'Mar 1',  lastUsed:'2h ago', perms:['read','write'] },
  { id:'k2', name:'Webhook Secret', key:'bs_whk_****_****_****_def2', created:'Mar 1',  lastUsed:'5m ago', perms:['webhook'] },
  { id:'k3', name:'Analytics',      key:'bs_anl_****_****_****_ghi3', created:'Apr 10', lastUsed:'1d ago', perms:['read'] },
]

export default function Settings() {
  const [tab, setTab] = useState('Profile')
  const [hours, setHours] = useState(DAYS.map((d,i) => ({ day:d, open:i<5, from:'09:00', to:'18:00' })))
  const [agents] = useState(AGENTS)
  const [twoFA, setTwoFA] = useState(false)
  const [ipAllow, setIpAllow] = useState(false)

  const [profile, setProfile] = useState({
    business_name:'BotSphere Demo', phone:'+91 98765 43210', email:'admin@demo.com',
    website:'https://demo.com', description:'Your AI-powered WhatsApp automation', timezone:'Asia/Kolkata',
  })

  return (
    <Layout>
      <h1 style={{ margin:'0 0 20px' }}>Settings</h1>

      <div style={{ display:'flex', gap:0, borderBottom:'1px solid #334155', marginBottom:24, overflowX:'auto' }}>
        {TABS.map(t => (
          <button key={t} onClick={()=>setTab(t)}
            style={{ padding:'8px 14px', background:'none', border:'none', cursor:'pointer', fontSize:13,
              color:tab===t?'#6366f1':'#94a3b8', borderBottom:tab===t?'2px solid #6366f1':'2px solid transparent',
              whiteSpace:'nowrap', fontWeight:tab===t?700:400 }}>
            {t}
          </button>
        ))}
      </div>

      {/* PROFILE */}
      {tab === 'Profile' && (
        <div style={{ maxWidth:540 }}>
          <div className="card">
            <div style={{ fontWeight:700, marginBottom:16 }}>Business Profile</div>
            <div style={{ display:'flex', flexDirection:'column', gap:12 }}>
              {[
                { label:'Business Name', key:'business_name' as const },
                { label:'WhatsApp Phone', key:'phone' as const },
                { label:'Email', key:'email' as const },
                { label:'Website', key:'website' as const },
                { label:'Timezone', key:'timezone' as const },
              ].map(f => (
                <div key={f.key}>
                  <label style={{ fontSize:11, color:'#64748b', display:'block', marginBottom:4 }}>{f.label}</label>
                  <input value={profile[f.key]} onChange={e=>setProfile({...profile,[f.key]:e.target.value})} />
                </div>
              ))}
              <div>
                <label style={{ fontSize:11, color:'#64748b', display:'block', marginBottom:4 }}>Description</label>
                <textarea value={profile.description} onChange={e=>setProfile({...profile,description:e.target.value})}
                  style={{ height:80, resize:'none' }} />
              </div>
              <button className="btn btn-sm" style={{ alignSelf:'flex-start' }}>Save Profile</button>
            </div>
          </div>
        </div>
      )}

      {/* BUSINESS HOURS */}
      {tab === 'Business Hours' && (
        <div style={{ maxWidth:600 }}>
          <div className="card">
            <div style={{ fontWeight:700, marginBottom:16 }}>Business Hours</div>
            <p style={{ color:'#64748b', fontSize:12, margin:'0 0 16px' }}>
              Set your operating hours. Auto-replies will be sent outside these times.
            </p>
            {hours.map((h,i) => (
              <div key={h.day} style={{ display:'flex', gap:12, alignItems:'center', marginBottom:10 }}>
                <input type="checkbox" checked={h.open} onChange={e=>{ const nh=[...hours]; nh[i].open=e.target.checked; setHours(nh) }} />
                <span style={{ width:90, fontSize:13, fontWeight:h.open?600:400, color:h.open?'#e2e8f0':'#64748b' }}>{h.day}</span>
                {h.open ? (
                  <>
                    <input type="time" value={h.from} onChange={e=>{ const nh=[...hours]; nh[i].from=e.target.value; setHours(nh) }}
                      style={{ width:110 }} />
                    <span style={{ color:'#64748b' }}>to</span>
                    <input type="time" value={h.to} onChange={e=>{ const nh=[...hours]; nh[i].to=e.target.value; setHours(nh) }}
                      style={{ width:110 }} />
                  </>
                ) : (
                  <span style={{ color:'#64748b', fontSize:12 }}>Closed</span>
                )}
              </div>
            ))}
            <div style={{ marginTop:16 }}>
              <label style={{ fontSize:11, color:'#64748b', display:'block', marginBottom:4 }}>Auto-reply outside hours</label>
              <textarea placeholder="We're currently closed. Our business hours are Mon-Fri 9am-6pm IST. We'll respond when we're back!" style={{ height:80, resize:'none' }} />
            </div>
            <button className="btn btn-sm" style={{ marginTop:12 }}>Save Hours</button>
          </div>
        </div>
      )}

      {/* TEAM & RBAC */}
      {tab === 'Team & RBAC' && (
        <div>
          <div className="card" style={{ marginBottom:16 }}>
            <div style={{ display:'flex', justifyContent:'space-between', marginBottom:16 }}>
              <div style={{ fontWeight:700 }}>Team Members</div>
              <button className="btn btn-sm">Invite Member</button>
            </div>
            <table>
              <thead><tr><th>Name</th><th>Email</th><th>Role</th><th>Status</th><th>Joined</th><th></th></tr></thead>
              <tbody>
                {agents.map(a => (
                  <tr key={a.id}>
                    <td style={{ fontWeight:600 }}>{a.name}</td>
                    <td style={{ color:'#64748b', fontSize:12 }}>{a.email}</td>
                    <td>
                      <select defaultValue={a.role} style={{ fontSize:12, padding:'2px 6px', width:100 }}>
                        <option value="admin">Admin</option>
                        <option value="manager">Manager</option>
                        <option value="agent">Agent</option>
                      </select>
                    </td>
                    <td><span className={`badge ${a.status==='active'?'ok':'pending'}`}>{a.status}</span></td>
                    <td style={{ fontSize:11, color:'#64748b' }}>{a.created}</td>
                    <td><button className="btn btn-sm btn-danger" style={{ fontSize:10 }}>Remove</button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="card">
            <div style={{ fontWeight:700, marginBottom:12 }}>Role Permissions</div>
            <table>
              <thead><tr><th>Permission</th><th style={{ textAlign:'center' }}>Admin</th><th style={{ textAlign:'center' }}>Manager</th><th style={{ textAlign:'center' }}>Agent</th></tr></thead>
              <tbody>
                {[
                  ['View inbox','Full','Full','Full'],
                  ['Reply to messages','Full','Full','Full'],
                  ['Create flows','Full','Full','No'],
                  ['Send broadcasts','Full','Full','No'],
                  ['Manage contacts','Full','Full','View'],
                  ['View analytics','Full','Full','No'],
                  ['Manage team','Full','No','No'],
                  ['Billing','Full','No','No'],
                  ['API keys','Full','No','No'],
                ].map(([perm,...vals]) => (
                  <tr key={perm as string}>
                    <td style={{ fontSize:13 }}>{perm}</td>
                    {vals.map((v,i) => <td key={i} style={{ textAlign:'center', fontSize:12 }}>{v}</td>)}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* API KEYS */}
      {tab === 'API Keys' && (
        <div>
          <div className="card" style={{ marginBottom:16 }}>
            <div style={{ display:'flex', justifyContent:'space-between', marginBottom:16 }}>
              <div>
                <div style={{ fontWeight:700 }}>API Keys</div>
                <div style={{ fontSize:12, color:'#64748b' }}>Use these to integrate BotSphere AI with your applications</div>
              </div>
              <button className="btn btn-sm">Generate Key</button>
            </div>
            {API_KEYS.map(k => (
              <div key={k.id} className="card" style={{ background:'#0b1220', marginBottom:8 }}>
                <div style={{ display:'flex', justifyContent:'space-between', alignItems:'center' }}>
                  <div>
                    <div style={{ fontWeight:600 }}>{k.name}</div>
                    <code style={{ fontSize:12, color:'#6366f1', background:'#1e293b', padding:'2px 8px', borderRadius:4, marginTop:4, display:'inline-block' }}>{k.key}</code>
                  </div>
                  <div style={{ display:'flex', gap:6 }}>
                    <button className="btn btn-sm btn-secondary" style={{ fontSize:10 }}>Reveal</button>
                    <button className="btn btn-sm btn-secondary" style={{ fontSize:10 }}>Copy</button>
                    <button className="btn btn-sm btn-danger" style={{ fontSize:10 }}>Revoke</button>
                  </div>
                </div>
                <div style={{ display:'flex', gap:16, marginTop:8, fontSize:11, color:'#64748b' }}>
                  <span>Created: {k.created}</span>
                  <span>Last used: {k.lastUsed}</span>
                  <span>Permissions: {k.perms.join(', ')}</span>
                </div>
              </div>
            ))}
          </div>

          <div className="card">
            <div style={{ fontWeight:700, marginBottom:8 }}>API Documentation</div>
            <p style={{ color:'#64748b', fontSize:12, margin:'0 0 12px' }}>
              BotSphere AI exposes a REST API compatible with the OpenAPI spec. Integrate with any language.
            </p>
            <a href="/api/docs" target="_blank" className="btn btn-sm btn-secondary">Open API Docs (Swagger)</a>
          </div>
        </div>
      )}

      {/* AI KEYS */}
      {tab === 'AI Keys' && <AIKeysPanel />}

      {/* SECURITY */}
      {tab === 'Security' && (
        <div style={{ maxWidth:540 }}>
          <div className="card" style={{ marginBottom:16 }}>
            <div style={{ fontWeight:700, marginBottom:12 }}>Two-Factor Authentication</div>
            <p style={{ color:'#64748b', fontSize:12, margin:'0 0 12px' }}>
              Require TOTP code on every login to protect your account.
            </p>
            <div style={{ display:'flex', alignItems:'center', gap:12 }}>
              <div style={{ width:44, height:24, borderRadius:99, background:twoFA?'#22c55e':'#334155', cursor:'pointer', position:'relative', transition:'background 0.2s' }}
                onClick={()=>setTwoFA(!twoFA)}>
                <div style={{ width:18, height:18, borderRadius:'50%', background:'white', position:'absolute', top:3, left:twoFA?22:3, transition:'left 0.2s' }} />
              </div>
              <span style={{ fontWeight:600 }}>{twoFA?'Enabled':'Disabled'}</span>
            </div>
            {twoFA && (
              <div style={{ marginTop:12, padding:12, background:'#0b1220', border:'1px solid #334155', borderRadius:8 }}>
                <div style={{ fontSize:11, color:'#64748b', marginBottom:8 }}>Scan this QR with your authenticator app</div>
                <div style={{ width:100, height:100, background:'#1e293b', borderRadius:8, display:'flex', alignItems:'center', justifyContent:'center', fontSize:32 }}>TOTP</div>
                <div style={{ marginTop:8 }}>
                  <input placeholder="Enter 6-digit code to verify" style={{ maxWidth:200 }} />
                  <button className="btn btn-sm" style={{ marginLeft:8 }}>Verify</button>
                </div>
              </div>
            )}
          </div>

          <div className="card" style={{ marginBottom:16 }}>
            <div style={{ fontWeight:700, marginBottom:12 }}>IP Allowlist</div>
            <p style={{ color:'#64748b', fontSize:12, margin:'0 0 12px' }}>Only allow API access from specific IP addresses.</p>
            <div style={{ display:'flex', alignItems:'center', gap:12, marginBottom:12 }}>
              <div style={{ width:44, height:24, borderRadius:99, background:ipAllow?'#22c55e':'#334155', cursor:'pointer', position:'relative' }}
                onClick={()=>setIpAllow(!ipAllow)}>
                <div style={{ width:18, height:18, borderRadius:'50%', background:'white', position:'absolute', top:3, left:ipAllow?22:3, transition:'left 0.2s' }} />
              </div>
              <span>{ipAllow?'Enabled':'Disabled'}</span>
            </div>
            {ipAllow && (
              <div style={{ display:'flex', gap:8 }}>
                <input placeholder="e.g. 103.21.244.0/22" style={{ flex:1 }} />
                <button className="btn btn-sm">Add IP</button>
              </div>
            )}
          </div>

          <div className="card">
            <div style={{ fontWeight:700, marginBottom:12 }}>Session Management</div>
            <div style={{ display:'flex', flexDirection:'column', gap:8 }}>
              {[
                { device:'Chrome — Mumbai, IN', time:'Active now', current:true },
                { device:'Firefox — Delhi, IN',  time:'2 hours ago', current:false },
                { device:'Mobile Safari — iOS',  time:'Yesterday',  current:false },
              ].map((s,i) => (
                <div key={i} style={{ display:'flex', justifyContent:'space-between', alignItems:'center', padding:'8px 10px', background:'#0b1220', borderRadius:8 }}>
                  <div>
                    <div style={{ fontSize:13 }}>{s.device}</div>
                    <div style={{ fontSize:11, color:'#64748b' }}>{s.time}</div>
                  </div>
                  {s.current ? <span style={{ fontSize:11, color:'#22c55e' }}>Current</span> : <button className="btn btn-sm btn-danger" style={{ fontSize:10 }}>Revoke</button>}
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* NOTIFICATIONS */}
      {tab === 'Notifications' && (
        <div style={{ maxWidth:540 }}>
          <div className="card">
            <div style={{ fontWeight:700, marginBottom:16 }}>Notification Preferences</div>
            {[
              { label:'New message in inbox', sub:'WhatsApp notification when a new customer message arrives' },
              { label:'Agent assignment', sub:'When a conversation is assigned to you' },
              { label:'Quota alert (80%)', sub:'Email when you\'re at 80% of your monthly message quota' },
              { label:'Payment received', sub:'WhatsApp notification for each successful payment' },
              { label:'Booking confirmed', sub:'Email when a new booking is made' },
              { label:'Weekly report', sub:'Sunday summary of your key metrics' },
              { label:'Campaign completed', sub:'Notification when a drip campaign finishes' },
              { label:'Template rejected', sub:'Alert when Meta rejects a template' },
            ].map((n,i) => (
              <div key={i} style={{ display:'flex', justifyContent:'space-between', alignItems:'center', padding:'10px 0', borderBottom:'1px solid #1e293b' }}>
                <div>
                  <div style={{ fontSize:13, fontWeight:600 }}>{n.label}</div>
                  <div style={{ fontSize:11, color:'#64748b' }}>{n.sub}</div>
                </div>
                <div style={{ display:'flex', gap:8 }}>
                  <label style={{ fontSize:11, color:'#64748b' }}>Email <input type="checkbox" defaultChecked /></label>
                  <label style={{ fontSize:11, color:'#64748b' }}>WA <input type="checkbox" defaultChecked={i<4} /></label>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* DANGER ZONE */}
      {tab === 'Danger Zone' && (
        <div style={{ maxWidth:540 }}>
          <div className="card" style={{ border:'1px solid #ef4444' }}>
            <div style={{ fontWeight:700, color:'#ef4444', marginBottom:16 }}>Danger Zone</div>
            <div style={{ display:'flex', flexDirection:'column', gap:16 }}>
              {[
                { action:'Export All Data', desc:'Download all your contacts, messages, and settings as JSON.', btn:'Export Data', danger:false },
                { action:'Reset All Settings', desc:'Reset all settings to defaults. Keeps contacts and messages.', btn:'Reset Settings', danger:true },
                { action:'Delete Account', desc:'Permanently delete your BotSphere account and all data. This cannot be undone.', btn:'Delete Account', danger:true },
              ].map(a => (
                <div key={a.action} style={{ padding:12, background:'#0b1220', border:`1px solid ${a.danger?'#ef4444':'#334155'}`, borderRadius:8 }}>
                  <div style={{ fontWeight:600, marginBottom:4 }}>{a.action}</div>
                  <div style={{ fontSize:12, color:'#64748b', marginBottom:10 }}>{a.desc}</div>
                  <button className={`btn btn-sm ${a.danger?'btn-danger':'btn-secondary'}`}>{a.btn}</button>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* BILLING stub */}
      {tab === 'Billing' && (
        <div className="card" style={{ textAlign:'center', padding:40 }}>
          <div style={{ fontWeight:700, marginBottom:8 }}>Free self-hosted subscription controls</div>
          <p style={{ color:'#64748b' }}>View the free-forever self-hosted plan, usage meters, and zero-cost add-ons.</p>
          <Link to="/subscription" className="btn">Go to Subscription</Link>
        </div>
      )}
    </Layout>
  )
}
