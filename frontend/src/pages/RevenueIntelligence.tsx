import { useState } from 'react'
import Layout from '../components/Layout'
import { TrendingUp, DollarSign, Users, ShoppingCart, Target, ArrowUpRight, ArrowDownRight, Calendar } from 'lucide-react'

// Mock sparkline data
function Sparkline({ data, color }: { data: number[]; color: string }) {
  const max = Math.max(...data, 1)
  return (
    <div className="sparkline" style={{height:40}}>
      {data.map((v,i)=>(
        <div
          key={i}
          className="sparkline-bar"
          style={{
            height:`${(v/max)*100}%`,
            background:color,
            opacity:0.7+0.3*(i/data.length),
          }}
        />
      ))}
    </div>
  )
}

const MOCK_REVENUE = [12400,15200,11800,18900,22100,19400,24500,28700,31200,27800,33400,38200]
const MOCK_ORDERS  = [43,52,38,61,74,65,82,96,104,93,112,127]
const MOCK_CONTACTS= [120,145,98,167,189,201,224,198,241,228,263,287]

const COHORT = [
  { month:'Jan', retained:[100,72,58,44,39,35], size:243 },
  { month:'Feb', retained:[100,68,51,43,37], size:198 },
  { month:'Mar', retained:[100,75,62,49,41], size:312 },
  { month:'Apr', retained:[100,71,55,46], size:267 },
  { month:'May', retained:[100,79,64,52], size:334 },
  { month:'Jun', retained:[100,74,59], size:289 },
]

const TOP_CAMPAIGNS = [
  { name:'Summer Sale Broadcast', revenue:'₹1,24,500', orders:312, roas:'4.2x', change:+18 },
  { name:'Diwali Flash Deals',    revenue:'₹98,200',  orders:247, roas:'3.8x', change:+24 },
  { name:'New User Welcome Flow', revenue:'₹67,800',  orders:189, roas:'8.1x', change:+7  },
  { name:'Re-engagement Win-back', revenue:'₹45,300', orders:134, roas:'6.3x', change:-3  },
  { name:'Product Launch Flow',   revenue:'₹38,700',  orders:98,  roas:'5.7x', change:+11 },
]

const ATTRIBUTION = [
  { channel:'WhatsApp Broadcast', pct:42, revenue:'₹2,14,600', color:'#6366f1' },
  { channel:'Drip Campaigns',     pct:28, revenue:'₹1,43,100', color:'#22c55e' },
  { channel:'Bot Automation',     pct:18, revenue:'₹92,000',   color:'#06b6d4' },
  { channel:'Agent Conversations',pct:12, revenue:'₹61,400',   color:'#f59e0b' },
]

