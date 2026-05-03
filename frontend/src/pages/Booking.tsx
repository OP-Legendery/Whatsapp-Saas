import { useState } from 'react'
import Layout from '../components/Layout'
import { Plus, Calendar, Clock, User, Check, X, Edit, Link, Copy, Settings } from 'lucide-react'

const BOOKINGS = [
  { id:1, name:'Priya Sharma', service:'Product Demo', date:'Apr 28, 2026', time:'10:00 AM', status:'confirmed', agent:'Rahul', phone:'+91 98765 43210' },
  { id:2, name:'Amit Patel', service:'Consultation', date:'Apr 28, 2026', time:'11:30 AM', status:'confirmed', agent:'Priya', phone:'+91 43210 98765' },
  { id:3, name:'Dev Kumar', service:'Product Demo', date:'Apr 29, 2026', time:'2:00 PM', status:'pending', agent:'Unassigned', phone:'+91 65432 10987' },
  { id:4, name:'Anita Singh', service:'Support Call', date:'Apr 30, 2026', time:'4:00 PM', status:'confirmed', agent:'Priya', phone:'+91 76543 21098' },
  { id:5, name:'Vikram Nair', service:'Consultation', date:'May 1, 2026', time:'10:00 AM', status:'cancelled', agent:'Rahul', phone:'+91 21098 76543' },
]

const SERVICES = [
  { id:'s1', name:'Product Demo', duration:30, slots:8, price:0, color:'#3b82f6' },
  { id:'s2', name:'Consultation', duration:45, slots:4, price:999, color:'#8b5cf6' },
  { id:'s3', name:'Support Call', duration:20, slots:6, price:0, color:'#10b981' },
  { id:'s4', name:'Onboarding Session', duration:60, slots:2, price:2999, color:'#f59e0b' },
]

const SLOTS = ['09:00','09:30','10:00','10:30','11:00','11:30','13:00','13:30','14:00','14:30','15:00','15:30','16:00','16:30']
const BOOKED = ['10:00','11:30','14:00']

