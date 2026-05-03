import { useState, useRef, useCallback } from 'react'
import Layout from '../components/Layout'
import { Plus, Play, Save, Trash2, Settings, GitBranch, MessageSquare, Clock, Zap, Bot, Phone, Star, BarChart3, X, ChevronRight, Copy } from 'lucide-react'

const NODE_TYPES: any[] = [
  { type:'trigger', label:'Trigger', icon:'⚡', color:'#f59e0b', desc:'Start flow when...' },
  { type:'message', label:'Send Message', icon:'💬', color:'#3b82f6', desc:'Send WhatsApp message' },
  { type:'condition', label:'Condition', icon:'🔀', color:'#8b5cf6', desc:'If / Else branch' },
  { type:'wait', label:'Wait / Delay', icon:'⏳', color:'#06b6d4', desc:'Wait before next step' },
  { type:'action', label:'API Action', icon:'🔗', color:'#10b981', desc:'Call external API' },
  { type:'ai', label:'AI Response', icon:'🤖', color:'#ec4899', desc:'Generate AI reply' },
  { type:'tag', label:'Tag Contact', icon:'🏷️', color:'#f97316', desc:'Label the contact' },
  { type:'book', label:'Booking', icon:'📅', color:'#14b8a6', desc:'Create booking slot' },
  { type:'end', label:'End Flow', icon:'🏁', color:'#64748b', desc:'Stop the flow' },
]

const STARTER_NODES = [
  { id:'n1', type:'trigger', label:'User sends "Hi"', x:120, y:80 },
  { id:'n2', type:'message', label:'Send welcome message', x:120, y:240 },
  { id:'n3', type:'condition', label:'Has purchased before?', x:120, y:400 },
  { id:'n4', type:'message', label:'VIP greeting + offer', x:30, y:560 },
  { id:'n5', type:'message', label:'New customer intro', x:230, y:560 },
]

let nodeCounter = 6