export default function RevenueIntelligence() {
  const [period, setPeriod] = useState('30d')

  const totalRev = '₹5,11,100'
  const prevRev  = '₹4,28,400'
  const growth   = '+19.3%'

  return (
    <Layout>
      <div style={{display:'flex',justifyContent:'space-between',alignItems:'center',marginBottom:20}}>
        <div>
          <h1 style={{margin:0,display:'flex',alignItems:'center',gap:10}}>
            <TrendingUp size={22} style={{color:'var(--green)'}}/>Revenue Intelligence
          </h1>
          <div style={{color:'var(--text-2)',fontSize:12,marginTop:2}}>Revenue attribution, LTV analysis & forecasting</div>
        </div>
        <div style={{display:'flex',gap:8}}>
          {['7d','30d','90d','1y'].map(p=>(
            <button
              key={p}
              onClick={()=>setPeriod(p)}
              className={`btn btn-sm ${period===p?'':'btn-secondary'}`}
            >{p}</button>
          ))}
        </div>
      </div>

      {/* KPIs */}
      <div className="grid grid-4" style={{marginBottom:24}}>
        {[
          {
            label:'Total Revenue',value:totalRev,sub:`vs ${prevRev} prev`,change:'+19.3%',up:true,
            icon:<DollarSign size={18}/>,color:'indigo',sparkData:MOCK_REVENUE,sparkColor:'var(--accent)'
          },
          {
            label:'Total Orders',value:'1,327',sub:'Avg order ₹3,851',change:'+14.7%',up:true,
            icon:<ShoppingCart size={18}/>,color:'green',sparkData:MOCK_ORDERS,sparkColor:'var(--green)'
          },
          {
            label:'Paying Contacts',value:'2,847',sub:'23.4% conversion',change:'+8.2%',up:true,
            icon:<Users size={18}/>,color:'amber',sparkData:MOCK_CONTACTS,sparkColor:'var(--amber)'
          },
          {
            label:'Avg LTV',value:'₹8,240',sub:'12-month estimate',change:'+4.1%',up:true,
            icon:<Target size={18}/>,color:'cyan',sparkData:[60,65,70,68,75,72,80,84,88,85,90,96],sparkColor:'var(--accent-3)'
          },
        ].map(k=>(
          <div key={k.label} className={`stat-card ${k.color}`}>
            <div style={{display:'flex',justifyContent:'space-between',alignItems:'flex-start',marginBottom:8}}>
              <div style={{color:'var(--text-2)'}}>{k.icon}</div>
              <span style={{
                fontSize:11,fontWeight:700,padding:'2px 8px',borderRadius:99,
                background:k.up?'rgba(34,197,94,0.15)':'rgba(239,68,68,0.15)',
                color:k.up?'var(--green)':'var(--red)',
                display:'flex',alignItems:'center',gap:3,
              }}>
                {k.up?<ArrowUpRight size={10}/>:<ArrowDownRight size={10}/>}{k.change}
              </span>
            </div>
            <div style={{fontSize:22,fontWeight:800}}>{k.value}</div>
            <div style={{fontSize:11,color:'var(--text-2)',margin:'4px 0 10px'}}>{k.sub}</div>
            <Sparkline data={k.sparkData} color={k.sparkColor}/>
          </div>
        ))}
      </div>

      <div className="grid grid-2" style={{marginBottom:20}}>
        {/* Revenue over time */}
        <div className="card">
          <div style={{fontWeight:700,marginBottom:16,display:'flex',justifyContent:'space-between',alignItems:'center'}}>
            <span>📈 Revenue Over Time</span>
            <span style={{fontSize:12,color:'var(--green)',fontWeight:800}}>↑ {growth}</span>
          </div>
          <div style={{height:120,display:'flex',gap:3,alignItems:'flex-end'}}>
            {MOCK_REVENUE.map((v,i)=>{
              const max=Math.max(...MOCK_REVENUE)
              const months=['J','F','M','A','M','J','J','A','S','O','N','D']
              return (
                <div key={i} style={{flex:1,display:'flex',flexDirection:'column',alignItems:'center',gap:4}}>
                  <div
                    style={{
                      width:'100%', borderRadius:'4px 4px 0 0',
                      background:`linear-gradient(180deg,var(--accent),rgba(99,102,241,0.3))`,
                      height:`${(v/max)*110}px`,
                      transition:'height 0.3s ease',
                      cursor:'pointer',
                    }}
                    title={`₹${v.toLocaleString('en-IN')}`}
                  />
                  <div style={{fontSize:9,color:'var(--muted)'}}>{months[i]}</div>
                </div>
              )
            })}
          </div>
        </div>

        {/* Revenue Attribution */}
        <div className="card">
          <div style={{fontWeight:700,marginBottom:16}}>🎯 Revenue Attribution</div>
          {ATTRIBUTION.map(a=>(
            <div key={a.channel} style={{marginBottom:12}}>
              <div style={{display:'flex',justifyContent:'space-between',fontSize:12,marginBottom:4}}>
                <span style={{fontWeight:600}}>{a.channel}</span>
                <span style={{color:a.color,fontWeight:700}}>{a.revenue}</span>
              </div>
              <div style={{height:6,background:'rgba(255,255,255,0.07)',borderRadius:99,overflow:'hidden'}}>
                <div style={{height:'100%',width:`${a.pct}%`,background:a.color,borderRadius:99,transition:'width 0.6s ease'}}/>
              </div>
              <div style={{fontSize:10,color:'var(--muted)',marginTop:2}}>{a.pct}% of total revenue</div>
            </div>
          ))}
        </div>
      </div>

      {/* Top Campaigns */}
      <div className="card" style={{marginBottom:20}}>
        <div style={{fontWeight:700,marginBottom:16}}>🏆 Top Revenue-Generating Campaigns</div>
        <table>
          <thead>
            <tr>
              <th>Campaign</th>
              <th>Revenue</th>
              <th>Orders</th>
              <th>ROAS</th>
              <th>vs Last Period</th>
            </tr>
          </thead>
          <tbody>
            {TOP_CAMPAIGNS.map((c,i)=>(
              <tr key={i}>
                <td>
                  <div style={{display:'flex',alignItems:'center',gap:8}}>
                    <div style={{width:4,height:32,borderRadius:99,background:i<3?'var(--green)':'var(--border-2)'}}/>
                    <div>
                      <div style={{fontWeight:600}}>{c.name}</div>
                      {i===0&&<span className="badge ok" style={{fontSize:10}}>Top performer</span>}
                    </div>
                  </div>
                </td>
                <td style={{fontWeight:700,color:'var(--green)'}}>{c.revenue}</td>
                <td>{c.orders.toLocaleString()}</td>
                <td>
                  <span style={{
                    padding:'2px 8px', borderRadius:99, fontSize:11, fontWeight:700,
                    background:'rgba(6,182,212,0.15)', color:'var(--accent-3)'
                  }}>{c.roas}</span>
                </td>
                <td>
                  <span style={{
                    display:'inline-flex', alignItems:'center', gap:3,
                    fontSize:12, fontWeight:700,
                    color:c.change>=0?'var(--green)':'var(--red)',
                  }}>
                    {c.change>=0?<ArrowUpRight size={12}/>:<ArrowDownRight size={12}/>}
                    {Math.abs(c.change)}%
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Cohort Retention */}
      <div className="card" style={{marginBottom:20}}>
        <div style={{fontWeight:700,marginBottom:4}}>🔄 Cohort Retention Analysis</div>
        <div style={{color:'var(--text-2)',fontSize:12,marginBottom:16}}>% of customers retained each month after first purchase</div>
        <div style={{overflowX:'auto'}}>
          <table style={{minWidth:500}}>
            <thead>
              <tr>
                <th>Cohort</th>
                <th>Size</th>
                {['M0','M1','M2','M3','M4','M5'].map(m=><th key={m}>{m}</th>)}
              </tr>
            </thead>
            <tbody>
              {COHORT.map(c=>(
                <tr key={c.month}>
                  <td style={{fontWeight:600}}>{c.month} {new Date().getFullYear()}</td>
                  <td style={{color:'var(--text-2)'}}>{c.size}</td>
                  {Array(6).fill(0).map((_,i)=>{
                    const val=c.retained[i]
                    if (val===undefined) return <td key={i} style={{color:'var(--muted)'}}>—</td>
                    const bg=val>=70?'rgba(34,197,94,0.2)':val>=50?'rgba(245,158,11,0.15)':'rgba(239,68,68,0.1)'
                    const color=val>=70?'var(--green)':val>=50?'var(--amber)':'var(--red)'
                    return (
                      <td key={i}>
                        <span style={{padding:'2px 10px',borderRadius:6,background:bg,color,fontWeight:700,fontSize:12}}>
                          {val}%
                        </span>
                      </td>
                    )
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* 30-day Forecast */}
      <div className="card" style={{background:'linear-gradient(135deg,rgba(34,197,94,0.08),rgba(6,182,212,0.08))',border:'1px solid rgba(34,197,94,0.3)'}}>
        <div style={{display:'flex',justifyContent:'space-between',alignItems:'center',flexWrap:'wrap',gap:12}}>
          <div>
            <div style={{fontWeight:700,fontSize:16,marginBottom:4}}>
              <Calendar size={16} style={{verticalAlign:'middle',marginRight:6,color:'var(--green)'}}/>
              30-Day Revenue Forecast
            </div>
            <div style={{color:'var(--text-2)',fontSize:12}}>Based on current trajectory + seasonal patterns + campaign schedule</div>
          </div>
          <div style={{textAlign:'right'}}>
            <div style={{fontSize:28,fontWeight:800,color:'var(--green)'}}>₹6,43,000</div>
            <div style={{fontSize:12,color:'var(--text-2)'}}>Predicted · Confidence: <span style={{color:'var(--amber)',fontWeight:700}}>78%</span></div>
          </div>
        </div>
        <div style={{display:'flex',gap:20,marginTop:16,flexWrap:'wrap'}}>
          {[
            {label:'Conservative', value:'₹5,21,000', color:'var(--text-2)'},
            {label:'Base Case',    value:'₹6,43,000', color:'var(--green)'},
            {label:'Optimistic',   value:'₹7,89,000', color:'var(--accent)'},
          ].map(f=>(
            <div key={f.label} style={{background:'rgba(255,255,255,0.05)',padding:'10px 16px',borderRadius:'var(--radius)',flex:1}}>
              <div style={{fontSize:11,color:'var(--text-2)',fontWeight:600,marginBottom:4}}>{f.label}</div>
              <div style={{fontSize:18,fontWeight:800,color:f.color}}>{f.value}</div>
            </div>
          ))}
        </div>
      </div>
    </Layout>
  )
}
