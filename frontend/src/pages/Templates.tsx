import { useState } from 'react'
import Layout from '../components/Layout'
import { Plus, Send, Clock, CheckCircle, XCircle, Search, Eye, Copy, Trash2, Bot } from 'lucide-react'
import api from '../api/client'

const TEMPLATES = [
  { id:'t1', name:'welcome_message', category:'UTILITY', status:'APPROVED', body:'Hi {{1}}! Welcome to {{2}}. We\'re excited to have you 🎉', vars:2, sent:4821 },
  { id:'t2', name:'order_confirmation', category:'TRANSACTIONAL', status:'APPROVED', body:'Your order #{{1}} has been confirmed! Expected delivery: {{2}}. Track at {{3}}.', vars:3, sent:2103 },
  { id:'t3', name:'appointment_reminder', category:'UTILITY', status:'APPROVED', body:'Reminder: Your appointment with {{1}} is scheduled for {{2}} at {{3}}. Reply CONFIRM or CANCEL.', vars:3, sent:1847 },
  { id:'t4', name:'flash_sale', category:'MARKETING', status:'PENDING', body:'🔥 FLASH SALE! {{1}}% off everything today only. Shop now: {{2}}', vars:2, sent:0 },
  { id:'t5', name:'payment_received', category:'TRANSACTIONAL', status:'APPROVED', body:'Payment of ₹{{1}} received for {{2}}. Receipt #{{3}}. Thank you! 🙏', vars:3, sent:3204 },
  { id:'t6', name:'product_launch', category:'MARKETING', status:'REJECTED', body:'Introducing {{1}} — the new way to {{2}}. Be the first to try it: {{3}}', vars:3, sent:0 },
]

function statusBadge(s: string) {
  if(s==='APPROVED') return <span className="badge green"><CheckCircle size={10}/>Approved</span>
  if(s==='PENDING')  return <span className="badge yellow"><Clock size={10}/>Pending</span>
  return <span className="badge red"><XCircle size={10}/>Rejected</span>
}

function catColor(c: string) {
  if(c==='MARKETING') return 'purple'
  if(c==='TRANSACTIONAL') return 'blue'
  return 'gray'
}

