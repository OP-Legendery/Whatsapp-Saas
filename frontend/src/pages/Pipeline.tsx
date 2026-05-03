import { useState } from 'react'
import Layout from '../components/Layout'
import { Plus, MoreVertical, DollarSign, Calendar, User } from 'lucide-react'

const COLS = [
  { id:'new', label:'New Lead', color:'#3b82f6' },
  { id:'contacted', label:'Contacted', color:'#8b5cf6' },
  { id:'demo', label:'Demo Done', color:'#f59e0b' },
  { id:'proposal', label:'Proposal Sent', color:'#06b6d4' },
  { id:'won', label:'Won 🎉', color:'#10b981' },
  { id:'lost', label:'Lost', color:'#ef4444' },
]

const INIT_DEALS: Record<string,any[]> = {
  new: [
    { id:1, name:'Alpha Corp', amount:45000, contact:'Priya Sharma', due:'Apr 30' },
    { id:2, name:'Beta Retail', amount:12000, contact:'Rahul Mehta', due:'May 5' },
    { id:3, name:'Gamma Tech', amount:89000, contact:'Amit Patel', due:'May 12' },
  ],
  contacted: [
    { id:4, name:'Delta Media', amount:28000, contact:'Anita Singh', due:'Apr 28' },
    { id:5, name:'Epsilon Labs', amount:60000, contact:'Dev Kumar', due:'May 3' },
  ],
  demo: [
    { id:6, name:'Zeta Pharma', amount:120000, contact:'Meena Gupta', due:'Apr 27' },
  ],
  proposal: [
    { id:7, name:'Eta Logistics', amount:75000, contact:'Vikram Nair', due:'Apr 29' },
    { id:8, name:'Theta Foods', amount:35000, contact:'Sunita Joshi', due:'May 2' },
  ],
  won: [
    { id:9, name:'Iota Infra', amount:95000, contact:'Amit Patel', due:'Apr 25' },
    { id:10, name:'Kappa IT', amount:42000, contact:'Priya Sharma', due:'Apr 24' },
  ],
  lost: [
    { id:11, name:'Lambda Trade', amount:18000, contact:'Rahul Mehta', due:'Apr 20' },
  ],
}

function fmt(n: number) { return n >= 100000 ? `₹${(n/100000).toFixed(1)}L` : `₹${(n/1000).toFixed(0)}K` }

