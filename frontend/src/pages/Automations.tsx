import { useState } from 'react'
import Layout from '../components/Layout'
import { Workflow, Plus, Play, Pause, Trash2, ChevronDown, Zap, Clock, Users, MessageSquare, Mail, Star, GitBranch, ToggleLeft, ToggleRight, X } from 'lucide-react'

type AutoStep = { type: 'trigger'|'condition'|'action'; label: string; config: string; icon: string }
type Automation = {
  id: number; name: string; active: boolean;
  runs: number; lastRun: string; steps: AutoStep[];
}

const TRIGGER_OPTIONS = [
  { icon:'👤', label:'New contact added',       value:'new_contact' },
  { icon:'💬', label:'Message received',         value:'msg_received' },
  { icon:'🏷️', label:'Label applied',            value:'label_applied' },
  { icon:'📅', label:'Booking made',             value:'booking_made' },
  { icon:'💳', label:'Payment received',         value:'payment_received' },
  { icon:'⏰', label:'Time delay elapsed',       value:'time_delay' },
  { icon:'🔗', label:'Link clicked',             value:'link_clicked' },
  { icon:'📝', label:'Form submitted',           value:'form_submitted' },
  { icon:'😤', label:'Negative sentiment',       value:'neg_sentiment' },
  { icon:'🎯', label:'Lead score threshold',     value:'lead_score' },
]
const ACTION_OPTIONS = [
  { icon:'📤', label:'Send WhatsApp message',   value:'send_wa' },
  { icon:'🏷️', label:'Add label to contact',    value:'add_label' },
  { icon:'👤', label:'Assign to agent',         value:'assign_agent' },
  { icon:'📊', label:'Update lead score',       value:'update_score' },
  { icon:'📣', label:'Add to campaign',         value:'add_campaign' },
  { icon:'📧', label:'Send email notification', value:'send_email' },
  { icon:'🔗', label:'Trigger webhook',         value:'webhook' },
  { icon:'💬', label:'Create CRM note',         value:'crm_note' },
  { icon:'⏭️', label:'Move pipeline stage',     value:'pipeline_move' },
  { icon:'🤖', label:'AI auto-reply',           value:'ai_reply' },
]
const COND_OPTIONS = [
  { icon:'🌍', label:'Contact language is…',    value:'lang' },
  { icon:'📊', label:'Lead score above…',       value:'score_above' },
  { icon:'🏷️', label:'Has label…',              value:'has_label' },
  { icon:'💬', label:'Message contains…',       value:'msg_contains' },
  { icon:'⏰', label:'Time of day is…',         value:'time_of_day' },
  { icon:'🔢', label:'Conversation count…',     value:'conv_count' },
]

const DEMO_AUTOMATIONS: Automation[] = [
  {
    id:1, name:'New Contact Welcome Flow', active:true, runs:1243, lastRun:'2m ago',
    steps:[
      {type:'trigger', icon:'👤', label:'New contact added', config:'Any contact source'},
      {type:'action',  icon:'📤', label:'Send WhatsApp message', config:'Welcome template: "Hi {{name}}, welcome to…"'},
      {type:'action',  icon:'⏰', label:'Wait', config:'24 hours'},
      {type:'action',  icon:'📤', label:'Send WhatsApp message', config:'Follow-up: "Did you get a chance to check…"'},
    ]
  },
  {
    id:2, name:'Hot Lead Alert', active:true, runs:87, lastRun:'15m ago',
    steps:[
      {type:'trigger',   icon:'🎯', label:'Lead score threshold', config:'Score ≥ 80'},
      {type:'condition', icon:'🏷️', label:'Has label', config:'NOT "Contacted Today"'},
      {type:'action',    icon:'👤', label:'Assign to agent', config:'Round-robin senior agents'},
      {type:'action',    icon:'💬', label:'Create CRM note', config:'Auto: "Hot lead flagged by AI"'},
    ]
  },
  {
    id:3, name:'Negative Sentiment Escalation', active:true, runs:34, lastRun:'1h ago',
    steps:[
      {type:'trigger',   icon:'😤', label:'Negative sentiment', config:'Score < -0.5'},
      {type:'action',    icon:'👤', label:'Assign to agent', config:'Senior support team'},
      {type:'action',    icon:'🏷️', label:'Add label', config:'"Urgent" + "Unhappy Customer"'},
      {type:'action',    icon:'📧', label:'Send email notification', config:'Manager alert email'},
    ]
  },
  {
    id:4, name:'Re-Engagement Campaign', active:false, runs:512, lastRun:'3d ago',
    steps:[
      {type:'trigger',   icon:'⏰', label:'Time delay elapsed', config:'Contact silent for 14 days'},
      {type:'condition', icon:'📊', label:'Lead score above', config:'Score ≥ 40 (warm leads only)'},
      {type:'action',    icon:'📤', label:'Send WhatsApp message', config:'Win-back template'},
      {type:'action',    icon:'📊', label:'Update lead score', config:'-10 points'},
    ]
  },
]

