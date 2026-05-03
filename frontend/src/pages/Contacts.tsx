import { useState } from 'react'
import Layout from '../components/Layout'
import { Search, Plus, Upload, Download, Filter, MoreVertical, Tag, Phone, MessageSquare, Edit, Trash2, Star } from 'lucide-react'

const CONTACTS = [
  { id:1,name:'Priya Sharma',phone:'+91 98765 43210',email:'priya@example.com',tags:['Hot Lead','Premium'],score:92,status:'active',msgs:47,lastSeen:'2h ago',city:'Mumbai' },
  { id:2,name:'Rahul Mehta',phone:'+91 87654 32109',email:'rahul@example.com',tags:['New'],score:41,status:'active',msgs:8,lastSeen:'1d ago',city:'Delhi' },
  { id:3,name:'Anita Singh',phone:'+91 76543 21098',email:'anita@example.com',tags:['Customer','Repeat'],score:78,status:'active',msgs:23,lastSeen:'5h ago',city:'Bengaluru' },
  { id:4,name:'Dev Kumar',phone:'+91 65432 10987',email:'dev@example.com',tags:['Follow-up'],score:55,status:'inactive',msgs:12,lastSeen:'3d ago',city:'Pune' },
  { id:5,name:'Meena Gupta',phone:'+91 54321 09876',email:'meena@example.com',tags:['Cold'],score:18,status:'active',msgs:4,lastSeen:'1w ago',city:'Hyderabad' },
  { id:6,name:'Amit Patel',phone:'+91 43210 98765',email:'amit@example.com',tags:['Customer','VIP'],score:88,status:'active',msgs:61,lastSeen:'3h ago',city:'Ahmedabad' },
  { id:7,name:'Sunita Joshi',phone:'+91 32109 87654',email:'sunita@example.com',tags:['New'],score:32,status:'active',msgs:6,lastSeen:'6h ago',city:'Jaipur' },
  { id:8,name:'Vikram Nair',phone:'+91 21098 76543',email:'vikram@example.com',tags:['Hot Lead'],score:79,status:'active',msgs:19,lastSeen:'1d ago',city:'Chennai' },
]

function scoreColor(s: number) {
  if (s >= 80) return '#10b981'
  if (s >= 50) return '#f59e0b'
  return '#ef4444'
}