export default function FlowBuilder() {
  const [nodes, setNodes] = useState(STARTER_NODES)
  const [selected, setSelected] = useState<string|null>('n1')
  const [flows, setFlows] = useState([
    { id:'f1', name:'Welcome Flow', nodes:5, status:'active' },
    { id:'f2', name:'Abandoned Cart', nodes:8, status:'active' },
    { id:'f3', name:'Appointment Reminder', nodes:4, status:'paused' },
    { id:'f4', name:'Post-Purchase Follow-up', nodes:6, status:'draft' },
  ])
  const [activeFlow, setActiveFlow] = useState('f1')
  const [draggingNode, setDraggingNode] = useState<string|null>(null)
  const [dragOffset, setDragOffset] = useState({ x:0, y:0 })
  const [panOffset, setPanOffset] = useState({ x:0, y:0 })
  const [editPanel, setEditPanel] = useState(false)
  const canvasRef = useRef<HTMLDivElement>(null)

  const selNode = nodes.find(n => n.id === selected)
  const nodeType = NODE_TYPES.find(t => t.type === selNode?.type)

  function addNode(type: string) {
    const t = NODE_TYPES.find(x => x.type === type)!
    const newNode = { id:`n${nodeCounter++}`, type, label:t.desc, x:200+Math.random()*200, y:200+Math.random()*200 }
    setNodes(n => [...n, newNode])
    setSelected(newNode.id)
  }

  function onMouseDown(e: any, id: string) {
    e.stopPropagation()
    const n = nodes.find(x => x.id === id)!
    setDraggingNode(id); setSelected(id)
    setDragOffset({ x: e.clientX - n.x, y: e.clientY - n.y })
  }
  function onMouseMove(e: any) {
    if (!draggingNode) return
    setNodes(ns => ns.map(n => n.id === draggingNode ? { ...n, x: e.clientX - dragOffset.x, y: e.clientY - dragOffset.y } : n))
  }
  function onMouseUp() { setDraggingNode(null) }

  function deleteNode(id: string) { setNodes(n => n.filter(x=>x.id!==id)); if(selected===id) setSelected(null) }

  const edges: [string,string][] = [['n1','n2'],['n2','n3'],['n3','n4'],['n3','n5']]

  return (
    <div style={{ display:'flex', flexDirection:'column', height:'100vh', background:'var(--bg)' }}>
      {/* Top Bar */}
      <div style={{ height:56,borderBottom:'1px solid var(--border)',display:'flex',alignItems:'center',padding:'0 20px',gap:12,background:'var(--panel-2)',flexShrink:0 }}>
        <div style={{ fontWeight:800,fontSize:16,display:'flex',alignItems:'center',gap:8 }}>
          <div style={{ width:28,height:28,borderRadius:8,background:'linear-gradient(135deg,var(--accent),var(--purple))',display:'flex',alignItems:'center',justifyContent:'center',fontSize:16 }}>🤖</div>
          Flow Builder
        </div>
        <div style={{ width:1,height:28,background:'var(--border)',margin:'0 4px' }}/>
        <div className="select-box" style={{ width:200 }}>
          <select value={activeFlow} onChange={e=>setActiveFlow(e.target.value)} style={{ fontSize:13,fontWeight:600 }}>
            {flows.map(f => <option key={f.id} value={f.id}>{f.name}</option>)}
          </select>
        </div>
        <div className="row" style={{ gap:6,marginLeft:'auto' }}>
          <button className="btn btn-secondary btn-sm"><Copy size={13}/> Duplicate</button>
          <button className="btn btn-secondary btn-sm"><Settings size={13}/> Settings</button>
          <button className="btn btn-secondary btn-sm" style={{ color:'var(--accent-2)' }}><Play size={13}/> Test</button>
          <button className="btn btn-sm"><Save size={13}/> Save</button>
        </div>
      </div>

      <div style={{ display:'flex', flex:1, overflow:'hidden' }}>
        {/* Left Panel — Node Types */}
        <div style={{ width:220,borderRight:'1px solid var(--border)',background:'var(--panel-2)',overflowY:'auto',flexShrink:0,display:'flex',flexDirection:'column' }}>
          <div style={{ padding:'12px 14px',borderBottom:'1px solid var(--border)',fontSize:11,fontWeight:700,color:'var(--muted)',textTransform:'uppercase',letterSpacing:'1px' }}>Node Library</div>
          <div style={{ padding:10,display:'flex',flexDirection:'column',gap:6,flex:1,overflowY:'auto' }}>
            {NODE_TYPES.map(t => (
              <button key={t.type} style={{ display:'flex',alignItems:'center',gap:10,padding:'10px 12px',background:'var(--panel)',border:'1px solid var(--border)',borderRadius:'var(--radius)',cursor:'pointer',textAlign:'left',transition:'all 0.15s',fontFamily:'inherit' }}
                onMouseOver={e=>{(e.currentTarget as HTMLElement).style.borderColor=t.color;(e.currentTarget as HTMLElement).style.background='var(--panel-hover)'}}
                onMouseOut={e=>{(e.currentTarget as HTMLElement).style.borderColor='var(--border)';(e.currentTarget as HTMLElement).style.background='var(--panel)'}}
                onClick={()=>addNode(t.type)}>
                <span style={{ fontSize:18 }}>{t.icon}</span>
                <div style={{ textAlign:'left' }}>
                  <div style={{ fontWeight:600,fontSize:12,color:'var(--text)' }}>{t.label}</div>
                  <div style={{ fontSize:10,color:'var(--muted)' }}>{t.desc}</div>
                </div>
              </button>
            ))}
          </div>
          <div style={{ padding:10,borderTop:'1px solid var(--border)' }}>
            <div style={{ fontSize:11,fontWeight:700,color:'var(--muted)',textTransform:'uppercase',letterSpacing:'1px',marginBottom:8 }}>Saved Flows</div>
            {flows.map(f => (
              <div key={f.id} style={{ padding:'8px 10px',borderRadius:'var(--radius)',cursor:'pointer',marginBottom:4,background:activeFlow===f.id?'var(--accent-dim)':'transparent',transition:'background 0.15s' }}
                onMouseOver={e=>{ if(activeFlow!==f.id)(e.currentTarget as HTMLElement).style.background='rgba(255,255,255,0.04)' }}
                onMouseOut={e=>{ if(activeFlow!==f.id)(e.currentTarget as HTMLElement).style.background='transparent' }}
                onClick={()=>setActiveFlow(f.id)}>
                <div style={{ display:'flex',alignItems:'center',justifyContent:'space-between' }}>
                  <span style={{ fontSize:12,fontWeight:500 }}>{f.name}</span>
                  <span className={`badge ${f.status==='active'?'green':f.status==='paused'?'yellow':'gray'}`} style={{ fontSize:9 }}>{f.status}</span>
                </div>
                <div style={{ fontSize:11,color:'var(--muted)',marginTop:2 }}>{f.nodes} nodes</div>
              </div>
            ))}
            <button style={{ width:'100%',marginTop:6,padding:'8px',border:'1px dashed var(--border)',borderRadius:'var(--radius)',background:'transparent',color:'var(--muted)',cursor:'pointer',fontSize:12,display:'flex',alignItems:'center',justifyContent:'center',gap:6,fontFamily:'inherit' }}>
              <Plus size={13}/> New Flow
            </button>
          </div>
        </div>

        {/* Canvas */}
        <div ref={canvasRef} className="flow-canvas" style={{ flex:1,position:'relative',overflow:'hidden',backgroundImage:'radial-gradient(circle,var(--border) 1px,transparent 1px)',backgroundSize:'28px 28px',cursor:draggingNode?'grabbing':'default' }}
          onMouseMove={onMouseMove} onMouseUp={onMouseUp} onClick={()=>setSelected(null)}>

          {/* SVG edges */}
          <svg style={{ position:'absolute',inset:0,width:'100%',height:'100%',pointerEvents:'none' }}>
            {edges.map(([from,to],i) => {
              const a = nodes.find(n=>n.id===from), b = nodes.find(n=>n.id===to)
              if(!a||!b) return null
              const ax=a.x+100, ay=a.y+80, bx=b.x+100, by=b.y
              const mid = (ay+by)/2
              return (
                <g key={i}>
                  <path d={`M${ax},${ay} C${ax},${mid} ${bx},${mid} ${bx},${by}`} fill="none" stroke="var(--border-bright)" strokeWidth="2" strokeDasharray="6,4"/>
                  <circle cx={bx} cy={by} r={4} fill="var(--accent)"/>
                </g>
              )
            })}
          </svg>

          {nodes.map(n => {
            const t = NODE_TYPES.find(x=>x.type===n.type)!
            const isSel = selected===n.id
            return (
              <div key={n.id}
                style={{ position:'absolute',left:n.x,top:n.y,minWidth:200,background:'var(--panel)',border:`2px solid ${isSel?t.color:'var(--border-bright)'}`,borderRadius:'var(--radius-lg)',padding:'12px 16px',cursor:draggingNode===n.id?'grabbing':'grab',userSelect:'none',boxShadow:isSel?`0 0 0 3px ${t.color}22`:'none',transition:'border-color 0.1s,box-shadow 0.1s' }}
                onMouseDown={e=>onMouseDown(e,n.id)} onClick={e=>{e.stopPropagation();setSelected(n.id)}}>
                <div style={{ fontSize:10,fontWeight:700,textTransform:'uppercase',letterSpacing:'1px',color:t.color,marginBottom:6,display:'flex',alignItems:'center',gap:5 }}>
                  <span>{t.icon}</span> {t.label}
                  {isSel && <button style={{ marginLeft:'auto',background:'transparent',border:'none',cursor:'pointer',color:'var(--muted)',padding:0,display:'flex' }} onClick={e=>{e.stopPropagation();deleteNode(n.id)}}><Trash2 size={12}/></button>}
                </div>
                <div style={{ fontSize:13,fontWeight:600,color:'var(--text)' }}>{n.label}</div>
                {n.type==='condition' && (
                  <div style={{ marginTop:8,display:'flex',gap:4 }}>
                    <span className="badge green" style={{ fontSize:10 }}>YES</span>
                    <span className="badge red" style={{ fontSize:10 }}>NO</span>
                  </div>
                )}
                {/* Port */}
                <div style={{ position:'absolute',bottom:-7,left:'50%',transform:'translateX(-50%)',width:14,height:14,borderRadius:'50%',border:'2px solid '+t.color,background:'var(--bg)',cursor:'crosshair' }}/>
                <div style={{ position:'absolute',top:-7,left:'50%',transform:'translateX(-50%)',width:14,height:14,borderRadius:'50%',border:'2px solid var(--border-bright)',background:'var(--bg)',cursor:'crosshair' }}/>
              </div>
            )
          })}

          {/* Hint */}
          {nodes.length === 0 && (
            <div style={{ position:'absolute',inset:0,display:'flex',flexDirection:'column',alignItems:'center',justifyContent:'center',pointerEvents:'none' }}>
              <div style={{ fontSize:48,marginBottom:16,opacity:0.3 }}>🔀</div>
              <div style={{ fontSize:16,fontWeight:600,color:'var(--muted)',opacity:0.6 }}>Drag nodes from the left panel to start building</div>
            </div>
          )}
        </div>

        {/* Right Panel — Node Editor */}
        {selected && selNode && (
          <div style={{ width:280,borderLeft:'1px solid var(--border)',background:'var(--panel-2)',overflow:'auto',flexShrink:0 }}>
            <div style={{ padding:'14px 16px',borderBottom:'1px solid var(--border)',display:'flex',alignItems:'center',justifyContent:'space-between' }}>
              <div style={{ fontWeight:700,fontSize:14,display:'flex',alignItems:'center',gap:8 }}>
                <span style={{ fontSize:20 }}>{nodeType?.icon}</span>
                {nodeType?.label}
              </div>
              <button className="btn btn-ghost btn-icon btn-xs" onClick={()=>setSelected(null)}><X size={14}/></button>
            </div>
            <div style={{ padding:16 }}>
              <div style={{ marginBottom:12 }}>
                <label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Node Label</label>
                <input type="text" value={selNode.label}
                  onChange={e=>setNodes(ns=>ns.map(n=>n.id===selected?{...n,label:e.target.value}:n))}/>
              </div>

              {selNode.type === 'message' && (
                <>
                  <label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Message Body</label>
                  <textarea placeholder="Enter your message here... Use {{name}} for variables" rows={4}/>
                  <div style={{ marginTop:10 }}>
                    <label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Quick Replies (optional)</label>
                    {['Yes','No','More Info'].map((btn,i) => (
                      <div key={i} style={{ display:'flex',gap:6,marginBottom:6 }}>
                        <input type="text" defaultValue={btn} style={{ flex:1 }}/>
                        <button className="btn btn-ghost btn-icon btn-xs"><Trash2 size={12}/></button>
                      </div>
                    ))}
                    <button className="btn btn-secondary btn-xs"><Plus size={12}/> Add Button</button>
                  </div>
                </>
              )}

              {selNode.type === 'condition' && (
                <>
                  <label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Condition</label>
                  <select style={{ marginBottom:8 }}><option>Field equals</option><option>Contains</option><option>Greater than</option><option>Tag is</option></select>
                  <input type="text" placeholder="e.g. has_purchased" style={{ marginBottom:8 }}/>
                  <input type="text" placeholder="value"/>
                </>
              )}

              {selNode.type === 'wait' && (
                <>
                  <label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Wait Duration</label>
                  <div style={{ display:'flex',gap:8 }}>
                    <input type="number" defaultValue={1} style={{ width:80 }}/>
                    <select><option>Minutes</option><option>Hours</option><option>Days</option></select>
                  </div>
                </>
              )}

              {selNode.type === 'ai' && (
                <>
                  <label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>AI System Prompt</label>
                  <textarea placeholder="You are a helpful assistant for our business. Answer the user's question based on our FAQ..." rows={4}/>
                  <div style={{ display:'flex',alignItems:'center',justifyContent:'space-between',marginTop:10 }}>
                    <label style={{ fontSize:12,color:'var(--muted)' }}>Fallback to agent if unsure</label>
                    <div className="toggle on"/>
                  </div>
                </>
              )}

              <div className="divider"/>
              <div style={{ display:'flex',gap:6 }}>
                <button className="btn btn-danger btn-sm" style={{ flex:1 }} onClick={()=>deleteNode(selected)}><Trash2 size={13}/> Delete</button>
                <button className="btn btn-sm" style={{ flex:1 }}><Save size={13}/> Apply</button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