export default function Automations() {
  const [automations, setAutomations] = useState(DEMO_AUTOMATIONS)
  const [creating, setCreating] = useState(false)
  const [expanded, setExpanded] = useState<number|null>(1)
  const [newName, setNewName] = useState('')
  const [newSteps, setNewSteps] = useState<AutoStep[]>([
    {type:'trigger', icon:'👤', label:'New contact added', config:'Any source'}
  ])
  const [addingStep, setAddingStep] = useState<'trigger'|'condition'|'action'|null>(null)

  function toggle(id: number) {
    setAutomations(a=>a.map(x=>x.id===id?{...x,active:!x.active}:x))
  }
  function del(id: number) {
    setAutomations(a=>a.filter(x=>x.id!==id))
  }

  function addStep(type: 'trigger'|'condition'|'action', option: typeof TRIGGER_OPTIONS[0]) {
    setNewSteps(s=>[...s,{type,icon:option.icon,label:option.label,config:'(configure…)'}])
    setAddingStep(null)
  }

  function saveAutomation() {
    if (!newName.trim()) return
    const auto: Automation = {
      id: Date.now(), name: newName, active: false, runs: 0, lastRun:'Never', steps: newSteps
    }
    setAutomations(a=>[auto,...a])
    setCreating(false); setNewName(''); setNewSteps([])
  }

  return (
    <Layout>
      <div style={{display:'flex',justifyContent:'space-between',alignItems:'center',marginBottom:20}}>
        <div>
          <h1 style={{margin:0,display:'flex',alignItems:'center',gap:10}}>
            <Workflow size={22} style={{color:'var(--accent)'}}/>Automations
          </h1>
          <div style={{color:'var(--text-2)',fontSize:12,marginTop:2}}>Build trigger → condition → action rules that run 24/7</div>
        </div>
        <button className="btn" onClick={()=>setCreating(true)}><Plus size={14}/>New Automation</button>
      </div>

      {/* Stats row */}
      <div className="grid grid-4" style={{marginBottom:20}}>
        {[
          {label:'Active Automations', value:automations.filter(a=>a.active).length, color:'var(--green)',  icon:'⚡'},
          {label:'Total Runs (30d)',   value:'1,876',  color:'var(--accent)', icon:'▶️'},
          {label:'Contacts Touched',  value:'3,412',  color:'var(--amber)',  icon:'👥'},
          {label:'Time Saved (est.)', value:'94 hrs',  color:'var(--accent-3)',icon:'⏱️'},
        ].map(s=>(
          <div key={s.label} className="stat-card" style={{borderBottom:`3px solid ${s.color}`}}>
            <div style={{fontSize:22}}>{s.icon}</div>
            <div style={{fontSize:22,fontWeight:800,color:s.color,margin:'6px 0'}}>{s.value}</div>
            <div style={{fontSize:12,color:'var(--text-2)'}}>{s.label}</div>
          </div>
        ))}
      </div>

      {/* Automation list */}
      {automations.map(auto=>(
        <div key={auto.id} style={{
          background:'var(--panel)', border:`1px solid ${auto.active?'rgba(34,197,94,0.3)':'var(--border-2)'}`,
          borderRadius:'var(--radius-lg)', marginBottom:12, overflow:'hidden',
          transition:'border-color 0.2s',
        }}>
          {/* Header */}
          <div style={{padding:'14px 20px',display:'flex',alignItems:'center',gap:12,cursor:'pointer'}}
               onClick={()=>setExpanded(e=>e===auto.id?null:auto.id)}>
            {/* Toggle */}
            <button
              onClick={e=>{e.stopPropagation();toggle(auto.id)}}
              style={{background:'none',border:'none',padding:0,flexShrink:0,color:auto.active?'var(--green)':'var(--muted)'}}
            >
              {auto.active?<ToggleRight size={24}/>:<ToggleLeft size={24}/>}
            </button>

            <Workflow size={16} style={{color:auto.active?'var(--green)':'var(--muted)',flexShrink:0}}/>

            <div style={{flex:1}}>
              <div style={{fontWeight:700,fontSize:14}}>{auto.name}</div>
              <div style={{fontSize:11,color:'var(--text-2)',marginTop:2}}>
                {auto.steps.length} steps · {auto.runs.toLocaleString()} runs · Last: {auto.lastRun}
              </div>
            </div>

            <span className={`badge ${auto.active?'ok':'pending'}`}>{auto.active?'Active':'Paused'}</span>

            <div style={{display:'flex',gap:6,alignItems:'center'}}>
              <button
                className="btn btn-ghost btn-icon btn-sm"
                onClick={e=>{e.stopPropagation();del(auto.id)}}
                style={{color:'var(--red)'}}
              ><Trash2 size={13}/></button>
              <ChevronDown size={16} style={{color:'var(--muted)',transform:expanded===auto.id?'rotate(180deg)':'none',transition:'transform 0.2s'}}/>
            </div>
          </div>

          {/* Expanded steps */}
          {expanded===auto.id&&(
            <div style={{padding:'0 20px 20px',borderTop:'1px solid var(--border-2)'}}>
              <div style={{paddingTop:16}}>
                {auto.steps.map((step,i)=>(
                  <div key={i}>
                    <div style={{
                      display:'flex',alignItems:'center',gap:12,
                      background:'var(--glass)', border:`1px solid ${step.type==='trigger'?'rgba(99,102,241,0.4)':step.type==='condition'?'rgba(245,158,11,0.4)':'rgba(34,197,94,0.4)'}`,
                      borderRadius:'var(--radius)', padding:'10px 14px',
                    }}>
                      <span style={{fontSize:18}}>{step.icon}</span>
                      <div style={{flex:1}}>
                        <div style={{fontSize:11,fontWeight:700,color:step.type==='trigger'?'#a5b4fc':step.type==='condition'?'var(--amber)':'var(--green)',letterSpacing:'0.5px',textTransform:'uppercase'}}>{step.type}</div>
                        <div style={{fontWeight:600,fontSize:13}}>{step.label}</div>
                        <div style={{fontSize:11,color:'var(--text-2)',marginTop:2}}>{step.config}</div>
                      </div>
                    </div>
                    {i<auto.steps.length-1&&(
                      <div style={{width:2,height:18,background:'linear-gradient(180deg,var(--accent),var(--accent-2))',margin:'0 auto'}}/>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      ))}

      {/* Create modal */}
      {creating&&(
        <div className="modal-overlay" onClick={()=>setCreating(false)}>
          <div className="modal" style={{maxWidth:680}} onClick={e=>e.stopPropagation()}>
            <div className="modal-header">
              <h2 style={{margin:0}}>✨ New Automation</h2>
              <button className="modal-close" onClick={()=>setCreating(false)}><X size={16}/></button>
            </div>

            <div style={{marginBottom:16}}>
              <label>Automation Name</label>
              <input value={newName} onChange={e=>setNewName(e.target.value)} placeholder="e.g. New Lead Welcome Sequence"/>
            </div>

            <div style={{marginBottom:12,fontWeight:600,fontSize:13}}>Steps</div>
            {newSteps.map((step,i)=>(
              <div key={i} style={{marginBottom:6}}>
                <div style={{
                  display:'flex',alignItems:'center',gap:10,
                  background:'var(--glass)',border:'1px solid var(--border-2)',
                  borderRadius:'var(--radius)',padding:'10px 14px',
                }}>
                  <span>{step.icon}</span>
                  <div style={{flex:1}}>
                    <span className={`badge ${step.type==='trigger'?'info':step.type==='condition'?'pending':'ok'}`} style={{marginRight:8}}>{step.type}</span>
                    <span style={{fontWeight:600,fontSize:13}}>{step.label}</span>
                  </div>
                  <button onClick={()=>setNewSteps(s=>s.filter((_,j)=>j!==i))} className="btn btn-ghost btn-icon btn-sm" style={{color:'var(--red)'}}><X size={12}/></button>
                </div>
                {i<newSteps.length-1&&<div style={{width:2,height:14,background:'var(--border-2)',margin:'4px auto'}}/>}
              </div>
            ))}

            {/* Add step picker */}
            {addingStep?(
              <div style={{background:'var(--glass)',border:'1px solid var(--border-2)',borderRadius:'var(--radius)',padding:12,marginTop:8}}>
                <div style={{fontWeight:600,fontSize:12,marginBottom:8}}>Choose {addingStep}:</div>
                <div style={{display:'flex',flexWrap:'wrap',gap:6}}>
                  {(addingStep==='trigger'?TRIGGER_OPTIONS:addingStep==='condition'?COND_OPTIONS:ACTION_OPTIONS).map(o=>(
                    <button
                      key={o.value}
                      onClick={()=>addStep(addingStep,o)}
                      style={{background:'var(--panel)',border:'1px solid var(--border-2)',borderRadius:'var(--radius-sm)',padding:'6px 12px',fontSize:12,cursor:'pointer',display:'flex',alignItems:'center',gap:6,color:'var(--text)',transition:'all 0.15s'}}
                      onMouseEnter={e=>{e.currentTarget.style.borderColor='var(--accent)';e.currentTarget.style.color='#a5b4fc'}}
                      onMouseLeave={e=>{e.currentTarget.style.borderColor='var(--border-2)';e.currentTarget.style.color='var(--text)'}}
                    >
                      {o.icon} {o.label}
                    </button>
                  ))}
                </div>
              </div>
            ):(
              <div style={{display:'flex',gap:8,marginTop:8}}>
                <button className="btn btn-ghost btn-sm" onClick={()=>setAddingStep('trigger')}><Zap size={12}/>+ Trigger</button>
                <button className="btn btn-ghost btn-sm" onClick={()=>setAddingStep('condition')}><GitBranch size={12}/>+ Condition</button>
                <button className="btn btn-ghost btn-sm" onClick={()=>setAddingStep('action')}><Play size={12}/>+ Action</button>
              </div>
            )}

            <div style={{display:'flex',gap:10,marginTop:20,justifyContent:'flex-end'}}>
              <button className="btn btn-secondary" onClick={()=>setCreating(false)}>Cancel</button>
              <button className="btn" onClick={saveAutomation} disabled={!newName.trim()||newSteps.length===0}>
                <Workflow size={14}/>Create Automation
              </button>
            </div>
          </div>
        </div>
      )}
    </Layout>
  )
}
