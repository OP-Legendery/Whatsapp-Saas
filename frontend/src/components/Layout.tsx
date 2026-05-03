import { useState, useEffect, useCallback, useRef, createContext, useContext } from 'react'
import { NavLink, useNavigate } from 'react-router-dom'
import {
  LayoutDashboard, Inbox, GitBranch, Users, Settings, LogOut,
  Kanban, MessageSquare, FlaskConical, Zap, Star, Building2,
  Target, BookOpen, Droplets, BarChart3, Shield, Rocket,
  CreditCard, CalendarDays, Gem, Bot, Workflow, TrendingUp,
  Search, Bell, Command, X, Menu, ChevronRight,
} from 'lucide-react'
import { setApiKey } from '../api/client'

// ── Toast Context ────────────────────────────────────────────────
type ToastType = { id: number; type: 'success'|'error'|'info'; title: string; msg?: string }
const ToastCtx = createContext<(t: Omit<ToastType,'id'>)=>void>(()=>{})
export const useToast = () => useContext(ToastCtx)

// ── Command palette data ─────────────────────────────────────────
const CMD_ITEMS = [
  { group:'Navigate', icon:'📊', label:'Dashboard',       sub:'Overview & KPIs',         href:'/dashboard',        kbd:'G D' },
  { group:'Navigate', icon:'💬', label:'Agent Inbox',     sub:'Conversations',            href:'/inbox',            kbd:'G I' },
  { group:'Navigate', icon:'🤖', label:'AI Assistant',    sub:'Chat with your AI',        href:'/ai-assistant',     kbd:'' },
  { group:'Navigate', icon:'⚡', label:'Automations',    sub:'Build automation rules',   href:'/automations',      kbd:'' },
  { group:'Navigate', icon:'💰', label:'Revenue',         sub:'Revenue intelligence',     href:'/revenue-intelligence', kbd:'' },
  { group:'Navigate', icon:'🎯', label:'Lead Scorer',     sub:'Scored leads',             href:'/lead-scorer',      kbd:'' },
  { group:'Navigate', icon:'📣', label:'Broadcast',       sub:'Send campaigns',           href:'/templates',        kbd:'' },
  { group:'Navigate', icon:'🔀', label:'Flow Builder',    sub:'Build chatbot flows',      href:'/flows',            kbd:'' },
  { group:'Navigate', icon:'📅', label:'Booking',         sub:'Appointment management',   href:'/booking',          kbd:'' },
  { group:'Navigate', icon:'🏢', label:'Agency',          sub:'Multi-client management',  href:'/agency',           kbd:'' },
  { group:'Actions',  icon:'✨', label:'New Broadcast',   sub:'Send a WhatsApp campaign', href:'/templates',        kbd:'' },
  { group:'Actions',  icon:'👤', label:'Add Contact',     sub:'Add to CRM',               href:'/contacts',         kbd:'' },
  { group:'Actions',  icon:'⚙️', label:'Settings',        sub:'Platform config',          href:'/settings',         kbd:'' },
]

// ── Notification feed ────────────────────────────────────────────
const DEMO_NOTIFS = [
  { id:1, icon:'💬', title:'New message', msg:'Rahul Sharma: "When will my order arrive?"', time:'2m ago', unread:true },
  { id:2, icon:'🎯', title:'Hot lead alert', msg:'New A-grade lead scored: Priya Patel', time:'15m ago', unread:true },
  { id:3, icon:'✅', title:'Broadcast complete', msg:'"Diwali Sale" sent to 1,243 contacts', time:'1h ago', unread:false },
  { id:4, icon:'⚡', title:'Automation triggered', msg:'Welcome flow sent to 3 new contacts', time:'2h ago', unread:false },
]