export default function BookingPage() {
  const [activeTab, setActiveTab] = useState<'upcoming'|'calendar'|'services'|'settings'>('upcoming')
  const [showAdd, setShowAdd] = useState(false)
  const [selectedDate, setSelectedDate] = useState(28)
  const [selectedSlot, setSelectedSlot] = useState('')
  const [bookings, setBookings] = useState(BOOKINGS)

  const bookingLink = 'https://book.botsphere.ai/demo-store'

  const todayBookings = bookings.filter(b => b.date === 'Apr 28, 2026')
  const upcomingCount = bookings.filter(b => b.status === 'confirmed').length
  const pendingCount = bookings.filter(b => b.status === 'pending').length

  return (
    <Layout>
      <div className="page-header">
        <div>
          <h1 className="page-title">Booking</h1>
          <p className="page-subtitle">Manage appointments and scheduling</p>
        </div>
        <div className="row">
          <div style={{ display:'flex',alignItems:'center',gap:8,background:'var(--panel)',border:'1px solid var(--border)',borderRadius:'var(--radius)',padding:'7px 12px' }}>
            <Link size={13} color="var(--muted)"/>
            <span style={{ fontSize:12,color:'var(--text-secondary)',fontFamily:'var(--font-mono)' }}>{bookingLink}</span>
            <button className="btn btn-ghost btn-icon btn-xs" onClick={()=>navigator.clipboard?.writeText(bookingLink)}><Copy size={12}/></button>
          </div>
          <button className="btn btn-sm" onClick={()=>setShowAdd(true)}><Plus size={14}/> New Booking</button>
        </div>
      </div>

      <div className="content">
        <div className="grid grid-4" style={{ marginBottom:20 }}>
          {[
            { label:"Today's Bookings", value: todayBookings.length, color:'blue' },
            { label:'Confirmed', value: upcomingCount, color:'green' },
            { label:'Pending', value: pendingCount, color:'orange' },
            { label:'This Month', value: 47, color:'purple' },
          ].map((s,i)=>(
            <div key={i} className={`stat-card ${s.color}`}>
              <div className="stat-value">{s.value}</div>
              <div className="stat-label">{s.label}</div>
            </div>
          ))}
        </div>

        <div className="tabs">
          {[['upcoming','📋 Upcoming'],['calendar','📅 Calendar'],['services','⚙️ Services'],['settings','🔗 Booking Page']].map(([t,l])=>(
            <button key={t} className={`tab${activeTab===t?' active':''}`} onClick={()=>setActiveTab(t as any)}>{l}</button>
          ))}
        </div>

        {activeTab === 'upcoming' && (
          <div className="col">
            {bookings.map(b=>(
              <div key={b.id} className="card">
                <div style={{ display:'flex',alignItems:'center',gap:16 }}>
                  <div style={{ width:56,textAlign:'center',flexShrink:0 }}>
                    <div style={{ fontSize:22,fontWeight:800 }}>{b.date.split(', ')[0].split(' ')[1]}</div>
                    <div style={{ fontSize:11,color:'var(--muted)',textTransform:'uppercase' }}>{b.date.split(' ')[0]}</div>
                  </div>
                  <div style={{ width:1,height:48,background:'var(--border)' }}/>
                  <div style={{ flex:1 }}>
                    <div style={{ display:'flex',alignItems:'center',gap:10,marginBottom:4 }}>
                      <span style={{ fontWeight:700,fontSize:14 }}>{b.name}</span>
                      <span className={`badge ${b.status==='confirmed'?'green':b.status==='pending'?'yellow':'red'}`}>{b.status}</span>
                    </div>
                    <div style={{ display:'flex',gap:16,fontSize:12,color:'var(--muted)',flexWrap:'wrap' }}>
                      <span>📋 {b.service}</span>
                      <span>🕐 {b.time}</span>
                      <span>👤 {b.agent}</span>
                      <span>📞 {b.phone}</span>
                    </div>
                  </div>
                  <div style={{ display:'flex',gap:6,flexShrink:0 }}>
                    {b.status==='pending' && (
                      <>
                        <button className="btn btn-success btn-sm btn-icon" onClick={()=>setBookings(bs=>bs.map(x=>x.id===b.id?{...x,status:'confirmed'}:x))}><Check size={14}/></button>
                        <button className="btn btn-danger btn-sm btn-icon" onClick={()=>setBookings(bs=>bs.map(x=>x.id===b.id?{...x,status:'cancelled'}:x))}><X size={14}/></button>
                      </>
                    )}
                    <button className="btn btn-secondary btn-sm btn-icon"><Edit size={14}/></button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}

        {activeTab === 'calendar' && (
          <div className="grid grid-2" style={{ alignItems:'start' }}>
            <div className="card">
              <div className="card-header">
                <div className="card-title">April 2026</div>
                <div className="row"><button className="btn btn-ghost btn-icon btn-sm">‹</button><button className="btn btn-ghost btn-icon btn-sm">›</button></div>
              </div>
              <div style={{ display:'grid',gridTemplateColumns:'repeat(7,1fr)',gap:4,marginBottom:8 }}>
                {['Su','Mo','Tu','We','Th','Fr','Sa'].map(d=><div key={d} style={{ textAlign:'center',fontSize:11,color:'var(--muted)',fontWeight:700,padding:4 }}>{d}</div>)}
              </div>
              <div style={{ display:'grid',gridTemplateColumns:'repeat(7,1fr)',gap:4 }}>
                {[...Array(3).fill(null),...Array(30).fill(0).map((_,i)=>i+1)].map((d,i)=>(
                  <div key={i} style={{ aspectRatio:'1',display:'flex',alignItems:'center',justifyContent:'center',borderRadius:8,cursor:d?'pointer':'default',
                    background:d===selectedDate?'var(--accent)':d&&[28,29,30].includes(d)?'var(--accent-dim)':'transparent',
                    color:d===selectedDate?'white':d===27?'var(--accent)':'var(--text)',
                    fontWeight:d===selectedDate||d===27?700:400,fontSize:13,position:'relative',transition:'all 0.15s' }}
                    onClick={()=>d&&setSelectedDate(d)}
                    onMouseOver={e=>{ if(d&&d!==selectedDate)(e.currentTarget as HTMLElement).style.background='var(--panel-hover)' }}
                    onMouseOut={e=>{ if(d&&d!==selectedDate)(e.currentTarget as HTMLElement).style.background='transparent' }}>
                    {d}
                    {d&&[28,29,30].includes(d)&&d!==selectedDate&&<div style={{ position:'absolute',bottom:2,left:'50%',transform:'translateX(-50%)',width:4,height:4,borderRadius:'50%',background:'var(--accent)' }}/>}
                  </div>
                ))}
              </div>
            </div>
            <div className="card">
              <div className="card-header">
                <div className="card-title">Apr {selectedDate} — Time Slots</div>
              </div>
              <div style={{ display:'grid',gridTemplateColumns:'repeat(3,1fr)',gap:8 }}>
                {SLOTS.map(slot=>{
                  const isBooked=BOOKED.includes(slot)
                  const isSelected=selectedSlot===slot
                  return (
                    <button key={slot} style={{ padding:'10px',borderRadius:'var(--radius)',border:`1px solid ${isBooked?'var(--danger)':isSelected?'var(--accent)':'var(--border)'}`,
                      background:isBooked?'var(--danger-dim)':isSelected?'var(--accent-dim)':'transparent',
                      color:isBooked?'var(--danger)':isSelected?'var(--accent)':'var(--text)',
                      cursor:isBooked?'not-allowed':'pointer',fontWeight:600,fontSize:13,fontFamily:'inherit',
                      textDecoration:isBooked?'line-through':'' }}
                      onClick={()=>!isBooked&&setSelectedSlot(slot)}>
                      {slot}
                    </button>
                  )
                })}
              </div>
              {selectedSlot && (
                <div style={{ marginTop:16,padding:'12px 14px',background:'var(--accent-dim)',borderRadius:'var(--radius)',border:'1px solid rgba(59,130,246,0.25)' }}>
                  <div style={{ fontWeight:600,marginBottom:8 }}>Book Apr {selectedDate} @ {selectedSlot}</div>
                  <div style={{ display:'flex',gap:8 }}>
                    <button className="btn btn-sm" style={{ flex:1 }}>Confirm Booking</button>
                    <button className="btn btn-secondary btn-sm" onClick={()=>setSelectedSlot('')}>Clear</button>
                  </div>
                </div>
              )}
            </div>
          </div>
        )}

        {activeTab === 'services' && (
          <div className="grid grid-2">
            {SERVICES.map(s=>(
              <div key={s.id} className="card" style={{ borderLeft:`3px solid ${s.color}` }}>
                <div style={{ display:'flex',justifyContent:'space-between',alignItems:'flex-start',marginBottom:12 }}>
                  <div>
                    <div style={{ fontWeight:700,fontSize:15,marginBottom:4 }}>{s.name}</div>
                    <div style={{ display:'flex',gap:12,fontSize:12,color:'var(--muted)' }}>
                      <span>⏱ {s.duration} min</span>
                      <span>📅 {s.slots} slots/day</span>
                      <span>{s.price===0?'Free':'₹'+s.price}</span>
                    </div>
                  </div>
                  <button className="btn btn-secondary btn-icon btn-sm"><Edit size={14}/></button>
                </div>
                <div style={{ display:'flex',gap:6 }}>
                  <button className="btn btn-secondary btn-xs flex-1">View Bookings</button>
                  <button className="btn btn-xs flex-1">Edit Service</button>
                </div>
              </div>
            ))}
            <button style={{ border:'2px dashed var(--border)',background:'transparent',borderRadius:'var(--radius-lg)',padding:24,cursor:'pointer',display:'flex',flexDirection:'column',alignItems:'center',gap:8,color:'var(--muted)',transition:'all 0.15s',fontFamily:'inherit' }}
              onMouseOver={e=>(e.currentTarget.style.borderColor='var(--accent)')}
              onMouseOut={e=>(e.currentTarget.style.borderColor='var(--border)')}>
              <Plus size={24}/><span style={{ fontWeight:600 }}>Add Service</span>
            </button>
          </div>
        )}

        {activeTab === 'settings' && (
          <div className="grid grid-2" style={{ alignItems:'start' }}>
            <div className="card">
              <h3>Booking Page Settings</h3>
              <div className="col">
                <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Page Title</label><input type="text" defaultValue="Book a Meeting with Us"/></div>
                <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Description</label><textarea defaultValue="Choose a time that works for you. We'll confirm via WhatsApp." rows={3}/></div>
                <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Booking Link Slug</label>
                  <div style={{ display:'flex',gap:0 }}>
                    <div style={{ padding:'9px 12px',background:'var(--panel-2)',border:'1px solid var(--border)',borderRight:'none',borderRadius:'var(--radius) 0 0 var(--radius)',fontSize:12,color:'var(--muted)',whiteSpace:'nowrap' }}>book.botsphere.ai/</div>
                    <input type="text" defaultValue="demo-store" style={{ borderRadius:'0 var(--radius) var(--radius) 0',borderLeft:'none' }}/>
                  </div>
                </div>
                <div style={{ display:'flex',alignItems:'center',justifyContent:'space-between' }}>
                  <div><div style={{ fontWeight:600,fontSize:13 }}>Send WhatsApp confirmation</div><div style={{ fontSize:12,color:'var(--muted)' }}>Automatically confirm booking via WA</div></div>
                  <div className="toggle on"/>
                </div>
                <div style={{ display:'flex',alignItems:'center',justifyContent:'space-between' }}>
                  <div><div style={{ fontWeight:600,fontSize:13 }}>Send reminder 1 hour before</div></div>
                  <div className="toggle on"/>
                </div>
                <button className="btn">Save Settings</button>
              </div>
            </div>
            <div className="card">
              <h3>Booking Page Preview</h3>
              <div style={{ background:'linear-gradient(135deg,#0f172a,#1e293b)',borderRadius:'var(--radius-lg)',padding:24,minHeight:320,display:'flex',flexDirection:'column',alignItems:'center',justifyContent:'center',gap:16 }}>
                <div style={{ textAlign:'center' }}>
                  <div style={{ fontSize:24,fontWeight:800,marginBottom:8 }}>Book a Meeting with Us</div>
                  <div style={{ fontSize:13,color:'var(--text-secondary)',maxWidth:240 }}>Choose a time that works for you. We'll confirm via WhatsApp.</div>
                </div>
                <div style={{ display:'grid',gridTemplateColumns:'1fr 1fr',gap:8,width:'100%',maxWidth:280 }}>
                  {SERVICES.map(s=>(
                    <div key={s.id} style={{ background:'rgba(255,255,255,0.05)',borderRadius:10,padding:'12px',border:'1px solid rgba(255,255,255,0.1)',cursor:'pointer',textAlign:'center' }}>
                      <div style={{ fontWeight:600,fontSize:13,marginBottom:2 }}>{s.name}</div>
                      <div style={{ fontSize:11,color:'var(--muted)' }}>{s.duration} min • {s.price===0?'Free':'₹'+s.price}</div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        )}
      </div>

      {showAdd && (
        <div className="modal-backdrop" onClick={()=>setShowAdd(false)}>
          <div className="modal" onClick={e=>e.stopPropagation()}>
            <div className="modal-header">
              <h3 className="modal-title">New Booking</h3>
              <button className="btn btn-ghost btn-icon" onClick={()=>setShowAdd(false)}>✕</button>
            </div>
            <div className="col">
              <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Contact Name *</label><input type="text" placeholder="Full name"/></div>
              <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Phone</label><input type="tel" placeholder="+91 ..."/></div>
              <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Service</label>
                <select>{SERVICES.map(s=><option key={s.id}>{s.name}</option>)}</select></div>
              <div className="grid grid-2">
                <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Date</label><input type="date"/></div>
                <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Time</label>
                  <select>{SLOTS.map(s=><option key={s}>{s}</option>)}</select></div>
              </div>
              <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Assign Agent</label>
                <select><option>Auto-assign</option><option>Priya</option><option>Rahul</option></select></div>
            </div>
            <div className="modal-footer">
              <button className="btn btn-secondary" onClick={()=>setShowAdd(false)}>Cancel</button>
              <button className="btn" onClick={()=>setShowAdd(false)}>Create Booking</button>
            </div>
          </div>
        </div>
      )}
    </Layout>
  )
}