export default function Contacts() {
  const [search, setSearch] = useState('')
  const [selected, setSelected] = useState<number[]>([])
  const [activeTag, setActiveTag] = useState('all')
  const [showImport, setShowImport] = useState(false)
  const [showAdd, setShowAdd] = useState(false)

  const tags = ['all','Hot Lead','Customer','New','Follow-up','VIP']
  const filtered = CONTACTS.filter(c => {
    const matchSearch = c.name.toLowerCase().includes(search.toLowerCase()) || c.phone.includes(search)
    const matchTag = activeTag === 'all' || c.tags.includes(activeTag)
    return matchSearch && matchTag
  })

  function toggleSelect(id: number) {
    setSelected(s => s.includes(id) ? s.filter(x=>x!==id) : [...s,id])
  }

  return (
    <Layout>
      <div className="page-header">
        <div>
          <h1 className="page-title">Contacts</h1>
          <p className="page-subtitle">{CONTACTS.length.toLocaleString()} total contacts</p>
        </div>
        <div className="row">
          <button className="btn btn-secondary btn-sm" onClick={()=>setShowImport(true)}><Upload size={13}/> Import CSV</button>
          <button className="btn btn-secondary btn-sm"><Download size={13}/> Export</button>
          <button className="btn btn-sm" onClick={()=>setShowAdd(true)}><Plus size={14}/> Add Contact</button>
        </div>
      </div>

      <div className="content">
        {/* Stats */}
        <div className="grid grid-4" style={{ marginBottom:20 }}>
          {[
            { label:'Total', value:CONTACTS.length, color:'blue' },
            { label:'Active', value:CONTACTS.filter(c=>c.status==='active').length, color:'green' },
            { label:'Hot Leads', value:CONTACTS.filter(c=>c.tags.includes('Hot Lead')).length, color:'orange' },
            { label:'Avg Score', value:Math.round(CONTACTS.reduce((a,c)=>a+c.score,0)/CONTACTS.length), color:'purple' },
          ].map((s,i) => (
            <div key={i} className={`stat-card ${s.color}`}>
              <div className="stat-value">{s.value}</div>
              <div className="stat-label">{s.label}</div>
            </div>
          ))}
        </div>

        {/* Filters */}
        <div className="row-between" style={{ marginBottom:16 }}>
          <div className="row" style={{ gap:6 }}>
            {tags.map(t => (
              <button key={t} className={`btn btn-sm ${activeTag===t?'':'btn-secondary'}`} onClick={()=>setActiveTag(t)}
                style={{ textTransform:'capitalize' }}>
                {t}
              </button>
            ))}
          </div>
          <div style={{ position:'relative', width:240 }}>
            <Search size={14} style={{ position:'absolute',left:9,top:'50%',transform:'translateY(-50%)',color:'var(--muted)' }}/>
            <input type="search" placeholder="Search contacts..." value={search} onChange={e=>setSearch(e.target.value)} style={{ paddingLeft:30,fontSize:13 }}/>
          </div>
        </div>

        {selected.length > 0 && (
          <div className="alert info" style={{ marginBottom:12 }}>
            <span>{selected.length} selected</span>
            <div style={{ marginLeft:'auto',display:'flex',gap:8 }}>
              <button className="btn btn-secondary btn-xs"><MessageSquare size={12}/> Broadcast</button>
              <button className="btn btn-secondary btn-xs"><Tag size={12}/> Label</button>
              <button className="btn btn-danger btn-xs"><Trash2 size={12}/> Delete</button>
            </div>
          </div>
        )}

        <div className="card" style={{ padding:0,overflow:'hidden' }}>
          <div style={{ overflowX:'auto' }}>
            <table>
              <thead>
                <tr>
                  <th style={{ width:40 }}><input type="checkbox" onChange={e => setSelected(e.target.checked ? filtered.map(c=>c.id) : [])}/></th>
                  <th>Name</th>
                  <th>Phone</th>
                  <th>Tags</th>
                  <th>Lead Score</th>
                  <th>Messages</th>
                  <th>Last Seen</th>
                  <th>City</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map(c => (
                  <tr key={c.id}>
                    <td><input type="checkbox" checked={selected.includes(c.id)} onChange={()=>toggleSelect(c.id)}/></td>
                    <td>
                      <div style={{ display:'flex',alignItems:'center',gap:10 }}>
                        <div className="avatar sm" style={{ background:`hsl(${c.id*55},60%,45%)` }}>{c.name[0]}</div>
                        <div>
                          <div style={{ fontWeight:600,fontSize:13 }}>{c.name}</div>
                          <div style={{ fontSize:11,color:'var(--muted)' }}>{c.email}</div>
                        </div>
                      </div>
                    </td>
                    <td style={{ fontSize:12,fontFamily:'var(--font-mono)' }}>{c.phone}</td>
                    <td>
                      <div style={{ display:'flex',gap:4,flexWrap:'wrap' }}>
                        {c.tags.map(t => <span key={t} className="tag">{t}</span>)}
                      </div>
                    </td>
                    <td>
                      <div style={{ display:'flex',alignItems:'center',gap:8 }}>
                        <div className="progress" style={{ width:60 }}>
                          <div className="progress-bar" style={{ width:`${c.score}%`,background:scoreColor(c.score) }}/>
                        </div>
                        <span style={{ fontSize:12,fontWeight:700,color:scoreColor(c.score) }}>{c.score}</span>
                      </div>
                    </td>
                    <td style={{ fontSize:13 }}>{c.msgs}</td>
                    <td style={{ fontSize:12,color:'var(--muted)' }}>{c.lastSeen}</td>
                    <td style={{ fontSize:12 }}>{c.city}</td>
                    <td>
                      <div style={{ display:'flex',gap:4 }}>
                        <button className="btn btn-ghost btn-icon btn-xs" title="Message"><MessageSquare size={13}/></button>
                        <button className="btn btn-ghost btn-icon btn-xs" title="Edit"><Edit size={13}/></button>
                        <button className="btn btn-ghost btn-icon btn-xs" title="Delete"><Trash2 size={13} color="var(--danger)"/></button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {showAdd && (
        <div className="modal-backdrop" onClick={()=>setShowAdd(false)}>
          <div className="modal" onClick={e=>e.stopPropagation()}>
            <div className="modal-header">
              <h3 className="modal-title">Add Contact</h3>
              <button className="btn btn-ghost btn-icon" onClick={()=>setShowAdd(false)}>✕</button>
            </div>
            <div className="col">
              <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Name *</label><input type="text" placeholder="Full name"/></div>
              <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Phone *</label><input type="text" placeholder="+91 00000 00000"/></div>
              <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Email</label><input type="email" placeholder="email@example.com"/></div>
              <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>City</label><input type="text" placeholder="City"/></div>
              <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Tags</label><input type="text" placeholder="Hot Lead, Customer, ..."/></div>
            </div>
            <div className="modal-footer">
              <button className="btn btn-secondary" onClick={()=>setShowAdd(false)}>Cancel</button>
              <button className="btn" onClick={()=>setShowAdd(false)}>Save Contact</button>
            </div>
          </div>
        </div>
      )}

      {showImport && (
        <div className="modal-backdrop" onClick={()=>setShowImport(false)}>
          <div className="modal" onClick={e=>e.stopPropagation()}>
            <div className="modal-header">
              <h3 className="modal-title">Import Contacts (CSV)</h3>
              <button className="btn btn-ghost btn-icon" onClick={()=>setShowImport(false)}>✕</button>
            </div>
            <div className="alert info" style={{ marginBottom:16 }}>
              CSV must have columns: name, phone (required), email, city, tags
            </div>
            <div style={{ border:'2px dashed var(--border-bright)',borderRadius:'var(--radius-lg)',padding:32,textAlign:'center',cursor:'pointer' }}
              onMouseOver={e=>(e.currentTarget.style.borderColor='var(--accent)')}
              onMouseOut={e=>(e.currentTarget.style.borderColor='var(--border-bright)')}>
              <Upload size={32} style={{ color:'var(--muted)',marginBottom:12 }}/>
              <div style={{ fontWeight:600,marginBottom:4 }}>Drop CSV here or click to browse</div>
              <div style={{ fontSize:12,color:'var(--muted)' }}>Max 10,000 contacts per import</div>
            </div>
            <button className="btn btn-secondary btn-sm" style={{ marginTop:12 }}>📥 Download template CSV</button>
            <div className="modal-footer">
              <button className="btn btn-secondary" onClick={()=>setShowImport(false)}>Cancel</button>
              <button className="btn">Import</button>
            </div>
          </div>
        </div>
      )}
    </Layout>
  )
}