export default function TemplatesPage() {
  const [templates, setTemplates] = useState(TEMPLATES)
  const [search, setSearch] = useState('')
  const [showCreate, setShowCreate] = useState(false)
  const [showBroadcast, setShowBroadcast] = useState<any>(null)
  const [showPreview, setShowPreview] = useState<any>(null)
  const [aiGen, setAiGen] = useState(false)
  const [aiLoading, setAiLoading] = useState(false)
  const [aiPrompt, setAiPrompt] = useState('')
  const [form, setForm] = useState({ name:'', category:'UTILITY', body:'', header:'', footer:'' })
  const [varValues, setVarValues] = useState<Record<string,string>>({})

  const filtered = templates.filter(t => t.name.includes(search.toLowerCase()))

  function previewBody(body: string, vars: Record<string,string>) {
    return body.replace(/\{\{(\d+)\}\}/g, (_, n) => vars[n] || `[var${n}]`)
  }

  async function generateWithAI() {
    if (!aiPrompt.trim()) return
    setAiLoading(true)
    await new Promise(r => setTimeout(r, 1200))
    const generated = `Hi {{1}}! We have an exciting update about ${aiPrompt}. 🚀 Click here to learn more: {{2}}. Reply STOP to opt out.`
    setForm(f => ({ ...f, body: generated, name: aiPrompt.toLowerCase().replace(/\s+/g,'_').substring(0,30) }))
    setAiLoading(false)
    setAiGen(false)
  }

  const varCount = (body: string) => [...body.matchAll(/\{\{(\d+)\}\}/g)].map(m=>m[1]).filter((v,i,a)=>a.indexOf(v)===i).length

  return (
    <Layout>
      <div className="page-header">
        <div>
          <h1 className="page-title">Templates & Broadcast</h1>
          <p className="page-subtitle">Meta-approved message templates + one-click broadcast</p>
        </div>
        <div className="row">
          <button className="btn btn-secondary btn-sm" onClick={()=>setAiGen(true)}><Bot size={13} color="var(--purple)"/> AI Generate</button>
          <button className="btn btn-sm" onClick={()=>setShowCreate(true)}><Plus size={14}/> New Template</button>
        </div>
      </div>

      <div className="content">
        <div className="grid grid-4" style={{ marginBottom:20 }}>
          {[
            { label:'Total Templates', value: templates.length, color:'blue' },
            { label:'Approved', value: templates.filter(t=>t.status==='APPROVED').length, color:'green' },
            { label:'Pending Review', value: templates.filter(t=>t.status==='PENDING').length, color:'orange' },
            { label:'Total Sent', value: templates.reduce((a,t)=>a+t.sent,0).toLocaleString(), color:'purple' },
          ].map((s,i) => (
            <div key={i} className={`stat-card ${s.color}`}>
              <div className="stat-value">{s.value}</div>
              <div className="stat-label">{s.label}</div>
            </div>
          ))}
        </div>

        <div style={{ position:'relative',width:280,marginBottom:16 }}>
          <Search size={14} style={{ position:'absolute',left:9,top:'50%',transform:'translateY(-50%)',color:'var(--muted)' }}/>
          <input type="search" placeholder="Search templates..." value={search} onChange={e=>setSearch(e.target.value)} style={{ paddingLeft:30 }}/>
        </div>

        <div className="col">
          {filtered.map(t => (
            <div key={t.id} className="card">
              <div className="row-between" style={{ marginBottom:12 }}>
                <div>
                  <div style={{ display:'flex',alignItems:'center',gap:8,marginBottom:4 }}>
                    <code style={{ fontSize:13 }}>{t.name}</code>
                    <span className={`badge ${catColor(t.category)}`}>{t.category}</span>
                    {statusBadge(t.status)}
                  </div>
                  <div style={{ fontSize:12,color:'var(--muted)' }}>{t.vars} variable{t.vars!==1?'s':''} · {t.sent.toLocaleString()} sent</div>
                </div>
                <div className="row">
                  <button className="btn btn-secondary btn-sm" onClick={()=>setShowPreview(t)}><Eye size={13}/> Preview</button>
                  <button className="btn btn-secondary btn-sm" onClick={()=>navigator.clipboard?.writeText(t.body)}><Copy size={13}/></button>
                  {t.status === 'APPROVED' && (
                    <button className="btn btn-sm" onClick={()=>setShowBroadcast(t)}><Send size={13}/> Broadcast</button>
                  )}
                  <button className="btn btn-danger btn-sm"><Trash2 size={13}/></button>
                </div>
              </div>
              <div style={{ fontSize:13,color:'var(--text-secondary)',background:'var(--panel-2)',padding:'10px 14px',borderRadius:'var(--radius)',fontStyle:'italic' }}>
                "{t.body}"
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Create Template */}
      {showCreate && (
        <div className="modal-backdrop" onClick={()=>setShowCreate(false)}>
          <div className="modal modal-lg" onClick={e=>e.stopPropagation()}>
            <div className="modal-header">
              <h3 className="modal-title">New Template</h3>
              <button className="btn btn-ghost btn-icon" onClick={()=>setShowCreate(false)}>✕</button>
            </div>
            <div className="grid grid-2" style={{ marginBottom:12 }}>
              <div>
                <label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Template Name *</label>
                <input type="text" placeholder="snake_case_name" value={form.name} onChange={e=>setForm(f=>({...f,name:e.target.value.replace(/\s/g,'_').toLowerCase()}))}/>
              </div>
              <div>
                <label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Category *</label>
                <select value={form.category} onChange={e=>setForm(f=>({...f,category:e.target.value}))}>
                  <option>UTILITY</option><option>MARKETING</option><option>TRANSACTIONAL</option>
                </select>
              </div>
            </div>
            <div style={{ marginBottom:12 }}>
              <label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Header (optional)</label>
              <input type="text" placeholder="Bold header text" value={form.header} onChange={e=>setForm(f=>({...f,header:e.target.value}))}/>
            </div>
            <div style={{ marginBottom:12 }}>
              <label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Body * <span style={{ color:'var(--muted)',fontWeight:400 }}>— use {'{{1}}'}, {'{{2}}'} for variables</span></label>
              <textarea rows={4} placeholder="Your message body..." value={form.body} onChange={e=>setForm(f=>({...f,body:e.target.value}))}/>
              {form.body && <div style={{ fontSize:11,color:'var(--muted)',marginTop:4 }}>{varCount(form.body)} variables detected</div>}
            </div>
            <div style={{ marginBottom:16 }}>
              <label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Footer (optional)</label>
              <input type="text" placeholder="e.g. Reply STOP to unsubscribe" value={form.footer} onChange={e=>setForm(f=>({...f,footer:e.target.value}))}/>
            </div>
            {form.body && (
              <div style={{ marginBottom:16 }}>
                <div style={{ fontSize:12,fontWeight:600,marginBottom:8 }}>Preview</div>
                <div style={{ background:'#075e54',borderRadius:'var(--radius-lg)',padding:16 }}>
                  <div style={{ background:'#dcf8c6',borderRadius:'0 12px 12px 12px',padding:'10px 14px',maxWidth:280,color:'#111',fontSize:13 }}>
                    {form.header && <div style={{ fontWeight:700,marginBottom:6 }}>{form.header}</div>}
                    <div>{previewBody(form.body, { '1':'John', '2':'BotSphere', '3':'example.com' })}</div>
                    {form.footer && <div style={{ fontSize:11,color:'#666',marginTop:6,borderTop:'1px solid #b2dea3',paddingTop:4 }}>{form.footer}</div>}
                  </div>
                </div>
              </div>
            )}
            <div className="modal-footer">
              <button className="btn btn-secondary" onClick={()=>setShowCreate(false)}>Cancel</button>
              <button className="btn" onClick={()=>setShowCreate(false)} disabled={!form.name||!form.body}>Submit to Meta</button>
            </div>
          </div>
        </div>
      )}

      {/* Preview */}
      {showPreview && (
        <div className="modal-backdrop" onClick={()=>setShowPreview(null)}>
          <div className="modal" onClick={e=>e.stopPropagation()}>
            <div className="modal-header">
              <h3 className="modal-title">Preview — {showPreview.name}</h3>
              <button className="btn btn-ghost btn-icon" onClick={()=>setShowPreview(null)}>✕</button>
            </div>
            <div style={{ marginBottom:16 }}>
              <div style={{ fontSize:12,color:'var(--muted)',marginBottom:8 }}>Fill sample variable values:</div>
              {Array.from({length:showPreview.vars}).map((_,i) => (
                <div key={i} style={{ display:'flex',alignItems:'center',gap:8,marginBottom:8 }}>
                  <code style={{ width:36,flexShrink:0 }}>{`{{${i+1}}}`}</code>
                  <input type="text" placeholder={`Value for var ${i+1}`} value={varValues[i+1]||''} onChange={e=>setVarValues(v=>({...v,[i+1]:e.target.value}))}/>
                </div>
              ))}
            </div>
            <div style={{ background:'#075e54',borderRadius:'var(--radius-lg)',padding:20 }}>
              <div style={{ background:'#dcf8c6',borderRadius:'0 12px 12px 12px',padding:'12px 16px',maxWidth:'85%',color:'#111',fontSize:14,lineHeight:1.5 }}>
                {previewBody(showPreview.body, varValues)}
              </div>
            </div>
            <div className="modal-footer">
              <button className="btn btn-secondary" onClick={()=>setShowPreview(null)}>Close</button>
              <button className="btn" onClick={()=>{setShowPreview(null);setShowBroadcast(showPreview)}}><Send size={13}/> Broadcast</button>
            </div>
          </div>
        </div>
      )}

      {/* Broadcast */}
      {showBroadcast && (
        <div className="modal-backdrop" onClick={()=>setShowBroadcast(null)}>
          <div className="modal" onClick={e=>e.stopPropagation()}>
            <div className="modal-header">
              <h3 className="modal-title">Schedule Broadcast — {showBroadcast.name}</h3>
              <button className="btn btn-ghost btn-icon" onClick={()=>setShowBroadcast(null)}>✕</button>
            </div>
            <div className="col">
              <div>
                <label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Target Audience</label>
                <select><option>All Contacts (4,219)</option><option>Hot Leads (284)</option><option>Customers (1,203)</option><option>Custom Segment</option></select>
              </div>
              <div>
                <label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Schedule</label>
                <select>
                  <option>Send Now</option><option>Schedule for Later</option>
                </select>
              </div>
              <div className="alert warning">
                ⚠️ You're about to send to ~4,219 contacts. This will consume {(4219*0.5).toFixed(0)} conversation credits.
              </div>
            </div>
            <div className="modal-footer">
              <button className="btn btn-secondary" onClick={()=>setShowBroadcast(null)}>Cancel</button>
              <button className="btn btn-success" onClick={()=>setShowBroadcast(null)}><Send size={13}/> Confirm Broadcast</button>
            </div>
          </div>
        </div>
      )}

      {/* AI Generate */}
      {aiGen && (
        <div className="modal-backdrop" onClick={()=>setAiGen(false)}>
          <div className="modal" onClick={e=>e.stopPropagation()}>
            <div className="modal-header">
              <h3 className="modal-title" style={{ display:'flex',alignItems:'center',gap:8 }}><Bot size={18} color="var(--purple)"/> AI Template Generator</h3>
              <button className="btn btn-ghost btn-icon" onClick={()=>setAiGen(false)}>✕</button>
            </div>
            <div style={{ marginBottom:16 }}>
              <label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>What's this template for?</label>
              <input type="text" placeholder="e.g. remind customers about abandoned cart, announce summer sale..." value={aiPrompt} onChange={e=>setAiPrompt(e.target.value)}/>
            </div>
            <div style={{ marginBottom:16 }}>
              <label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Category</label>
              <select><option>MARKETING</option><option>UTILITY</option><option>TRANSACTIONAL</option></select>
            </div>
            <div className="modal-footer">
              <button className="btn btn-secondary" onClick={()=>setAiGen(false)}>Cancel</button>
              <button className="btn btn-purple" onClick={generateWithAI} disabled={!aiPrompt||aiLoading}>
                {aiLoading ? <><span className="animate-spin" style={{ display:'inline-block' }}>⟳</span> Generating...</> : <><Bot size={13}/> Generate</>}
              </button>
            </div>
          </div>
        </div>
      )}
    </Layout>
  )
}

function previewBody(body: string, vars: Record<string,string>) {
  return body.replace(/\{\{(\d+)\}\}/g, (_, n) => vars[n] || `[var${n}]`)
}
