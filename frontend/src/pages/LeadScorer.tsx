import { useState } from 'react'
import Layout from '../components/Layout'

const LEADS = [
  { id:1, name:'Rahul Sharma',   phone:'+91 98765 43210', score:92, grade:'A', source:'WhatsApp', msgs:15, lastActive:'2h ago', tags:['interested','budget-ready'],    industry:'Retail',    revenue:'₹50k+', intent:'high' },
  { id:2, name:'Tech Solutions', phone:'+91 87654 32109', score:88, grade:'A', source:'Website',  msgs:8,  lastActive:'1d ago', tags:['decision-maker'],               industry:'Tech',      revenue:'₹2L+',  intent:'high' },
  { id:3, name:'Priya Patel',    phone:'+91 76543 21098', score:71, grade:'B', source:'Referral', msgs:6,  lastActive:'2d ago', tags:['comparing-options'],            industry:'Fashion',   revenue:'₹20k',  intent:'medium' },
  { id:4, name:'Sneha Boutique', phone:'+91 65432 10987', score:65, grade:'B', source:'Instagram',msgs:4,  lastActive:'3d ago', tags:['price-sensitive'],              industry:'Fashion',   revenue:'₹10k',  intent:'medium' },
  { id:5, name:'Amit Enterprises',phone:'+91 54321 09876',score:48, grade:'C', source:'Google Ad',msgs:3,  lastActive:'5d ago', tags:['early-stage'],                  industry:'Food',      revenue:'₹5k',   intent:'low' },
  { id:6, name:'Vikram Nair',    phone:'+91 43210 98765', score:35, grade:'D', source:'Cold',     msgs:1,  lastActive:'10d ago',tags:['unresponsive'],                 industry:'Unknown',   revenue:'?',     intent:'low' },
  { id:7, name:'Kavya Reddy',    phone:'+91 32109 87654', score:94, grade:'A', source:'WhatsApp', msgs:22, lastActive:'30m ago',tags:['repeat-buyer','budget-ready'],  industry:'Beauty',    revenue:'₹30k',  intent:'high' },
]

const GRADE_COLOR: Record<string,string> = { A:'#22c55e', B:'#f59e0b', C:'#f97316', D:'#ef4444' }
const INTENT_COLOR: Record<string,string> = { high:'#22c55e', medium:'#f59e0b', low:'#ef4444' }

const SCORING_RULES = [
  { rule:'Replied within 1 hour',    points:'+15', active:true },
  { rule:'Sent more than 5 messages',points:'+20', active:true },
  { rule:'Asked about pricing',      points:'+25', active:true },
  { rule:'Shared business details',  points:'+15', active:true },
  { rule:'No reply in 7 days',       points:'-20', active:true },
  { rule:'Opted out',                points:'-50', active:true },
  { rule:'Source: Referral',         points:'+10', active:false },
  { rule:'Industry: Enterprise',     points:'+20', active:false },
]

function ScoreBar({ score }: { score: number }) {
  const color = score >= 80 ? '#22c55e' : score >= 60 ? '#f59e0b' : score >= 40 ? '#f97316' : '#ef4444'
  return (
    <div style={{ display:'flex', alignItems:'center', gap:8 }}>
      <div style={{ flex:1, height:6, background:'#1e293b', borderRadius:3 }}>
        <div style={{ height:'100%', background:color, borderRadius:3, width:`${score}%`, transition:'width 0.5s' }} />
      </div>
      <span style={{ fontWeight:700, color, fontSize:13, minWidth:28 }}>{score}</span>
    </div>
  )
}

