import { useState } from 'react'
import Layout from '../components/Layout'
import { Plus, Play, Pause, Trash2, BarChart3, Users, Clock, TrendingUp, Edit } from 'lucide-react'

const CAMPAIGNS = [
  { id:1, name:'New User Welcome Drip', status:'active', contacts:2847, sent:12043, opens:8234, clicks:2107, step:3, steps:5, created:'Apr 1' },
  { id:2, name:'Win-back Inactive Users', status:'active', contacts:934, sent:4200, opens:2100, clicks:480, step:2, steps:4, created:'Apr 8' },
  { id:3, name:'Product Launch Series', status:'paused', contacts:5012, sent:0, opens:0, clicks:0, step:1, steps:7, created:'Apr 15' },
  { id:4, name:'Post-Purchase Upsell', status:'completed', contacts:1203, sent:5814, opens:4100, clicks:987, step:4, steps:4, created:'Mar 20' },
]

export default function CampaignsPage() {
  const [campaigns, setCampaigns] = useState(CAMPAIGNS)
  const [showAdd, setShowAdd] = useState(false)
  const [form, setForm] = useState({ name:'', delay:1, unit:'days' })

  const steps = [
    { day:0, msg:'👋 Welcome! Here\'s what we offer...', type:'message' },
    { day:1, msg:'📋 Here are our top features...', type:'message' },
    { day:3, msg:'❓ Got questions? We\'re here!', type:'message' },
    { day:7, msg:'🎁 Special offer just for you — 20% off!', type:'message' },
    { day:14, msg:'📊 How has your experience been?', type:'csat' },
  ]

  function toggleStatus(id: number) {
    setCampaigns(c => c.map(x => x.id===id ? { ...x, status: x.status==='active'?'paused':'active' } : x))
  }

  return (
    <Layout>
      <div className="page-header">
        <div>
          <h1 className="page-title">Drip Campaigns</h1>
          <p className="page-subtitle">Automated multi-step message sequences</p>
        </div>
        <button className="btn btn-sm" onClick={()=>setShowAdd(true)}><Plus size={14}/> New Campaign</button>
      </div>

      <div className="content">
        <div className="grid grid-4" style={{ marginBottom:20 }}>
          {[
            { label:'Active Campaigns', value: campaigns.filter(c=>c.status==='active').length, color:'green' },
            { label:'Total Enrolled', value: campaigns.reduce((a,c)=>a+c.contacts,0).toLocaleString(), color:'blue' },
            { label:'Messages Sent', value: campaigns.reduce((a,c)=>a+c.sent,0).toLocaleString(), color:'purple' },
            { label:'Avg Open Rate', value:'68.3%', color:'orange' },
          ].map((s,i) => (
            <div key={i} className={`stat-card ${s.color}`}>
              <div className="stat-value">{s.value}</div>
              <div className="stat-label">{s.label}</div>
            </div>
          ))}
        </div>

        <div className="col">
          {campaigns.map(c => (
            <div key={c.id} className="card">
              <div className="row-between" style={{ marginBottom:16 }}>
                <div>
                  <div style={{ display:'flex',alignItems:'center',gap:10,marginBottom:4 }}>
                    <h3 style={{ margin:0 }}>{c.name}</h3>
                    <span className={`badge ${c.status==='active'?'green':c.status==='paused'?'yellow':'gray'}`}>{c.status}</span>
                  </div>
                  <div style={{ fontSize:12,color:'var(--muted)' }}>Created {c.created} · {c.steps} steps</div>
                </div>
                <div className="row">
                  <button className="btn btn-secondary btn-sm"><Edit size={13}/></button>
                  <button className="btn btn-secondary btn-sm" onClick={()=>toggleStatus(c.id)}>
                    {c.status==='active' ? <><Pause size={13}/> Pause</> : <><Play size={13}/> Resume</>}
                  </button>
                  <button className="btn btn-danger btn-sm"><Trash2 size={13}/></button>
                </div>
              </div>

              {/* Step Progress */}
              <div style={{ marginBottom:16 }}>
                <div style={{ fontSize:12,color:'var(--muted)',marginBottom:8 }}>Sequence Progress</div>
                <div style={{ display:'flex',gap:0 }}>
                  {Array.from({length:c.steps}).map((_,i) => (
                    <div key={i} style={{ flex:1,display:'flex',flexDirection:'column',alignItems:'center',gap:4 }}>
                      <div style={{ width:'100%',height:6,background: i < c.step ? 'var(--accent)' : i === c.step-1 ? 'var(--accent)' : 'var(--border)',
                        borderRadius: i===0?'99px 0 0 99px':i===c.steps-1?'0 99px 99px 0':'0',transition:'background 0.3s' }}/>
                      <div style={{ fontSize:10,color: i < c.step ? 'var(--accent)' : 'var(--muted)' }}>D{steps[i]?.day||i+1}</div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Stats */}
              <div className="grid grid-4">
                {[
                  { label:'Contacts', value:c.contacts.toLocaleString(), icon:<Users size={13}/>, color:'var(--text)' },
                  { label:'Sent', value:c.sent.toLocaleString(), icon:<TrendingUp size={13}/>, color:'var(--accent)' },
                  { label:'Opened', value:c.opens.toLocaleString(), icon:<BarChart3 size={13}/>, color:'var(--accent-2)' },
                  { label:'Clicked', value:c.clicks.toLocaleString(), icon:<Clock size={13}/>, color:'var(--purple)' },
                ].map((s,i) => (
                  <div key={i} style={{ background:'var(--panel-2)',borderRadius:'var(--radius)',padding:'10px 12px' }}>
                    <div style={{ display:'flex',alignItems:'center',gap:6,color:'var(--muted)',marginBottom:4 }}>{s.icon}<span style={{ fontSize:11 }}>{s.label}</span></div>
                    <div style={{ fontWeight:700,fontSize:16,color:s.color }}>{s.value}</div>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>

      {showAdd && (
        <div className="modal-backdrop" onClick={()=>setShowAdd(false)}>
          <div className="modal modal-lg" onClick={e=>e.stopPropagation()}>
            <div className="modal-header">
              <h3 className="modal-title">New Drip Campaign</h3>
              <button className="btn btn-ghost btn-icon" onClick={()=>setShowAdd(false)}>✕</button>
            </div>
            <div style={{ marginBottom:16 }}>
              <label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Campaign Name</label>
              <input type="text" placeholder="e.g. Welcome Series" value={form.name} onChange={e=>setForm(f=>({...f,name:e.target.value}))}/>
            </div>
            <div style={{ marginBottom:16 }}>
              <div style={{ fontSize:13,fontWeight:600,marginBottom:12 }}>Sequence Steps</div>
              {steps.map((s,i) => (
                <div key={i} style={{ display:'flex',gap:12,alignItems:'flex-start',marginBottom:12,padding:12,background:'var(--panel-2)',borderRadius:'var(--radius)' }}>
                  <div style={{ width:28,height:28,borderRadius:'50%',background:'var(--accent-dim)',color:'var(--accent)',display:'flex',alignItems:'center',justifyContent:'center',fontWeight:700,fontSize:12,flexShrink:0 }}>{i+1}</div>
                  <div style={{ flex:1 }}>
                    <div style={{ fontSize:11,color:'var(--muted)',marginBottom:4 }}>Day {s.day}</div>
                    <textarea defaultValue={s.msg} rows={2} style={{ fontSize:12 }}/>
                  </div>
                  <button className="btn btn-ghost btn-icon btn-xs"><Trash2 size={12}/></button>
                </div>
              ))}
              <button className="btn btn-secondary btn-sm"><Plus size={13}/> Add Step</button>
            </div>
            <div className="modal-footer">
              <button className="btn btn-secondary" onClick={()=>setShowAdd(false)}>Cancel</button>
              <button className="btn" onClick={()=>setShowAdd(false)}>Create Campaign</button>
            </div>
          </div>
        </div>
      )}
    </Layout>
  )
}