export default function Layout({ children }: { children: React.ReactNode }) {
  const navigate   = useNavigate()
  const [cmdOpen,  setCmdOpen]  = useState(false)
  const [cmdQ,     setCmdQ]     = useState('')
  const [cmdIdx,   setCmdIdx]   = useState(0)
  const [toasts,   setToasts]   = useState<ToastType[]>([])
  const [notifOpen,setNotifOpen]= useState(false)
  const [sideOpen, setSideOpen] = useState(false)
  const [unread]                = useState(2)
  const cmdRef = useRef<HTMLInputElement>(null)

  // Global keyboard shortcuts
  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if ((e.metaKey||e.ctrlKey) && e.key==='k') { e.preventDefault(); setCmdOpen(o=>!o); setCmdQ(''); setCmdIdx(0) }
      if (e.key==='Escape') { setCmdOpen(false); setNotifOpen(false) }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  useEffect(() => { if (cmdOpen) setTimeout(()=>cmdRef.current?.focus(),50) }, [cmdOpen])

  const filtered = CMD_ITEMS.filter(i =>
    !cmdQ || i.label.toLowerCase().includes(cmdQ.toLowerCase()) || i.sub.toLowerCase().includes(cmdQ.toLowerCase())
  )

  function runCmd(item: typeof CMD_ITEMS[0]) {
    setCmdOpen(false)
    navigate(item.href)
  }

  function onCmdKey(e: React.KeyboardEvent) {
    if (e.key==='ArrowDown') { e.preventDefault(); setCmdIdx(i=>Math.min(i+1,filtered.length-1)) }
    if (e.key==='ArrowUp')   { e.preventDefault(); setCmdIdx(i=>Math.max(i-1,0)) }
    if (e.key==='Enter' && filtered[cmdIdx]) runCmd(filtered[cmdIdx])
  }

  const addToast = useCallback((t: Omit<ToastType,'id'>) => {
    const id = Date.now()
    setToasts(ts=>[...ts,{...t,id}])
    setTimeout(()=>setToasts(ts=>ts.filter(x=>x.id!==id)),5000)
  },[])

  function logout() { setApiKey(''); navigate('/login') }

  const grouped = filtered.reduce((acc,item)=>{
    ;(acc[item.group]??=[]).push(item); return acc
  },{} as Record<string,typeof CMD_ITEMS>)

  return (
    <ToastCtx.Provider value={addToast}>
      <div className="layout">
        {/* Sidebar */}
        <nav className={`sidebar${sideOpen?' open':''}`}>
          <div className="sidebar-logo">🤖 BotSphere AI</div>

          <div className="sidebar-section">CORE</div>
          <NavLink to="/dashboard" onClick={()=>setSideOpen(false)} className={({isActive})=>isActive?'active':''}><LayoutDashboard size={14}/>Dashboard</NavLink>
          <NavLink to="/inbox" onClick={()=>setSideOpen(false)}        className={({isActive})=>isActive?'active':''}><Inbox size={14}/>Agent Inbox<span className="badge-count">3</span></NavLink>
          <NavLink to="/pipeline" onClick={()=>setSideOpen(false)}     className={({isActive})=>isActive?'active':''}><Kanban size={14}/>Pipeline</NavLink>
          <NavLink to="/contacts" onClick={()=>setSideOpen(false)}     className={({isActive})=>isActive?'active':''}><Users size={14}/>Contacts</NavLink>

          <div className="sidebar-section">AI & AUTOMATION</div>
          <NavLink to="/ai-assistant" onClick={()=>setSideOpen(false)} className={({isActive})=>isActive?'active':''}><Bot size={14}/>AI Assistant<span className="badge-dot"/></NavLink>
          <NavLink to="/automations" onClick={()=>setSideOpen(false)}  className={({isActive})=>isActive?'active':''}><Workflow size={14}/>Automations</NavLink>
          <NavLink to="/flows" onClick={()=>setSideOpen(false)}        className={({isActive})=>isActive?'active':''}><GitBranch size={14}/>Flow Builder</NavLink>
          <NavLink to="/campaigns" onClick={()=>setSideOpen(false)}    className={({isActive})=>isActive?'active':''}><Droplets size={14}/>Drip Campaigns</NavLink>
          <NavLink to="/templates" onClick={()=>setSideOpen(false)}    className={({isActive})=>isActive?'active':''}><MessageSquare size={14}/>Broadcast</NavLink>
          <NavLink to="/booking" onClick={()=>setSideOpen(false)}      className={({isActive})=>isActive?'active':''}><CalendarDays size={14}/>Booking</NavLink>

          <div className="sidebar-section">GROWTH</div>
          <NavLink to="/revenue-intelligence" onClick={()=>setSideOpen(false)} className={({isActive})=>isActive?'active':''}><TrendingUp size={14}/>Revenue Intel</NavLink>
          <NavLink to="/lead-scorer" onClick={()=>setSideOpen(false)}      className={({isActive})=>isActive?'active':''}><Target size={14}/>Lead Scorer</NavLink>
          <NavLink to="/csat" onClick={()=>setSideOpen(false)}             className={({isActive})=>isActive?'active':''}><Star size={14}/>CSAT</NavLink>
          <NavLink to="/template-library" onClick={()=>setSideOpen(false)} className={({isActive})=>isActive?'active':''}><BookOpen size={14}/>Template Library</NavLink>

          <div className="sidebar-section">PLATFORM</div>
          <NavLink to="/onboarding" onClick={()=>setSideOpen(false)}      className={({isActive})=>isActive?'active':''}><Rocket size={14}/>Onboarding</NavLink>
          <NavLink to="/meta-compliance" onClick={()=>setSideOpen(false)} className={({isActive})=>isActive?'active':''}><Shield size={14}/>Meta Compliance</NavLink>
          <NavLink to="/payments" onClick={()=>setSideOpen(false)}        className={({isActive})=>isActive?'active':''}><CreditCard size={14}/>Payments</NavLink>
          <NavLink to="/subscription" onClick={()=>setSideOpen(false)}    className={({isActive})=>isActive?'active':''}><Gem size={14}/>Subscription</NavLink>
          <NavLink to="/agency" onClick={()=>setSideOpen(false)}          className={({isActive})=>isActive?'active':''}><Building2 size={14}/>Agency</NavLink>
          <NavLink to="/integrations" onClick={()=>setSideOpen(false)}    className={({isActive})=>isActive?'active':''}><Zap size={14}/>Integrations</NavLink>
          <NavLink to="/analytics" onClick={()=>setSideOpen(false)}       className={({isActive})=>isActive?'active':''}><BarChart3 size={14}/>Analytics</NavLink>
          <NavLink to="/sandbox" onClick={()=>setSideOpen(false)}         className={({isActive})=>isActive?'active':''}><FlaskConical size={14}/>Sandbox</NavLink>
          <NavLink to="/settings" onClick={()=>setSideOpen(false)}        className={({isActive})=>isActive?'active':''}><Settings size={14}/>Settings</NavLink>

          <div style={{marginTop:'auto',padding:'16px 20px',borderTop:'1px solid var(--border-2)'}}>
            <button className="btn btn-secondary btn-sm" onClick={logout} style={{width:'100%'}}>
              <LogOut size={13}/>Logout
            </button>
          </div>
        </nav>

        {/* Main */}
        <div className="main">
          {/* Topbar */}
          <div className="topbar">
            <button className="btn btn-ghost btn-icon" onClick={()=>setSideOpen(o=>!o)} style={{display:'none'}} id="menu-btn" aria-label="Toggle navigation">
              <Menu size={18}/>
            </button>

            {/* Search / Command */}
            <button
              onClick={()=>{setCmdOpen(true);setCmdQ('');setCmdIdx(0)}}
              aria-label="Open command palette"
              style={{
                display:'flex', alignItems:'center', gap:10, background:'var(--glass)',
                border:'1px solid var(--border-2)', borderRadius:'var(--radius-sm)',
                padding:'7px 14px', color:'var(--text-2)', cursor:'pointer',
                fontSize:13, minWidth:200, transition:'all 0.2s'
              }}
              onMouseEnter={e=>(e.currentTarget.style.borderColor='rgba(99,102,241,0.5)')}
              onMouseLeave={e=>(e.currentTarget.style.borderColor='var(--border-2)')}
            >
              <Search size={14}/> Search anything…
              <span style={{marginLeft:'auto',background:'var(--glass-2)',padding:'1px 6px',borderRadius:4,fontSize:11,border:'1px solid var(--border-2)'}}>⌘K</span>
            </button>

            <div className="topbar-spacer"/>

            {/* Notifications */}
            <div style={{position:'relative'}}>
              <button
                className="btn btn-ghost btn-icon"
                onClick={()=>setNotifOpen(o=>!o)}
                style={{position:'relative'}}
              >
                <Bell size={17}/>
                {unread>0&&<span style={{position:'absolute',top:4,right:4,width:8,height:8,borderRadius:'50%',background:'var(--red)',animation:'pulse 2s infinite'}}/>}
              </button>
              {notifOpen&&(
                <div style={{
                  position:'absolute', right:0, top:'calc(100% + 8px)',
                  width:360, background:'var(--panel-2)', border:'1px solid var(--border-2)',
                  borderRadius:'var(--radius-lg)', boxShadow:'0 20px 60px rgba(0,0,0,0.6)',
                  zIndex:200, animation:'cardIn 0.2s ease',
                }}>
                  <div style={{padding:'14px 16px',borderBottom:'1px solid var(--border-2)',display:'flex',justifyContent:'space-between',alignItems:'center'}}>
                    <span style={{fontWeight:700}}>Notifications</span>
                    <button className="modal-close" onClick={()=>setNotifOpen(false)}><X size={14}/></button>
                  </div>
                  {DEMO_NOTIFS.map(n=>(
                    <div key={n.id} style={{
                      padding:'12px 16px', borderBottom:'1px solid rgba(255,255,255,0.04)',
                      display:'flex', gap:12, alignItems:'flex-start', cursor:'pointer',
                      background:n.unread?'rgba(99,102,241,0.05)':'transparent',
                      transition:'background 0.15s',
                    }}
                    onMouseEnter={e=>(e.currentTarget.style.background='var(--glass)')}
                    onMouseLeave={e=>(e.currentTarget.style.background=n.unread?'rgba(99,102,241,0.05)':'transparent')}
                    >
                      <span style={{fontSize:20}}>{n.icon}</span>
                      <div style={{flex:1}}>
                        <div style={{fontWeight:600,fontSize:13}}>{n.title}{n.unread&&<span style={{marginLeft:6,width:6,height:6,borderRadius:'50%',background:'var(--accent)',display:'inline-block'}}/>}</div>
                        <div style={{color:'var(--text-2)',fontSize:12,marginTop:2}}>{n.msg}</div>
                        <div style={{color:'var(--muted)',fontSize:11,marginTop:4}}>{n.time}</div>
                      </div>
                    </div>
                  ))}
                  <div style={{padding:'10px 16px',textAlign:'center'}}>
                    <button type="button" onClick={() => navigate('/inbox')} style={{fontSize:12,color:'var(--accent)',background:'none',border:'none',padding:0,cursor:'pointer'}}>View all in Inbox <ChevronRight size={12} style={{verticalAlign:'middle'}}/></button>
                  </div>
                </div>
              )}
            </div>

            {/* User */}
            <div style={{display:'flex',alignItems:'center',gap:10,padding:'4px 10px',background:'var(--glass)',borderRadius:'var(--radius-sm)',border:'1px solid var(--border-2)'}}>
              <div className="avatar sm" style={{fontSize:11}}>A</div>
              <div>
                <div style={{fontSize:12,fontWeight:700}}>Admin</div>
                <div style={{fontSize:10,color:'var(--muted)'}}>Super Admin</div>
              </div>
            </div>
          </div>

          <div className="main-content">
            <div className="content">{children}</div>
          </div>
        </div>

        {/* Command Palette */}
        {cmdOpen&&(
          <div className="cmd-overlay" onClick={()=>setCmdOpen(false)}>
            <div className="cmd-palette" onClick={e=>e.stopPropagation()}>
              <div style={{display:'flex',alignItems:'center',gap:10,padding:'0 16px',borderBottom:'1px solid var(--border-2)'}}>
                <Command size={16} style={{color:'var(--muted)',flexShrink:0}}/>
                <input
                  ref={cmdRef}
                  className="cmd-input"
                  style={{padding:'16px 0'}}
                  placeholder="Search pages, actions, contacts…"
                  value={cmdQ}
                  onChange={e=>{setCmdQ(e.target.value);setCmdIdx(0)}}
                  onKeyDown={onCmdKey}
                />
                <button className="modal-close" onClick={()=>setCmdOpen(false)}><X size={14}/></button>
              </div>
              <div className="cmd-results">
                {Object.entries(grouped).map(([group,items])=>(
                  <div key={group}>
                    <div className="cmd-group-label">{group}</div>
                    {items.map((item,gi)=>{
                      const globalIdx = filtered.indexOf(item)
                      return (
                        <div
                          key={item.label}
                          className={`cmd-item${globalIdx===cmdIdx?' active':''}`}
                          onClick={()=>runCmd(item)}
                        >
                          <div className="cmd-icon">{item.icon}</div>
                          <div>
                            <div className="cmd-label">{item.label}</div>
                            <div className="cmd-sub">{item.sub}</div>
                          </div>
                          {item.kbd&&<span className="cmd-kbd">{item.kbd}</span>}
                        </div>
                      )
                    })}
                  </div>
                ))}
                {filtered.length===0&&(
                  <div style={{padding:'32px 20px',textAlign:'center',color:'var(--muted)'}}>No results for "{cmdQ}"</div>
                )}
              </div>
              <div style={{padding:'8px 16px',borderTop:'1px solid var(--border-2)',display:'flex',gap:16,fontSize:11,color:'var(--muted)'}}>
                <span><kbd style={{background:'var(--glass-2)',padding:'1px 5px',borderRadius:4,border:'1px solid var(--border-2)'}}>↑↓</kbd> navigate</span>
                <span><kbd style={{background:'var(--glass-2)',padding:'1px 5px',borderRadius:4,border:'1px solid var(--border-2)'}}>↵</kbd> select</span>
                <span><kbd style={{background:'var(--glass-2)',padding:'1px 5px',borderRadius:4,border:'1px solid var(--border-2)'}}>Esc</kbd> close</span>
              </div>
            </div>
          </div>
        )}

        {/* Toast container */}
        <div className="toast-container">
          {toasts.map(t=>(
            <div key={t.id} className={`toast ${t.type}`}>
              <span className="toast-icon">{t.type==='success'?'✅':t.type==='error'?'❌':'💡'}</span>
              <div>
                <div className="toast-title">{t.title}</div>
                {t.msg&&<div className="toast-msg">{t.msg}</div>}
              </div>
              <button className="toast-close" onClick={()=>setToasts(ts=>ts.filter(x=>x.id!==t.id))}><X size={13}/></button>
            </div>
          ))}
        </div>
      </div>
    </ToastCtx.Provider>
  )
}
