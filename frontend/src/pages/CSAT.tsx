import { useState } from 'react'
import Layout from '../components/Layout'
import { Star, TrendingUp, Download, BarChart3 } from 'lucide-react'

const RESPONSES = [
  { id:1, contact:'Priya Sharma', rating:5, comment:'Excellent support! Very quick and helpful.', agent:'Rahul', date:'Apr 25' },
  { id:2, contact:'Amit Patel', rating:5, comment:'Amazing experience, resolved in minutes!', agent:'Priya', date:'Apr 24' },
  { id:3, contact:'Dev Kumar', rating:4, comment:'Good service but took a bit long', agent:'Rahul', date:'Apr 24' },
  { id:4, contact:'Anita Singh', rating:5, comment:'Perfect! Will recommend to others', agent:'Priya', date:'Apr 23' },
  { id:5, contact:'Meena Gupta', rating:3, comment:'Okay, but could be faster', agent:'Rahul', date:'Apr 23' },
  { id:6, contact:'Vikram Nair', rating:5, comment:'Outstanding customer service!', agent:'Priya', date:'Apr 22' },
  { id:7, contact:'Sunita Joshi', rating:2, comment:'Had to explain the issue 3 times', agent:'Rahul', date:'Apr 22' },
]

const dist = [0, 1, 1, 5, 2, 4].map((v, i) => ({ rating: i+0, count: v })).filter(x=>x.rating>0)
const totalResponses = RESPONSES.length
const avgRating = (RESPONSES.reduce((a,r)=>a+r.rating,0)/totalResponses).toFixed(1)
const csat = Math.round((RESPONSES.filter(r=>r.rating>=4).length/totalResponses)*100)

function Stars({ n }: { n: number }) {
  return <span>{Array.from({length:5}).map((_,i)=><Star key={i} size={14} fill={i<n?'#f59e0b':'none'} color={i<n?'#f59e0b':'var(--border)'}/>)}</span>
}

