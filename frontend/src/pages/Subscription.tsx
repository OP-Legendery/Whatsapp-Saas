import { useState } from 'react'
import Layout from '../components/Layout'
import { Check, Zap, Crown, Star } from 'lucide-react'

const PLANS = [
  { id:'starter', name:'Starter', price:0, color:'gray', icon:'🚀',
    features:['2,000 demo contacts','5,000 messages/mo in mock mode','2 agents','3 WhatsApp flows','Basic analytics','Community support'],
    disabled:[] },
  { id:'growth', name:'Growth', price:0, color:'blue', icon:'⚡', popular:true,
    features:['10,000 contacts on your own database','50,000 self-hosted messages/mo','5 agents','Unlimited flows','Drip campaigns','Lead scorer','Advanced analytics','All integrations','AI with your own free-tier key','API access'],
    disabled:[] },
  { id:'enterprise', name:'Enterprise', price:0, color:'purple', icon:'👑',
    features:['Unlimited contacts','Unlimited messages','Unlimited agents','Everything in Growth','White label + custom domain','Self-hosted control','Custom integrations','Bring-your-own infrastructure'],
    disabled:[] },
]

export default function SubscriptionPage() {
  const [billing, setBilling] = useState<'monthly'|'yearly'>('monthly')
  const [current] = useState('growth')

  return (
    <Layout>
      <div className="page-header">
        <div>
          <h1 className="page-title">Subscription</h1>
          <p className="page-subtitle">Everything here is free in self-hosted mode</p>
        </div>
      </div>

      <div className="content">
        {/* Current Plan Banner */}
        <div style={{ background:'linear-gradient(135deg,rgba(59,130,246,0.15),rgba(139,92,246,0.1))',border:'1px solid rgba(59,130,246,0.3)',borderRadius:'var(--radius-lg)',padding:'16px 20px',marginBottom:28,display:'flex',alignItems:'center',justifyContent:'space-between' }}>
          <div style={{ display:'flex',alignItems:'center',gap:12 }}>
            <span style={{ fontSize:28 }}>⚡</span>
            <div>
              <div style={{ fontWeight:700,fontSize:15 }}>You're on the Free Forever Growth Plan</div>
              <div style={{ fontSize:12,color:'var(--muted)' }}>Self-hosted demo mode · ₹0/month</div>
            </div>
          </div>
          <div style={{ display:'flex',gap:8,alignItems:'center' }}>
            <div style={{ fontSize:13 }}>
              <span style={{ fontWeight:700,color:'var(--accent-2)' }}>6,241</span><span style={{ color:'var(--muted)' }}> / 10,000 contacts</span>
            </div>
            <div className="progress" style={{ width:120 }}>
              <div className="progress-bar blue" style={{ width:'62%' }}/>
            </div>
          </div>
        </div>

        {/* Billing Toggle */}
        <div style={{ display:'flex',alignItems:'center',justifyContent:'center',gap:16,marginBottom:28 }}>
          <span style={{ fontWeight:billing==='monthly'?700:400,color:billing==='monthly'?'var(--text)':'var(--muted)',fontSize:14 }}>Monthly</span>
          <div className={`toggle${billing==='yearly'?' on':''}`} onClick={()=>setBilling(b=>b==='monthly'?'yearly':'monthly')}/>
          <span style={{ fontWeight:billing==='yearly'?700:400,color:billing==='yearly'?'var(--text)':'var(--muted)',fontSize:14 }}>
            Yearly <span style={{ background:'var(--accent-2)',color:'white',fontSize:10,fontWeight:700,padding:'2px 6px',borderRadius:99,marginLeft:4 }}>Still ₹0</span>
          </span>
        </div>

        {/* Plan Cards */}
        <div className="grid grid-3" style={{ marginBottom:32 }}>
          {PLANS.map(plan=>{
            const price = plan.price
            const isCurrent = plan.id === current
            return (
              <div key={plan.id} style={{ background:'var(--panel)',border:`2px solid ${isCurrent?'var(--accent)':plan.color==='purple'?'rgba(139,92,246,0.3)':'var(--border)'}`,borderRadius:'var(--radius-lg)',padding:24,position:'relative',overflow:'hidden',transition:'all 0.2s' }}
                onMouseOver={e=>{ if(!isCurrent)(e.currentTarget as HTMLElement).style.borderColor='var(--border-bright)';(e.currentTarget as HTMLElement).style.transform='translateY(-2px)' }}
                onMouseOut={e=>{ (e.currentTarget as HTMLElement).style.borderColor=isCurrent?'var(--accent)':plan.color==='purple'?'rgba(139,92,246,0.3)':'var(--border)';(e.currentTarget as HTMLElement).style.transform='' }}>
                {plan.popular && <div style={{ position:'absolute',top:14,right:-20,background:'var(--accent)',color:'white',fontSize:10,fontWeight:700,padding:'3px 28px',transform:'rotate(35deg)' }}>POPULAR</div>}
                {isCurrent && <div style={{ position:'absolute',top:0,left:0,right:0,height:3,background:'linear-gradient(90deg,var(--accent),var(--purple))' }}/>}
                <div style={{ display:'flex',alignItems:'center',gap:10,marginBottom:12 }}>
                  <span style={{ fontSize:28 }}>{plan.icon}</span>
                  <div>
                    <div style={{ fontWeight:800,fontSize:16 }}>{plan.name}</div>
                    {isCurrent && <span className="badge blue" style={{ fontSize:10 }}>Current Plan</span>}
                  </div>
                </div>
                <div style={{ marginBottom:20 }}>
                  <span style={{ fontSize:36,fontWeight:800 }}>₹{price.toLocaleString()}</span>
                  <span style={{ fontSize:13,color:'var(--muted)' }}>/{billing==='yearly'?'mo, self-hosted yearly':'month'}</span>
                  <div style={{ fontSize:11,color:'var(--accent-2)',marginTop:2 }}>No subscription fees. Bring your own free hosting/API tiers.</div>
                </div>
                <div style={{ display:'flex',flexDirection:'column',gap:6,marginBottom:20 }}>
                  {plan.features.map((f,i)=>(
                    <div key={i} style={{ display:'flex',alignItems:'center',gap:8,fontSize:13 }}>
                      <Check size={14} color="var(--accent-2)" style={{ flexShrink:0 }}/>{f}
                    </div>
                  ))}
                  {plan.disabled.map((f,i)=>(
                    <div key={i} style={{ display:'flex',alignItems:'center',gap:8,fontSize:13,opacity:0.4 }}>
                      <span style={{ width:14,textAlign:'center',fontSize:12,flexShrink:0 }}>✕</span>{f}
                    </div>
                  ))}
                </div>
                <button className={`btn ${plan.color==='purple'?'btn-purple':''} w-full`}
                  style={{ background:isCurrent?'var(--panel-hover)':undefined,color:isCurrent?'var(--muted)':undefined }}
                  disabled={isCurrent}>
                  {isCurrent ? 'Current Plan' : 'Use Free'}
                </button>
              </div>
            )
          })}
        </div>

        {/* Add-ons */}
        <div className="card" style={{ marginBottom:20 }}>
          <div className="card-title" style={{ marginBottom:16 }}>Add-ons</div>
          <div className="grid grid-3">
            {[
              { name:'Extra Contacts', desc:'+5,000 contacts on your database', price:'₹0 self-hosted', active:false },
              { name:'Extra Messages', desc:'+25,000 mock/local messages', price:'₹0 self-hosted', active:false },
              { name:'Additional Agent', desc:'+1 agent seat', price:'₹0 self-hosted', active:true },
            ].map((a,i)=>(
              <div key={i} style={{ background:'var(--panel-2)',borderRadius:'var(--radius)',padding:'14px 16px',display:'flex',flexDirection:'column',gap:8 }}>
                <div style={{ fontWeight:600,fontSize:13 }}>{a.name}</div>
                <div style={{ fontSize:12,color:'var(--muted)' }}>{a.desc}</div>
                <div style={{ fontWeight:700,fontSize:14,color:'var(--accent-2)' }}>{a.price}</div>
                <button className={`btn btn-sm ${a.active?'btn-danger':'btn-secondary'}`}>
                  {a.active ? 'Remove' : 'Add On'}
                </button>
              </div>
            ))}
          </div>
        </div>

        {/* Billing History */}
        <div className="card">
          <div className="card-title" style={{ marginBottom:16 }}>Billing History</div>
          <table>
            <thead><tr><th>Date</th><th>Description</th><th>Amount</th><th>Status</th><th>Invoice</th></tr></thead>
            <tbody>
              {[
                {date:'Apr 27',desc:'Free Forever Plan - April 2026',amount:'₹0',status:'Included'},
                {date:'Mar 27',desc:'Free Forever Plan - March 2026',amount:'₹0',status:'Included'},
                {date:'Feb 27',desc:'Free Forever Plan - February 2026',amount:'₹0',status:'Included'},
              ].map((b,i)=>(
                <tr key={i}>
                  <td style={{ fontSize:12,color:'var(--muted)' }}>{b.date}</td>
                  <td style={{ fontSize:13 }}>{b.desc}</td>
                  <td style={{ fontWeight:700 }}>{b.amount}</td>
                  <td><span className="badge green">{b.status}</span></td>
                  <td><button className="btn btn-ghost btn-xs">Download PDF</button></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </Layout>
  )
}
