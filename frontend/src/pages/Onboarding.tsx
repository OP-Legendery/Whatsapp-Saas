import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Check, ChevronRight, Phone, MessageSquare, GitBranch, Users, Zap } from 'lucide-react'
import { setApiKey } from '../api/client'

const STEPS = [
  { id:'profile', title:'Business Profile', icon:'🏢', desc:'Tell us about your business' },
  { id:'whatsapp', title:'Connect WhatsApp', icon:'📱', desc:'Link your WhatsApp Business account' },
  { id:'first-flow', title:'First Flow', icon:'🤖', desc:'Create your welcome automation' },
  { id:'import', title:'Import Contacts', icon:'👥', desc:'Bring in your existing contacts' },
  { id:'launch', title:'Go Live!', icon:'🚀', desc:'Test and activate your bot' },
]

export default function OnboardingPage() {
  const [step, setStep] = useState(0)
  const [completed, setCompleted] = useState<number[]>([])
  const navigate = useNavigate()

  function next() {
    setCompleted(c => [...c, step])
    if (step < STEPS.length - 1) setStep(s => s+1)
    else { navigate('/dashboard') }
  }

  const pct = Math.round((completed.length / STEPS.length) * 100)

  const stepContent = [
    // Step 0 — Profile
    <div className="col" key="profile">
      <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Business Name *</label><input type="text" placeholder="e.g. Sharma Electronics"/></div>
      <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Business Category</label>
        <select><option>E-commerce</option><option>Healthcare</option><option>Education</option><option>Real Estate</option><option>Finance</option><option>Restaurant</option><option>Other</option></select></div>
      <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Website (optional)</label><input type="url" placeholder="https://yoursite.com"/></div>
      <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Timezone</label>
        <select><option>Asia/Kolkata (IST +5:30)</option><option>UTC</option></select></div>
    </div>,

    // Step 1 — WhatsApp
    <div className="col" key="wa">
      <div className="alert info">You'll need a Facebook Business account and a phone number not already registered on WhatsApp personal.</div>
      <div style={{ display:'flex',flexDirection:'column',gap:12 }}>
        {[
          { n:1, title:'Create a Facebook Business Account', link:'business.facebook.com', done:true },
          { n:2, title:'Get a WABA (WhatsApp Business Account)', link:'business.facebook.com/wa', done:true },
          { n:3, title:'Verify your phone number with Meta', link:'', done:false },
          { n:4, title:'Paste your Access Token below', link:'', done:false },
        ].map(item=>(
          <div key={item.n} style={{ display:'flex',alignItems:'center',gap:12,padding:'12px 14px',background:'var(--panel-2)',borderRadius:'var(--radius)',border:`1px solid ${item.done?'rgba(16,185,129,0.3)':'var(--border)'}` }}>
            <div style={{ width:28,height:28,borderRadius:'50%',background:item.done?'var(--accent-2)':'var(--panel)',border:item.done?'none':'1px solid var(--border)',display:'flex',alignItems:'center',justifyContent:'center',flexShrink:0 }}>
              {item.done ? <Check size={14} color="white"/> : <span style={{ fontSize:12,fontWeight:700,color:'var(--muted)' }}>{item.n}</span>}
            </div>
            <div style={{ flex:1 }}>
              <div style={{ fontSize:13,fontWeight:500 }}>{item.title}</div>
              {item.link && <a href={`https://${item.link}`} style={{ fontSize:11,color:'var(--accent)' }}>{item.link} ↗</a>}
            </div>
          </div>
        ))}
      </div>
      <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>WhatsApp Access Token *</label><input type="password" placeholder="EAAx..."/></div>
      <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Phone Number ID</label><input type="text" placeholder="123456789012345"/></div>
    </div>,

    // Step 2 — First Flow
    <div key="flow">
      <div style={{ fontSize:13,color:'var(--text-secondary)',marginBottom:16,lineHeight:1.6 }}>We've pre-built a welcome flow for you. Customize the messages below:</div>
      <div className="col">
        {[
          { label:'Trigger', val:"User sends 'Hi' or 'Hello'", readonly:true },
          { label:'Message 1 — Greeting', val:"Hello {{name}}! 👋 Welcome to our WhatsApp. How can I help you today?\n\n1️⃣ Browse products\n2️⃣ Book appointment\n3️⃣ Talk to us", readonly:false },
          { label:'Message 2 — Follow-up (after 2 min of no reply)', val:"Still there? Let me know if you need help! 😊", readonly:false },
        ].map((f,i)=>(
          <div key={i}>
            <label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>{f.label}</label>
            <textarea defaultValue={f.val} readOnly={f.readonly} rows={f.val.split('\n').length+1} style={{ opacity:f.readonly?0.6:1 }}/>
          </div>
        ))}
      </div>
    </div>,

    // Step 3 — Import
    <div key="import">
      <div className="col">
        <div style={{ border:'2px dashed var(--border-bright)',borderRadius:'var(--radius-lg)',padding:32,textAlign:'center',cursor:'pointer',marginBottom:8 }}
          onMouseOver={e=>(e.currentTarget.style.borderColor='var(--accent)')}
          onMouseOut={e=>(e.currentTarget.style.borderColor='var(--border-bright)')}>
          <div style={{ fontSize:40,marginBottom:12 }}>📊</div>
          <div style={{ fontWeight:600,marginBottom:4 }}>Upload CSV file</div>
          <div style={{ fontSize:12,color:'var(--muted)' }}>Columns: name, phone (required), email, city</div>
        </div>
        <button className="btn btn-secondary btn-sm" style={{ alignSelf:'center' }}>📥 Download Template CSV</button>
        <div style={{ textAlign:'center',fontSize:13,color:'var(--muted)' }}>— or —</div>
        <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Add contacts manually (one per line)</label>
          <textarea placeholder="+91 98765 43210, Priya Sharma&#10;+91 87654 32109, Rahul Mehta" rows={4}/></div>
      </div>
    </div>,

    // Step 4 — Launch
    <div key="launch">
      <div style={{ textAlign:'center',padding:'20px 0' }}>
        <div style={{ fontSize:64,marginBottom:16 }}>🎉</div>
        <div style={{ fontSize:22,fontWeight:800,marginBottom:8 }}>You're all set!</div>
        <div style={{ fontSize:14,color:'var(--text-secondary)',maxWidth:360,margin:'0 auto',lineHeight:1.6,marginBottom:24 }}>
          Your WhatsApp bot is configured and ready to go. Test it by sending a message to your number, then go live!
        </div>
        <div className="grid grid-2" style={{ maxWidth:400,margin:'0 auto',gap:12,marginBottom:24 }}>
          {[
            { icon:'🤖', label:'Welcome Flow', status:'Ready' },
            { icon:'📱', label:'WhatsApp Connected', status:'Ready' },
            { icon:'👥', label:'Contacts Imported', status:'Ready' },
            { icon:'📊', label:'Analytics', status:'Active' },
          ].map((c,i)=>(
            <div key={i} style={{ background:'var(--accent-2-dim)',border:'1px solid rgba(16,185,129,0.25)',borderRadius:'var(--radius)',padding:'12px 14px',display:'flex',alignItems:'center',gap:10 }}>
              <span style={{ fontSize:20 }}>{c.icon}</span>
              <div style={{ textAlign:'left' }}>
                <div style={{ fontWeight:600,fontSize:12 }}>{c.label}</div>
                <div style={{ fontSize:11,color:'var(--accent-2)' }}>✓ {c.status}</div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>,
  ]

  return (
    <div style={{ minHeight:'100vh',background:'var(--bg)',display:'flex',alignItems:'center',justifyContent:'center',padding:24 }}>
      <div style={{ width:'100%',maxWidth:680 }}>
        {/* Logo */}
        <div style={{ display:'flex',alignItems:'center',gap:10,marginBottom:32,justifyContent:'center' }}>
          <div style={{ width:40,height:40,borderRadius:10,background:'linear-gradient(135deg,var(--accent),var(--purple))',display:'flex',alignItems:'center',justifyContent:'center',fontSize:22 }}>🤖</div>
          <span style={{ fontWeight:800,fontSize:22,letterSpacing:-0.5 }}>BotSphere AI</span>
        </div>

        {/* Progress */}
        <div style={{ marginBottom:32 }}>
          <div style={{ display:'flex',justifyContent:'space-between',fontSize:12,color:'var(--muted)',marginBottom:8 }}>
            <span>Setup Progress</span><span style={{ fontWeight:700,color:'var(--accent)' }}>{pct}% complete</span>
          </div>
          <div className="progress" style={{ height:8 }}>
            <div className="progress-bar blue" style={{ width:`${pct}%`,transition:'width 0.4s ease' }}/>
          </div>
        </div>

        {/* Step Indicators */}
        <div style={{ display:'flex',gap:0,marginBottom:32 }}>
          {STEPS.map((s,i)=>(
            <div key={s.id} style={{ flex:1,display:'flex',flexDirection:'column',alignItems:'center',gap:6,position:'relative' }}>
              {i < STEPS.length-1 && <div style={{ position:'absolute',top:16,left:'50%',width:'100%',height:2,background:completed.includes(i)?'var(--accent)':'var(--border)',transition:'background 0.3s' }}/>}
              <div style={{ width:34,height:34,borderRadius:'50%',background:completed.includes(i)?'var(--accent)':i===step?'var(--accent-dim)':'var(--panel)',border:`2px solid ${completed.includes(i)?'var(--accent)':i===step?'var(--accent)':'var(--border)'}`,display:'flex',alignItems:'center',justifyContent:'center',zIndex:1,transition:'all 0.3s' }}>
                {completed.includes(i) ? <Check size={16} color="white"/> : <span style={{ fontSize:16 }}>{s.icon}</span>}
              </div>
              <div style={{ fontSize:10,fontWeight:i===step?700:500,color:i===step?'var(--text)':'var(--muted)',textAlign:'center' }}>{s.title}</div>
            </div>
          ))}
        </div>

        {/* Card */}
        <div className="card" style={{ padding:28 }}>
          <div style={{ marginBottom:24 }}>
            <h2 style={{ display:'flex',alignItems:'center',gap:10 }}>
              <span style={{ fontSize:28 }}>{STEPS[step].icon}</span>
              {STEPS[step].title}
            </h2>
            <p style={{ color:'var(--muted)',fontSize:14,margin:0 }}>{STEPS[step].desc}</p>
          </div>

          {stepContent[step]}

          <div style={{ display:'flex',justifyContent:'space-between',alignItems:'center',marginTop:24 }}>
            <button className="btn btn-ghost btn-sm" onClick={()=>step>0&&setStep(s=>s-1)} disabled={step===0}>← Back</button>
            <button className="btn" onClick={next}>
              {step < STEPS.length-1 ? (<>Continue <ChevronRight size={16}/></>) : '🚀 Launch My Bot'}
            </button>
          </div>
        </div>

        <div style={{ textAlign:'center',marginTop:16 }}>
          <button className="btn btn-ghost btn-sm" style={{ color:'var(--muted)' }} onClick={()=>navigate('/dashboard')}>
            Skip setup and explore dashboard →
          </button>
        </div>
      </div>
    </div>
  )
}
