import { useState } from 'react'
import Layout from '../components/Layout'
import { Download, TrendingUp, TrendingDown, Users, MessageSquare, DollarSign, Clock } from 'lucide-react'

const DAYS = ['Mon','Tue','Wed','Thu','Fri','Sat','Sun']
const MONTHS = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']

function LineChart({ series, labels, height=140 }: { series:{label:string;data:number[];color:string}[]; labels:string[]; height?:number }) {
  const allV = series.flatMap(s=>s.data), maxV = Math.max(...allV,1), W=500, H=height, pts=labels.length
  const px=(i:number)=>(i/(pts-1))*W, py=(v:number)=>H-((v/maxV)*H*0.9)-H*0.05
  return (
    <svg width="100%" height={H} viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none">
      {series.map((s,si)=>{
        const points=s.data.map((v,i)=>`${px(i)},${py(v)}`).join(' ')
        const area=`${px(0)},${H} ${s.data.map((v,i)=>`${px(i)},${py(v)}`).join(' ')} ${px(pts-1)},${H}`
        return <g key={si}><polygon points={area} fill={s.color} opacity="0.08"/><polyline points={points} fill="none" stroke={s.color} strokeWidth="2.5" strokeLinejoin="round"/></g>
      })}
    </svg>
  )
}

function BarChart({ data }: { data:{label:string;value:number;color:string}[] }) {
  const max=Math.max(...data.map(d=>d.value),1)
  return (
    <div style={{ display:'flex',alignItems:'flex-end',gap:8,height:140 }}>
      {data.map((d,i)=>(
        <div key={i} style={{ display:'flex',flexDirection:'column',alignItems:'center',flex:1,gap:4 }}>
          <div style={{ fontSize:10,color:'var(--muted)' }}>{d.value.toLocaleString()}</div>
          <div style={{ width:'100%',background:d.color,borderRadius:'4px 4px 0 0',height:`${(d.value/max)*110}px`,minHeight:4,opacity:0.85,transition:'height 0.3s' }}/>
          <div style={{ fontSize:10,color:'var(--muted)',textAlign:'center' }}>{d.label}</div>
        </div>
      ))}
    </div>
  )
}

function DonutChart({ segments }: { segments:{label:string;value:number;color:string}[] }) {
  const total=segments.reduce((a,s)=>a+s.value,0), r=60, cx=75, cy=75, strokeW=18
  let cumulative=0
  const circumference=2*Math.PI*r
  return (
    <svg width={150} height={150}>
      {segments.map((s,i)=>{
        const pct=s.value/total, offset=circumference*(1-pct), dashArr=`${circumference*pct} ${circumference*(1-pct)}`
        const rotation=cumulative*360-90
        cumulative+=pct
        return <circle key={i} cx={cx} cy={cy} r={r} fill="none" stroke={s.color} strokeWidth={strokeW} strokeDasharray={dashArr} strokeDashoffset={0} transform={`rotate(${rotation} ${cx} ${cy})`} strokeLinecap="round"/>
      })}
      <text x={cx} y={cy-8} textAnchor="middle" fill="var(--text)" fontSize="18" fontWeight="800">{Math.round(segments[0].value/total*100)}%</text>
      <text x={cx} y={cy+10} textAnchor="middle" fill="var(--muted)" fontSize="10">delivered</text>
    </svg>
  )
}