export default function LeadScorer() {
  const [leads]          = useState(LEADS)
  const [filter, setFilter] = useState<'all'|'high'|'medium'|'low'>('all')
  const [selected, setSelected] = useState<any>(null)
  const [rulesView, setRulesView] = useState(false)

  const filtered = filter === 'all' ? leads : leads.filter(l => l.intent === filter)
  const sorted = [...filtered].sort((a,b) => b.score - a.score)

  return (
    <Layout>
      <div style={{ display:'flex', justifyContent:'space-between', alignItems:'center', marginBottom:20 }}>
        <div>
          <h1 style={{ margin:0 }}>Lead Scorer</h1>
          <div style={{ color:'#64748b', fontSize:12 }}>AI-powered lead qualification · {leads.length} leads tracked</div>
        </div>
        <div style={{ display:'flex', gap:8 }}>
          <button className="btn btn-sm btn-secondary" onClick={()=>setRulesView(!rulesView)}>⚙️ Scoring Rules</button>
          <button className="btn btn-sm">📤 Export Hot Leads</button>
        </div>
      </div>

      {/* Stats */}
      <div style={{ display:'grid', gridTemplateColumns:'repeat(4,1fr)', gap:12, marginBottom:20 }}>
        {[
          { label:'Hot Leads (A)', val:leads.filter(l=>l.grade==='A').length, color:'#22c55e' },
          { label:'Warm Leads (B)', val:leads.filter(l=>l.grade==='B').length, color:'#f59e0b' },
          { label:'Cold Leads (C/D)', val:leads.filter(l=>l.grade==='C'||l.grade==='D').length, color:'#ef4444' },
          { label:'Avg Score', val:Math.round(leads.reduce((s,l)=>s+l.score,0)/leads.length), color:'#6366f1' },
        ].map(s => (
          <div key={s.label} className="card" style={{ textAlign:'center' }}>
            <div style={{ fontSize:28, fontWeight:700, color:s.color }}>{s.val}</div>
            <div style={{ fontSize:11, color:'#64748b' }}>{s.label}</div>
          </div>
        ))}
      </div>

      {/* Scoring Rules */}
      {rulesView && (
        <div className="card" style={{ marginBottom:16, border:'1px solid #6366f1' }}>
          <div style={{ fontWeight:700, marginBottom:12 }}>⚙️ Scoring Rules</div>
          <table>
            <thead><tr><th>Rule</th><th>Points</th><th>Active</th></tr></thead>
            <tbody>
              {SCORING_RULES.map((r,i) => (
                <tr key={i}>
                  <td>{r.rule}</td>
                  <td><span style={{ fontWeight:700, color:r.points.startsWith('+')?'#22c55e':'#ef4444' }}>{r.points}</span></td>
                  <td><input type="checkbox" defaultChecked={r.active} /></td>
                </tr>
              ))}
            </tbody>
          </table>
          <button className="btn btn-sm" style={{ marginTop:12 }}>Save Rules</button>
        </div>
      )}

      {/* Filter */}
      <div style={{ display:'flex', gap:6, marginBottom:16 }}>
        {(['all','high','medium','low'] as const).map(f => (
          <button key={f} className="btn btn-sm btn-secondary" onClick={()=>setFilter(f)}
            style={{ background:filter===f?INTENT_COLOR[f]||'#6366f1':'' }}>
            {f === 'all' ? 'All Leads' : `${f} intent`}
          </button>
        ))}
      </div>

      <div style={{ display:'grid', gridTemplateColumns:selected?'1fr 320px':'1fr', gap:16 }}>
        {/* Leads table */}
        <div className="card" style={{ padding:0 }}>
          <table>
            <thead>
              <tr><th>Lead</th><th>Score</th><th>Grade</th><th>Intent</th><th>Source</th><th>Messages</th><th>Last Active</th><th></th></tr>
            </thead>
            <tbody>
              {sorted.map(l => (
                <tr key={l.id} style={{ cursor:'pointer', background:selected?.id===l.id?'#1e293b':'' }} onClick={()=>setSelected(selected?.id===l.id?null:l)}>
                  <td>
                    <div style={{ fontWeight:600 }}>{l.name}</div>
                    <div style={{ fontSize:11, color:'#64748b' }}>{l.phone}</div>
                    <div style={{ display:'flex', gap:3, marginTop:3 }}>
                      {l.tags.map(t => <span key={t} style={{ fontSize:9, padding:'1px 5px', borderRadius:99, background:'#6366f122', color:'#818cf8' }}>{t}</span>)}
                    </div>
                  </td>
                  <td style={{ minWidth:120 }}><ScoreBar score={l.score} /></td>
                  <td><span style={{ fontWeight:800, fontSize:18, color:GRADE_COLOR[l.grade] }}>{l.grade}</span></td>
                  <td><span style={{ fontSize:11, fontWeight:700, color:INTENT_COLOR[l.intent] }}>● {l.intent}</span></td>
                  <td style={{ fontSize:12, color:'#64748b' }}>{l.source}</td>
                  <td style={{ fontWeight:600 }}>{l.msgs}</td>
                  <td style={{ fontSize:11, color:'#64748b' }}>{l.lastActive}</td>
                  <td>
                    <button className="btn btn-sm" style={{ fontSize:10 }}>💬 Message</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Lead detail panel */}
        {selected && (
          <div className="card" style={{ position:'sticky', top:0 }}>
            <div style={{ display:'flex', justifyContent:'space-between', marginBottom:12 }}>
              <div style={{ fontWeight:700 }}>Lead Profile</div>
              <button onClick={()=>setSelected(null)} style={{ background:'none', border:'none', cursor:'pointer', color:'#64748b', fontSize:18 }}>×</button>
            </div>
            <div style={{ textAlign:'center', marginBottom:16 }}>
              <div style={{ width:56, height:56, borderRadius:'50%', background:GRADE_COLOR[selected.grade], display:'flex', alignItems:'center', justifyContent:'center', fontSize:24, fontWeight:700, margin:'0 auto 8px' }}>
                {selected.grade}
              </div>
              <div style={{ fontWeight:700, fontSize:16 }}>{selected.name}</div>
              <div style={{ color:'#64748b', fontSize:12 }}>{selected.phone}</div>
            </div>

            <div style={{ marginBottom:12 }}>
              <div style={{ fontSize:11, color:'#64748b', marginBottom:4 }}>Lead Score</div>
              <ScoreBar score={selected.score} />
            </div>

            {[
              { label:'Intent',      val:selected.intent,     color:INTENT_COLOR[selected.intent] },
              { label:'Industry',    val:selected.industry,   color:'#e2e8f0' },
              { label:'Est. Revenue',val:selected.revenue,    color:'#22c55e' },
              { label:'Source',      val:selected.source,     color:'#e2e8f0' },
              { label:'Messages',    val:selected.msgs,       color:'#6366f1' },
              { label:'Last Active', val:selected.lastActive, color:'#e2e8f0' },
            ].map(r => (
              <div key={r.label} style={{ display:'flex', justifyContent:'space-between', padding:'6px 0', borderBottom:'1px solid #1e293b', fontSize:12 }}>
                <span style={{ color:'#64748b' }}>{r.label}</span>
                <span style={{ color:r.color, fontWeight:600 }}>{r.val}</span>
              </div>
            ))}

            <div style={{ display:'flex', flexDirection:'column', gap:6, marginTop:14 }}>
              <button className="btn btn-sm">💬 Send Message</button>
              <button className="btn btn-sm btn-secondary">📋 Add to Campaign</button>
              <button className="btn btn-sm btn-secondary">🏷 Update Tag</button>
            </div>
          </div>
        )}
      </div>
    </Layout>
  )
}