export default function Pipeline() {
  const [deals, setDeals] = useState(INIT_DEALS)
  const [showAdd, setShowAdd] = useState(false)
  const [dragging, setDragging] = useState<{id:number,from:string}|null>(null)
  const [dragOver, setDragOver] = useState<string|null>(null)
  const [form, setForm] = useState({ name:'',amount:'',contact:'',col:'new',due:'' })

  const totalPipeline = Object.values(deals).flat().reduce((a,d)=>a+d.amount,0)
  const wonDeals = deals.won?.reduce((a,d)=>a+d.amount,0) || 0

  function onDragStart(id: number, from: string) { setDragging({ id, from }) }
  function onDrop(to: string) {
    if (!dragging || dragging.from === to) { setDragging(null); setDragOver(null); return }
    const deal = deals[dragging.from].find(d => d.id === dragging.id)
    if (!deal) return
    setDeals(prev => ({
      ...prev,
      [dragging.from]: prev[dragging.from].filter(d => d.id !== dragging.id),
      [to]: [...(prev[to] || []), deal],
    }))
    setDragging(null); setDragOver(null)
  }
  function addDeal() {
    const newDeal = { id: Date.now(), name:form.name, amount:parseInt(form.amount)||0, contact:form.contact, due:form.due }
    setDeals(prev => ({ ...prev, [form.col]: [...(prev[form.col]||[]), newDeal] }))
    setShowAdd(false); setForm({ name:'',amount:'',contact:'',col:'new',due:'' })
  }

  return (
    <Layout>
      <div className="page-header">
        <div>
          <h1 className="page-title">Pipeline</h1>
          <p className="page-subtitle">Drag deals between stages to update status</p>
        </div>
        <div className="row">
          <div className="stat-card green" style={{ padding:'10px 16px',display:'inline-flex',flexDirection:'row',alignItems:'center',gap:8 }}>
            <DollarSign size={14} color="var(--accent-2)"/>
            <span style={{ fontSize:13,color:'var(--muted)' }}>Won:</span>
            <span style={{ fontWeight:700,fontSize:15,color:'var(--accent-2)' }}>{fmt(wonDeals)}</span>
          </div>
          <div className="stat-card blue" style={{ padding:'10px 16px',display:'inline-flex',flexDirection:'row',alignItems:'center',gap:8 }}>
            <span style={{ fontSize:13,color:'var(--muted)' }}>Pipeline:</span>
            <span style={{ fontWeight:700,fontSize:15,color:'var(--accent)' }}>{fmt(totalPipeline)}</span>
          </div>
          <button className="btn btn-sm" onClick={()=>setShowAdd(true)}><Plus size={14}/> Add Deal</button>
        </div>
      </div>

      <div className="content" style={{ paddingBottom:0 }}>
        <div style={{ overflowX:'auto', paddingBottom:24 }}>
          <div style={{ display:'flex',gap:14,minWidth:'max-content' }}>
            {COLS.map(col => {
              const colDeals = deals[col.id] || []
              const colTotal = colDeals.reduce((a,d)=>a+d.amount,0)
              return (
                <div key={col.id}
                  style={{ width:260,background:'var(--panel-2)',border:`1px solid ${dragOver===col.id?col.color:'var(--border)'}`,borderRadius:'var(--radius-lg)',display:'flex',flexDirection:'column',maxHeight:'calc(100vh - 200px)',transition:'border-color 0.15s' }}
                  onDragOver={e=>{e.preventDefault();setDragOver(col.id)}}
                  onDrop={()=>onDrop(col.id)}
                  onDragLeave={()=>setDragOver(null)}>
                  <div style={{ padding:'14px 16px',borderBottom:'1px solid var(--border)',flexShrink:0 }}>
                    <div style={{ display:'flex',alignItems:'center',justifyContent:'space-between',marginBottom:4 }}>
                      <div style={{ display:'flex',alignItems:'center',gap:8 }}>
                        <div style={{ width:8,height:8,borderRadius:2,background:col.color }}/>
                        <span style={{ fontWeight:700,fontSize:12,textTransform:'uppercase',letterSpacing:'0.5px' }}>{col.label}</span>
                      </div>
                      <span style={{ background:'var(--panel)',border:'1px solid var(--border)',color:'var(--muted)',fontSize:11,fontWeight:700,padding:'1px 7px',borderRadius:99 }}>{colDeals.length}</span>
                    </div>
                    <div style={{ fontSize:12,color:'var(--muted)' }}>{fmt(colTotal)}</div>
                  </div>
                  <div style={{ padding:12,display:'flex',flexDirection:'column',gap:10,flex:1,overflowY:'auto' }}>
                    {colDeals.map(deal => (
                      <div key={deal.id}
                        draggable
                        onDragStart={()=>onDragStart(deal.id,col.id)}
                        style={{ background:'var(--panel)',border:'1px solid var(--border)',borderRadius:'var(--radius)',padding:12,cursor:'grab',transition:'all 0.15s' }}
                        onMouseOver={e=>{(e.currentTarget as HTMLElement).style.borderColor=col.color;(e.currentTarget as HTMLElement).style.transform='translateY(-1px)'}}
                        onMouseOut={e=>{(e.currentTarget as HTMLElement).style.borderColor='var(--border)';(e.currentTarget as HTMLElement).style.transform=''}}>
                        <div style={{ fontWeight:600,fontSize:13,marginBottom:6 }}>{deal.name}</div>
                        <div style={{ fontSize:16,fontWeight:700,color:'var(--accent-2)',marginBottom:8 }}>{fmt(deal.amount)}</div>
                        <div style={{ display:'flex',alignItems:'center',gap:8,flexWrap:'wrap',fontSize:11,color:'var(--muted)' }}>
                          <div style={{ display:'flex',alignItems:'center',gap:4 }}><User size={11}/>{deal.contact}</div>
                          <div style={{ display:'flex',alignItems:'center',gap:4 }}><Calendar size={11}/>{deal.due}</div>
                        </div>
                      </div>
                    ))}
                    <button style={{ border:'1px dashed var(--border)',background:'transparent',borderRadius:'var(--radius)',padding:'8px',color:'var(--muted)',cursor:'pointer',fontSize:12,display:'flex',alignItems:'center',justifyContent:'center',gap:6 }}
                      onMouseOver={e=>(e.currentTarget.style.borderColor=col.color)}
                      onMouseOut={e=>(e.currentTarget.style.borderColor='var(--border)')}
                      onClick={()=>{setForm(f=>({...f,col:col.id}));setShowAdd(true)}}>
                      <Plus size={14}/> Add deal
                    </button>
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      </div>

      {showAdd && (
        <div className="modal-backdrop" onClick={()=>setShowAdd(false)}>
          <div className="modal" onClick={e=>e.stopPropagation()}>
            <div className="modal-header">
              <h3 className="modal-title">Add Deal</h3>
              <button className="btn btn-ghost btn-icon" onClick={()=>setShowAdd(false)}>✕</button>
            </div>
            <div className="col">
              <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Company / Deal Name *</label>
                <input type="text" placeholder="e.g. Acme Corp" value={form.name} onChange={e=>setForm(f=>({...f,name:e.target.value}))}/></div>
              <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Deal Value (₹)</label>
                <input type="number" placeholder="50000" value={form.amount} onChange={e=>setForm(f=>({...f,amount:e.target.value}))}/></div>
              <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Contact Person</label>
                <input type="text" placeholder="Name" value={form.contact} onChange={e=>setForm(f=>({...f,contact:e.target.value}))}/></div>
              <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Stage</label>
                <select value={form.col} onChange={e=>setForm(f=>({...f,col:e.target.value}))}>
                  {COLS.map(c=><option key={c.id} value={c.id}>{c.label}</option>)}
                </select></div>
              <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Due Date</label>
                <input type="date" value={form.due} onChange={e=>setForm(f=>({...f,due:e.target.value}))}/></div>
            </div>
            <div className="modal-footer">
              <button className="btn btn-secondary" onClick={()=>setShowAdd(false)}>Cancel</button>
              <button className="btn" onClick={addDeal} disabled={!form.name}>Add Deal</button>
            </div>
          </div>
        </div>
      )}
    </Layout>
  )
}