export default function CSATPage() {
  const [activeTab, setActiveTab] = useState<'responses'|'badge'|'settings'>('responses')

  return (
    <Layout>
      <div className="page-header">
        <div>
          <h1 className="page-title">CSAT — Customer Satisfaction</h1>
          <p className="page-subtitle">Collect and analyze satisfaction scores from every conversation</p>
        </div>
        <button className="btn btn-secondary btn-sm"><Download size={13}/> Export CSV</button>
      </div>

      <div className="content">
        <div className="grid grid-4" style={{ marginBottom:20 }}>
          <div className="stat-card orange">
            <div style={{ display:'flex',alignItems:'center',gap:6,marginBottom:8 }}>{Array.from({length:5}).map((_,i)=><Star key={i} size={16} fill="#f59e0b" color="#f59e0b"/>)}</div>
            <div className="stat-value">{avgRating}</div>
            <div className="stat-label">Avg Rating</div>
          </div>
          <div className="stat-card green">
            <div className="stat-value">{csat}%</div>
            <div className="stat-label">CSAT Score</div>
            <div className="stat-change up"><TrendingUp size={12}/> +5.2% this month</div>
          </div>
          <div className="stat-card blue">
            <div className="stat-value">{totalResponses}</div>
            <div className="stat-label">Responses</div>
          </div>
          <div className="stat-card purple">
            <div className="stat-value">78%</div>
            <div className="stat-label">Response Rate</div>
          </div>
        </div>

        <div className="tabs">
          {[['responses','⭐ Responses'],['badge','🏅 Share Badge'],['settings','⚙️ Settings']].map(([t,l]) => (
            <button key={t} className={`tab${activeTab===t?' active':''}`} onClick={()=>setActiveTab(t as any)}>{l}</button>
          ))}
        </div>

        {activeTab === 'responses' && (
          <div className="grid grid-2">
            <div className="col">
              <div className="card">
                <div className="card-title" style={{ marginBottom:16 }}>Rating Distribution</div>
                {[5,4,3,2,1].map(r => {
                  const count = RESPONSES.filter(x=>x.rating===r).length
                  const pct = Math.round((count/totalResponses)*100)
                  return (
                    <div key={r} style={{ display:'flex',alignItems:'center',gap:10,marginBottom:8 }}>
                      <div style={{ display:'flex',gap:2,flexShrink:0 }}>{Array.from({length:r}).map((_,i)=><Star key={i} size={12} fill="#f59e0b" color="#f59e0b"/>)}</div>
                      <div className="progress" style={{ flex:1 }}>
                        <div className="progress-bar" style={{ width:`${pct}%`,background:r>=4?'var(--accent-2)':r===3?'var(--warning)':'var(--danger)' }}/>
                      </div>
                      <span style={{ fontSize:12,fontWeight:600,width:32,textAlign:'right' }}>{count}</span>
                      <span style={{ fontSize:11,color:'var(--muted)',width:32 }}>{pct}%</span>
                    </div>
                  )
                })}
              </div>
              <div className="card">
                <div className="card-title" style={{ marginBottom:16 }}>Agent Performance</div>
                {[{name:'Priya',avg:'4.8',responses:4},{name:'Rahul',avg:'3.5',responses:3}].map((a,i)=>(
                  <div key={i} style={{ display:'flex',alignItems:'center',gap:12,padding:'10px 0',borderBottom:i<1?'1px solid var(--border)':'none' }}>
                    <div className="avatar sm" style={{ background:`hsl(${i*80+200},60%,45%)` }}>{a.name[0]}</div>
                    <div style={{ flex:1 }}>
                      <div style={{ fontWeight:600,fontSize:13 }}>{a.name}</div>
                      <div style={{ fontSize:11,color:'var(--muted)' }}>{a.responses} responses</div>
                    </div>
                    <div style={{ display:'flex',alignItems:'center',gap:4 }}>
                      <Star size={14} fill="#f59e0b" color="#f59e0b"/>
                      <span style={{ fontWeight:700 }}>{a.avg}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
            <div className="card">
              <div className="card-title" style={{ marginBottom:16 }}>Recent Feedback</div>
              <div style={{ display:'flex',flexDirection:'column',gap:10 }}>
                {RESPONSES.map(r => (
                  <div key={r.id} style={{ background:'var(--panel-2)',borderRadius:'var(--radius)',padding:'12px 14px' }}>
                    <div style={{ display:'flex',alignItems:'center',justifyContent:'space-between',marginBottom:6 }}>
                      <div style={{ display:'flex',alignItems:'center',gap:8 }}>
                        <div className="avatar sm" style={{ background:`hsl(${r.id*55},60%,45%)` }}>{r.contact[0]}</div>
                        <span style={{ fontWeight:600,fontSize:13 }}>{r.contact}</span>
                      </div>
                      <div style={{ display:'flex',alignItems:'center',gap:8 }}>
                        <Stars n={r.rating}/>
                        <span style={{ fontSize:11,color:'var(--muted)' }}>{r.date}</span>
                      </div>
                    </div>
                    <div style={{ fontSize:13,color:'var(--text-secondary)',fontStyle:'italic' }}>"{r.comment}"</div>
                    <div style={{ fontSize:11,color:'var(--muted)',marginTop:4 }}>Agent: {r.agent}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {activeTab === 'badge' && (
          <div style={{ display:'flex',flexDirection:'column',alignItems:'center',gap:24,padding:'40px 0' }}>
            <div style={{ background:'linear-gradient(135deg,#1e2d45,#0f1829)',border:'1px solid var(--border)',borderRadius:24,padding:32,textAlign:'center',boxShadow:'0 20px 60px rgba(0,0,0,0.5)',width:320 }}>
              <div style={{ fontSize:48,marginBottom:8 }}>⭐</div>
              <div style={{ fontWeight:800,fontSize:28,color:'#f59e0b' }}>{avgRating}</div>
              <div style={{ fontSize:14,color:'var(--muted)',marginBottom:8 }}>Customer Rating</div>
              <div style={{ display:'flex',justifyContent:'center',gap:4,marginBottom:12 }}>
                {Array.from({length:5}).map((_,i) => <Star key={i} size={22} fill="#f59e0b" color="#f59e0b"/>)}
              </div>
              <div style={{ fontWeight:700,fontSize:16 }}>{csat}% CSAT Score</div>
              <div style={{ fontSize:12,color:'var(--muted)',marginTop:4 }}>Based on {totalResponses} verified reviews</div>
              <div style={{ marginTop:16,padding:'8px 0',borderTop:'1px solid var(--border)',fontSize:12,color:'var(--muted)',display:'flex',alignItems:'center',justifyContent:'center',gap:6 }}>
                <span style={{ fontWeight:700,color:'var(--accent)' }}>🤖 BotSphere AI</span> Verified
              </div>
            </div>
            <div style={{ display:'flex',gap:10 }}>
              <button className="btn btn-secondary btn-sm">📋 Copy Badge HTML</button>
              <button className="btn btn-secondary btn-sm">🖼️ Download PNG</button>
              <button className="btn btn-sm">Share on Social</button>
            </div>
          </div>
        )}

        {activeTab === 'settings' && (
          <div className="card" style={{ maxWidth:560 }}>
            <h3>CSAT Survey Settings</h3>
            <div className="col">
              <div style={{ display:'flex',alignItems:'center',justifyContent:'space-between' }}>
                <div><div style={{ fontWeight:600,fontSize:13 }}>Auto-send after conversation closes</div><div style={{ fontSize:12,color:'var(--muted)' }}>Send rating request when agent marks resolved</div></div>
                <div className="toggle on"/>
              </div>
              <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Survey Message</label>
                <textarea defaultValue="Hi! How would you rate your experience with us today? (Reply 1-5 ⭐)" rows={3}/></div>
              <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Send delay after close</label>
                <div style={{ display:'flex',gap:8 }}>
                  <input type="number" defaultValue={5} style={{ width:80 }}/>
                  <select><option>Minutes</option><option>Hours</option></select>
                </div>
              </div>
              <div style={{ display:'flex',alignItems:'center',justifyContent:'space-between' }}>
                <div><div style={{ fontWeight:600,fontSize:13 }}>Request comment on low ratings</div><div style={{ fontSize:12,color:'var(--muted)' }}>Ask for feedback when rating is 3 or below</div></div>
                <div className="toggle on"/>
              </div>
              <button className="btn">Save Settings</button>
            </div>
          </div>
        )}
      </div>
    </Layout>
  )
}