export default function AnalyticsPage() {
  const [range, setRange] = useState<'7d'|'30d'|'90d'>('7d')
  const [activeTab, setActiveTab] = useState<'overview'|'messages'|'contacts'|'revenue'>('overview')

  const kpis = [
    { label:'Messages Sent', value:'12,847', change:'+18.3%', up:true, color:'blue', icon: MessageSquare },
    { label:'New Contacts', value:'847', change:'+7.1%', up:true, color:'green', icon: Users },
    { label:'Avg Response Time', value:'2.4 min', change:'-12%', up:true, color:'purple', icon: Clock },
    { label:'Revenue', value:'₹2,41,500', change:'+31%', up:true, color:'orange', icon: DollarSign },
  ]

  const weeklyData = {
    '7d': [240,310,280,420,390,510,475],
    '30d': [1200,980,1400,1600,1300,1800,2100,1900,2200,2400,2100,2600,2300,2800,2500,3000,2700,3200,2900,3400,3100,3600,3300,3800,3500,4000,3700,4200,3900,4100],
    '90d': Array.from({length:12},(_,i)=>8000+i*1200+Math.random()*2000|0),
  }

  const labels = { '7d': DAYS, '30d': Array.from({length:30},(_,i)=>`${i+1}`), '90d': MONTHS }

  const topFlows = [
    { name:'Welcome Flow', triggers:4821, completions:3891, rate:'80.7%', revenue:'₹48,210' },
    { name:'Abandoned Cart', triggers:2103, completions:987, rate:'46.9%', revenue:'₹1,18,400' },
    { name:'Appointment Reminder', triggers:1847, completions:1654, rate:'89.5%', revenue:'₹37,080' },
    { name:'Post-Purchase Upsell', triggers:1203, completions:512, rate:'42.6%', revenue:'₹72,180' },
  ]

  const topAgents = [
    { name:'Priya', msgs:847, resolved:821, rating:4.8, avgTime:'1.8 min' },
    { name:'Rahul', msgs:612, resolved:580, rating:4.2, avgTime:'3.2 min' },
    { name:'Anita', msgs:394, resolved:382, rating:4.9, avgTime:'1.4 min' },
  ]

  return (
    <Layout>
      <div className="page-header">
        <div>
          <h1 className="page-title">Analytics</h1>
          <p className="page-subtitle">Deep insights into your WhatsApp performance</p>
        </div>
        <div className="row">
          <div style={{ display:'flex',gap:2 }}>
            {(['7d','30d','90d'] as const).map(r=>(
              <button key={r} className={`btn btn-sm ${range===r?'':'btn-secondary'}`} onClick={()=>setRange(r)}>{r}</button>
            ))}
          </div>
          <button className="btn btn-secondary btn-sm"><Download size={13}/> Export PDF</button>
        </div>
      </div>

      <div className="content">
        <div className="grid grid-4" style={{ marginBottom:20 }}>
          {kpis.map((k,i)=>(
            <div key={i} className={`stat-card ${k.color}`}>
              <div className="stat-icon"><k.icon size={18}/></div>
              <div className="stat-value">{k.value}</div>
              <div className="stat-label">{k.label}</div>
              <div className={`stat-change ${k.up?'up':'down'}`}>
                {k.up?<TrendingUp size={12}/>:<TrendingDown size={12}/>} {k.change} vs last period
              </div>
            </div>
          ))}
        </div>

        <div className="tabs">
          {[['overview','📊 Overview'],['messages','💬 Messages'],['contacts','👥 Contacts'],['revenue','💰 Revenue']].map(([t,l])=>(
            <button key={t} className={`tab${activeTab===t?' active':''}`} onClick={()=>setActiveTab(t as any)}>{l}</button>
          ))}
        </div>

        {activeTab === 'overview' && (
          <div className="col">
            <div className="grid grid-2">
              <div className="card">
                <div className="card-header">
                  <div className="card-title">Message Volume</div>
                  <span className="badge green">↑ 18.3%</span>
                </div>
                <LineChart series={[
                  {label:'Sent',data:weeklyData[range].slice(0,labels[range].length),color:'#3b82f6'},
                  {label:'Delivered',data:weeklyData[range].slice(0,labels[range].length).map(v=>Math.round(v*0.87)),color:'#10b981'},
                  {label:'Read',data:weeklyData[range].slice(0,labels[range].length).map(v=>Math.round(v*0.7)),color:'#8b5cf6'},
                ]} labels={labels[range]}/>
                <div style={{ display:'flex',justifyContent:'space-around',marginTop:8 }}>
                  {labels[range].filter((_,i)=>i%(Math.ceil(labels[range].length/7))===0).map(l=><span key={l} style={{fontSize:10,color:'var(--muted)'}}>{l}</span>)}
                </div>
              </div>
              <div className="card">
                <div className="card-header"><div className="card-title">Delivery Breakdown</div></div>
                <div style={{ display:'flex',alignItems:'center',gap:24 }}>
                  <DonutChart segments={[
                    {label:'Delivered',value:11203,color:'#10b981'},
                    {label:'Read',value:8941,color:'#3b82f6'},
                    {label:'Failed',value:412,color:'#ef4444'},
                  ]}/>
                  <div style={{ flex:1 }}>
                    {[{l:'Delivered',v:11203,c:'#10b981'},{l:'Read',v:8941,c:'#3b82f6'},{l:'Clicked',v:2847,c:'#8b5cf6'},{l:'Failed',v:412,c:'#ef4444'}].map((s,i)=>(
                      <div key={i} style={{ display:'flex',alignItems:'center',gap:8,marginBottom:8 }}>
                        <div style={{ width:10,height:10,borderRadius:2,background:s.c,flexShrink:0 }}/>
                        <span style={{ fontSize:12,flex:1 }}>{s.l}</span>
                        <span style={{ fontSize:12,fontWeight:700 }}>{s.v.toLocaleString()}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>

            <div className="grid grid-2">
              <div className="card">
                <div className="card-header"><div className="card-title">Top Flows by Performance</div></div>
                <table>
                  <thead><tr><th>Flow</th><th>Triggered</th><th>Completed</th><th>Rate</th><th>Revenue</th></tr></thead>
                  <tbody>
                    {topFlows.map((f,i)=>(
                      <tr key={i}>
                        <td style={{fontWeight:600,fontSize:13}}>{f.name}</td>
                        <td>{f.triggers.toLocaleString()}</td>
                        <td>{f.completions.toLocaleString()}</td>
                        <td><span className="badge green">{f.rate}</span></td>
                        <td style={{fontWeight:700,color:'var(--accent-2)'}}>{f.revenue}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="card">
                <div className="card-header"><div className="card-title">Agent Leaderboard</div></div>
                {topAgents.map((a,i)=>(
                  <div key={i} style={{ display:'flex',alignItems:'center',gap:12,padding:'12px 0',borderBottom:i<topAgents.length-1?'1px solid var(--border)':'none' }}>
                    <div style={{ width:24,height:24,borderRadius:'50%',background:['#f59e0b','#94a3b8','#cd7f32'][i],display:'flex',alignItems:'center',justifyContent:'center',fontSize:12,fontWeight:800,color:'white',flexShrink:0 }}>
                      {i+1}
                    </div>
                    <div className="avatar sm" style={{ background:`hsl(${i*80+200},60%,45%)` }}>{a.name[0]}</div>
                    <div style={{ flex:1 }}>
                      <div style={{ fontWeight:600,fontSize:13 }}>{a.name}</div>
                      <div style={{ fontSize:11,color:'var(--muted)' }}>{a.msgs} msgs · ⭐{a.rating}</div>
                    </div>
                    <div style={{ textAlign:'right' }}>
                      <div style={{ fontWeight:700,fontSize:13,color:'var(--accent-2)' }}>{((a.resolved/a.msgs)*100).toFixed(1)}%</div>
                      <div style={{ fontSize:11,color:'var(--muted)' }}>⏱ {a.avgTime}</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="card">
              <div className="card-header"><div className="card-title">Messages by Day of Week</div></div>
              <BarChart data={DAYS.map((d,i)=>({
                label:d,
                value:[2840,3120,2890,4200,3950,2100,1480][i],
                color:['#3b82f6','#10b981','#8b5cf6','#3b82f6','#10b981','#f59e0b','#64748b'][i]
              }))}/>
            </div>
          </div>
        )}

        {activeTab === 'messages' && (
          <div className="col">
            <div className="grid grid-4">
              {[
                {label:'Total Sent',v:'12,847',color:'blue'},{label:'Delivered',v:'11,203',color:'green'},
                {label:'Read',v:'8,941',color:'purple'},{label:'Failed',v:'412',color:'orange'},
              ].map((s,i)=>(
                <div key={i} className={`stat-card ${s.color}`}><div className="stat-value">{s.v}</div><div className="stat-label">{s.label}</div></div>
              ))}
            </div>
            <div className="grid grid-2">
              <div className="card">
                <div className="card-title" style={{marginBottom:12}}>Message Types</div>
                {[{l:'Text',v:8421,c:'#3b82f6'},{l:'Image',v:2103,c:'#10b981'},{l:'Document',v:987,c:'#8b5cf6'},{l:'Audio',v:412,c:'#f59e0b'},{l:'Template',v:924,c:'#06b6d4'}].map((t,i)=>(
                  <div key={i} style={{marginBottom:10}}>
                    <div style={{display:'flex',justifyContent:'space-between',fontSize:13,marginBottom:4}}>
                      <span>{t.l}</span><span style={{fontWeight:700}}>{t.v.toLocaleString()}</span>
                    </div>
                    <div className="progress"><div className="progress-bar" style={{width:`${(t.v/8421)*100}%`,background:t.c}}/></div>
                  </div>
                ))}
              </div>
              <div className="card">
                <div className="card-title" style={{marginBottom:12}}>Hourly Distribution</div>
                <BarChart data={[6,7,8,9,10,11,12,13,14,15,16,17].map(h=>({
                  label:`${h}h`,
                  value:[120,380,720,1240,1680,1450,1120,980,1340,1580,1240,860][h-6],
                  color:'#3b82f6'
                }))}/>
              </div>
            </div>
          </div>
        )}

        {activeTab === 'contacts' && (
          <div className="col">
            <div className="grid grid-4">
              {[
                {label:'Total Contacts',v:'4,219',color:'blue'},{label:'New This Period',v:'847',color:'green'},
                {label:'Active (7d)',v:'2,104',color:'purple'},{label:'Unsubscribed',v:'38',color:'orange'},
              ].map((s,i)=>(
                <div key={i} className={`stat-card ${s.color}`}><div className="stat-value">{s.v}</div><div className="stat-label">{s.label}</div></div>
              ))}
            </div>
            <div className="grid grid-2">
              <div className="card">
                <div className="card-title" style={{marginBottom:12}}>Contact Growth</div>
                <LineChart series={[{label:'Contacts',data:[3200,3340,3480,3620,3780,3950,4100,4219],color:'#10b981'}]} labels={['Jan','Feb','Mar','Apr','May','Jun','Jul','Now']}/>
              </div>
              <div className="card">
                <div className="card-title" style={{marginBottom:12}}>Top Cities</div>
                {[{city:'Mumbai',v:892},{city:'Delhi',v:734},{city:'Bengaluru',v:612},{city:'Hyderabad',v:487},{city:'Pune',v:398},{city:'Chennai',v:312}].map((c,i)=>(
                  <div key={i} style={{marginBottom:10}}>
                    <div style={{display:'flex',justifyContent:'space-between',fontSize:13,marginBottom:4}}>
                      <span>{c.city}</span><span style={{fontWeight:700}}>{c.v}</span>
                    </div>
                    <div className="progress"><div className="progress-bar blue" style={{width:`${(c.v/892)*100}%`}}/></div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {activeTab === 'revenue' && (
          <div className="col">
            <div className="grid grid-4">
              {[
                {label:'Total Revenue',v:'₹2,41,500',color:'green'},{label:'Avg Deal Size',v:'₹8,450',color:'blue'},
                {label:'Deals Won',v:'28',color:'purple'},{label:'Conversion Rate',v:'3.2%',color:'orange'},
              ].map((s,i)=>(
                <div key={i} className={`stat-card ${s.color}`}><div className="stat-value">{s.v}</div><div className="stat-label">{s.label}</div></div>
              ))}
            </div>
            <div className="card">
              <div className="card-title" style={{marginBottom:16}}>Revenue by Flow</div>
              <BarChart data={topFlows.map((f,i)=>({
                label:f.name.substring(0,12),
                value:parseInt(f.revenue.replace(/[₹,]/g,'')),
                color:['#10b981','#3b82f6','#8b5cf6','#f59e0b'][i]
              }))}/>
            </div>
          </div>
        )}
      </div>
    </Layout>
  )
}
