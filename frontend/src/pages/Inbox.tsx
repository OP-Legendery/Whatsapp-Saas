import { useState, useRef, useEffect } from 'react'
import { Search, Send, Paperclip, Smile, Bot, Phone, Video, MoreVertical, Tag, User, Clock, ChevronDown, Mic, Image, FileText, X, CheckCheck, Check, Star, Archive, MessageSquare, Sparkles } from 'lucide-react'
import api from '../api/client'

const CANNED = [
  { shortcut: '/hi', body: 'Hello! Thank you for reaching out to us. How can I help you today?' },
  { shortcut: '/hours', body: 'Our business hours are Monday–Friday, 9am–6pm IST. Saturday 10am–2pm.' },
  { shortcut: '/price', body: 'Our pricing starts from ₹999/month. I can send you a detailed brochure if you\'d like!' },
  { shortcut: '/thanks', body: 'Thank you for your patience! Is there anything else I can help you with?' },
  { shortcut: '/wait', body: 'Please hold on for a moment while I check on this for you. 🙏' },
]

type ContactProfile = {
  id: number
  name: string
  phone: string
  tag: string
  unread: number
  msgs: { id: number; dir: 'in' | 'out'; text: string; time: string; status: string }[]
  // Profile fields rendered in the right panel — must vary per contact.
  leadScore: number
  leadEmoji: string
  firstContact: string
  sentiment: { emoji: string; label: 'Positive' | 'Neutral' | 'Negative' }
  language: string
  channel: string
  labels: string[]
}

const CONTACTS: ContactProfile[] = [
  { id:1, name:'Priya Sharma', phone:'+91 98765 43210', tag:'Hot Lead', unread:1,
    leadScore:92, leadEmoji:'🔥', firstContact:'Apr 12, 2025',
    sentiment:{ emoji:'😊', label:'Positive' }, language:'English', channel:'WhatsApp',
    labels:['Hot Lead','Interested','Premium'],
    msgs:[
      { id:1, dir:'in', text:'Hi, I saw your WhatsApp bot demo online. Very impressive!', time:'10:12 AM', status:'read' },
      { id:2, dir:'out', text:'Thank you! Would you like to schedule a demo call?', time:'10:13 AM', status:'read' },
      { id:3, dir:'in', text:'Yes please! I\'d like to see how the flow builder works', time:'10:14 AM', status:'read' },
      { id:4, dir:'in', text:'Yes I\'d like to book the premium slot', time:'10:18 AM', status:'delivered' },
    ],
  },
  { id:2, name:'Rahul Mehta', phone:'+91 87654 32109', tag:'New', unread:0,
    leadScore:41, leadEmoji:'❄️', firstContact:'Apr 27, 2025',
    sentiment:{ emoji:'😐', label:'Neutral' }, language:'English', channel:'WhatsApp',
    labels:['New','Inquiry'],
    msgs:[
      { id:1, dir:'in', text:'What are your business hours?', time:'9:45 AM', status:'delivered' },
      { id:2, dir:'out', text:'Our business hours are Mon-Fri 9am-6pm IST 🕐', time:'9:46 AM', status:'read' },
    ],
  },
  { id:3, name:'Anita Singh', phone:'+91 76543 21098', tag:'Customer', unread:0,
    leadScore:78, leadEmoji:'⚡', firstContact:'Mar 28, 2025',
    sentiment:{ emoji:'😊', label:'Positive' }, language:'English', channel:'WhatsApp',
    labels:['Customer','Repeat','Paid'],
    msgs:[
      { id:1, dir:'out', text:'Hi Anita! Your booking is confirmed for tomorrow 3pm ✅', time:'Yesterday', status:'read' },
      { id:2, dir:'in', text:'Payment done, please confirm', time:'8:30 AM', status:'delivered' },
      { id:3, dir:'out', text:'Confirmed! Payment of ₹2,500 received. See you tomorrow! 🎉', time:'8:35 AM', status:'read' },
    ],
  },
  { id:4, name:'Dev Kumar', phone:'+91 65432 10987', tag:'Follow-up', unread:2,
    leadScore:55, leadEmoji:'⚡', firstContact:'Apr 18, 2025',
    sentiment:{ emoji:'😐', label:'Neutral' }, language:'English', channel:'WhatsApp',
    labels:['Follow-up','Booked'],
    msgs:[
      { id:1, dir:'in', text:'Can I reschedule tomorrow\'s appointment?', time:'Yesterday', status:'read' },
      { id:2, dir:'out', text:'Sure! What time works for you?', time:'Yesterday', status:'read' },
      { id:3, dir:'in', text:'Maybe Thursday 4pm?', time:'Yesterday', status:'delivered' },
    ],
  },
  { id:5, name:'Meena Gupta', phone:'+91 54321 09876', tag:'Customer', unread:1,
    leadScore:18, leadEmoji:'❄️', firstContact:'Feb 02, 2025',
    sentiment:{ emoji:'😐', label:'Neutral' }, language:'Hindi', channel:'WhatsApp',
    labels:['Customer','Cold'],
    msgs:[
      { id:1, dir:'in', text:'Product catalog please', time:'2h ago', status:'delivered' },
    ],
  },
]

const FALLBACK_SUGGESTIONS = [
  'I\'d be happy to help — what specifically would you like to know more about?',
  'Thanks for reaching out! Could you share a bit more context so I can give you the best answer?',
  'Got it — let me check on that and get back to you in a minute.',
]

export default function InboxPage() {
  const [selected, setSelected] = useState(CONTACTS[0])
  const [input, setInput] = useState('')
  const [messages, setMessages] = useState<Record<number, any[]>>(() => Object.fromEntries(CONTACTS.map(c => [c.id, c.msgs])))
  const [showCanned, setShowCanned] = useState(false)
  const [showAI, setShowAI] = useState(false)
  const [aiLoading, setAiLoading] = useState(false)
  const [aiSuggestions, setAiSuggestions] = useState<string[]>(FALLBACK_SUGGESTIONS)
  const [aiSummary, setAiSummary] = useState('')
  const [aiSummaryLoading, setAiSummaryLoading] = useState(false)
  const [aiError, setAiError] = useState('')
  const [activeTab, setActiveTab] = useState<'all'|'unread'|'mine'>('all')
  const [search, setSearch] = useState('')
  const endRef = useRef<HTMLDivElement>(null)

  useEffect(() => { endRef.current?.scrollIntoView({ behavior:'smooth' }) }, [selected?.id, messages])

  function sendMsg(text?: string) {
    const body = (text || input).trim()
    if (!body) return
    const newMsg = { id: Date.now(), dir:'out', text:body, time:'now', status:'sent' }
    setMessages(m => ({ ...m, [selected.id]: [...(m[selected.id] || []), newMsg] }))
    setInput('')
    setShowCanned(false)
    setTimeout(() => {
      setMessages(m => ({ ...m, [selected.id]: m[selected.id].map(x => x.id === newMsg.id ? {...x, status:'delivered'} : x) }))
    }, 1200)
  }

  function handleKey(e: any) {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendMsg() }
    if (input.startsWith('/')) setShowCanned(true)
    else setShowCanned(false)
  }

  async function getAISuggestions() {
    setAiLoading(true)
    setShowAI(true)
    setAiError('')
    try {
      const history = (messages[selected.id] || selected.msgs).map((m: any) => ({
        role: m.dir === 'in' ? 'user' : 'assistant',
        content: m.text,
      }))
      const r = await api.post<{ reply: string }>('/llm/draft-reply', {
        history,
        contact_name: selected.name,
        tone: 'friendly',
      })
      setAiSuggestions([r.data.reply, ...FALLBACK_SUGGESTIONS.slice(0, 2)])
    } catch (e: any) {
      setAiError(e?.data?.detail || 'No AI key configured. Add one in Settings → AI Keys.')
      setAiSuggestions(FALLBACK_SUGGESTIONS)
    } finally {
      setAiLoading(false)
    }
  }

  async function summariseConversation() {
    setAiSummaryLoading(true)
    setAiError('')
    try {
      const history = (messages[selected.id] || selected.msgs).map((m: any) => ({
        role: m.dir === 'in' ? 'user' : 'assistant',
        content: m.text,
      }))
      const r = await api.post<{ summary: string }>('/llm/summarise', { history })
      setAiSummary(r.data.summary)
    } catch (e: any) {
      setAiError(e?.data?.detail || 'Add an AI key in Settings → AI Keys to enable.')
      setAiSummary('')
    } finally {
      setAiSummaryLoading(false)
    }
  }

  const filtered = CONTACTS.filter(c => {
    const matchSearch = c.name.toLowerCase().includes(search.toLowerCase())
    if (activeTab === 'unread') return matchSearch && c.unread > 0
    return matchSearch
  })

  const msgs = messages[selected?.id] || []
  const statusIcon = (s: string) => s === 'read' ? <CheckCheck size={12} color="var(--accent)"/> : s === 'delivered' ? <CheckCheck size={12} color="var(--muted)"/> : <Check size={12} color="var(--muted)"/>

  return (
    <div className="inbox-layout">
      {/* Conversation List */}
      <div className="inbox-list">
        <div className="inbox-list-header">
          <div className="row-between" style={{ marginBottom:10 }}>
            <h3 style={{ margin:0 }}>Inbox</h3>
            <span className="badge blue">12 open</span>
          </div>
          <div className="row" style={{ gap:4, marginBottom:10 }}>
            {(['all','unread','mine'] as const).map(t => (
              <button key={t} className={`btn btn-xs ${activeTab===t?'':'btn-ghost'}`} onClick={() => setActiveTab(t)}
                style={{ textTransform:'capitalize', ...(activeTab===t?{}:{color:'var(--muted)'}) }}>
                {t}
              </button>
            ))}
          </div>
          <div style={{ position:'relative' }}>
            <Search size={14} style={{ position:'absolute',left:9,top:'50%',transform:'translateY(-50%)',color:'var(--muted)' }}/>
            <input type="search" placeholder="Search conversations..." value={search} onChange={e=>setSearch(e.target.value)} style={{ paddingLeft:30,fontSize:13 }}/>
          </div>
        </div>
        <div style={{ flex:1, overflowY:'auto' }}>
          {filtered.map(c => (
            <div key={c.id} className={`inbox-thread-item${selected?.id===c.id?' active':''}`} onClick={() => setSelected(c)}>
              <div style={{ display:'flex',alignItems:'center',gap:10 }}>
                <div className="avatar sm" style={{ background:`hsl(${c.id*55},60%,45%)`,flexShrink:0 }}>{c.name[0]}</div>
                <div style={{ flex:1,minWidth:0 }}>
                  <div style={{ display:'flex',justifyContent:'space-between',alignItems:'center' }}>
                    <span className="inbox-thread-name">{c.name}</span>
                    <div style={{ display:'flex',alignItems:'center',gap:6 }}>
                      {c.unread > 0 && <span className="inbox-thread-unread">{c.unread}</span>}
                      <span className="inbox-thread-time">{c.msgs[c.msgs.length-1]?.time}</span>
                    </div>
                  </div>
                  <div className="inbox-thread-preview">{c.msgs[c.msgs.length-1]?.text}</div>
                  <span className="badge gray" style={{ fontSize:10,marginTop:4 }}>{c.tag}</span>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Chat Area */}
      <div className="inbox-chat">
        {selected ? (
          <>
            <div className="inbox-chat-header">
              <div style={{ display:'flex',alignItems:'center',gap:12 }}>
                <div className="avatar" style={{ background:`hsl(${selected.id*55},60%,45%)` }}>{selected.name[0]}</div>
                <div>
                  <div style={{ fontWeight:700,fontSize:14 }}>{selected.name}</div>
                  <div style={{ display:'flex',alignItems:'center',gap:6 }}>
                    <span className="dot green"/>
                    <span style={{ fontSize:11,color:'var(--muted)' }}>Active now · {selected.phone}</span>
                  </div>
                </div>
              </div>
              <div style={{ display:'flex',gap:6 }}>
                <button className="btn btn-secondary btn-icon btn-sm"><Phone size={14}/></button>
                <button className="btn btn-secondary btn-icon btn-sm"><Video size={14}/></button>
                <button className="btn btn-secondary btn-icon btn-sm"><Archive size={14}/></button>
                <button className="btn btn-secondary btn-icon btn-sm"><MoreVertical size={14}/></button>
              </div>
            </div>

            <div className="inbox-messages">
              <div style={{ textAlign:'center',fontSize:11,color:'var(--muted)',marginBottom:8 }}>Today</div>
              {msgs.map((m: any) => (
                <div key={m.id} className={`msg ${m.dir==='in'?'inbound':'outbound'}`}>
                  <div className="msg-bubble">{m.text}</div>
                  <div className="msg-time" style={{ display:'flex',alignItems:'center',gap:4,justifyContent:m.dir==='out'?'flex-end':'flex-start' }}>
                    {m.time} {m.dir==='out' && statusIcon(m.status)}
                  </div>
                </div>
              ))}
              <div ref={endRef}/>
            </div>

            {/* AI Suggestions */}
            {showAI && (
              <div style={{ padding:'10px 20px',borderTop:'1px solid var(--border)',background:'rgba(139,92,246,0.05)' }}>
                <div style={{ display:'flex',alignItems:'center',gap:6,marginBottom:8 }}>
                  <Bot size={13} color="var(--purple)"/>
                  <span style={{ fontSize:12,fontWeight:600,color:'var(--purple)' }}>AI Suggestions</span>
                  <button className="btn btn-ghost btn-xs" style={{ marginLeft:'auto' }} onClick={()=>setShowAI(false)}><X size={12}/></button>
                </div>
                {aiLoading ? (
                  <div style={{ display:'flex',gap:8 }}>
                    {[80,120,100].map((w,i) => <div key={i} className="skeleton" style={{ height:32,width:w }}/>)}
                  </div>
                ) : (
                  <>
                    {aiError && (
                      <div style={{ fontSize:11,color:'#fca5a5',marginBottom:6 }}>{aiError}</div>
                    )}
                    <div style={{ display:'flex',flexDirection:'column',gap:6 }}>
                      {aiSuggestions.map((s,i) => (
                        <div key={i} className="ai-suggestion" onClick={() => { setInput(s); setShowAI(false) }}>{s}</div>
                      ))}
                    </div>
                  </>
                )}
              </div>
            )}

            {/* Canned Replies Dropdown */}
            {showCanned && (
              <div style={{ padding:'8px 20px',borderTop:'1px solid var(--border)',background:'var(--panel-2)' }}>
                <div style={{ fontSize:11,color:'var(--muted)',marginBottom:6 }}>Canned replies</div>
                {CANNED.filter(c => c.shortcut.includes(input.substring(0,6)) || input=='/').map((c, i) => (
                  <div key={i} style={{ display:'flex',gap:12,padding:'7px 10px',borderRadius:'var(--radius)',cursor:'pointer',transition:'background 0.1s' }}
                    onMouseOver={e=>(e.currentTarget.style.background='var(--panel-hover)')}
                    onMouseOut={e=>(e.currentTarget.style.background='')}
                    onClick={() => { setInput(c.body); setShowCanned(false) }}>
                    <code style={{ flexShrink:0 }}>{c.shortcut}</code>
                    <span style={{ fontSize:12,color:'var(--text-secondary)',overflow:'hidden',textOverflow:'ellipsis',whiteSpace:'nowrap' }}>{c.body}</span>
                  </div>
                ))}
              </div>
            )}

            {/* Input */}
            <div className="inbox-input-area">
              <div style={{ display:'flex',gap:8,marginBottom:8 }}>
                <button className="btn btn-secondary btn-sm" onClick={getAISuggestions} style={{ fontSize:12 }}>
                  <Bot size={13} color="var(--purple)"/> AI Reply
                </button>
                <button className="btn btn-secondary btn-sm" onClick={()=>setShowCanned(!showCanned)}>
                  <MessageSquare size={13}/>  Canned
                </button>
                <button className="btn btn-secondary btn-icon btn-sm"><Paperclip size={13}/></button>
                <button className="btn btn-secondary btn-icon btn-sm"><Image size={13}/></button>
                <button className="btn btn-secondary btn-icon btn-sm"><Mic size={13}/></button>
              </div>
              <div style={{ display:'flex',gap:8 }}>
                <textarea
                  rows={2}
                  placeholder="Type a message... (Enter to send, / for canned replies)"
                  value={input}
                  onChange={e=>setInput(e.target.value)}
                  onKeyDown={handleKey}
                  style={{ flex:1,resize:'none',minHeight:'auto' }}
                />
                <button className="btn btn-icon" onClick={()=>sendMsg()} style={{ alignSelf:'flex-end',height:40 }}>
                  <Send size={16}/>
                </button>
              </div>
            </div>
          </>
        ) : (
          <div className="empty"><div className="empty-icon">💬</div><div className="empty-title">Select a conversation</div></div>
        )}
      </div>

      {/* Contact Info Sidebar */}
      {selected && (
        <div className="inbox-sidebar">
          <div style={{ textAlign:'center',marginBottom:16 }}>
            <div className="avatar xl" style={{ margin:'0 auto 10px',background:`hsl(${selected.id*55},60%,45%)` }}>{selected.name[0]}</div>
            <div style={{ fontWeight:700,fontSize:15 }}>{selected.name}</div>
            <div style={{ fontSize:12,color:'var(--muted)',marginTop:2 }}>{selected.phone}</div>
            <span className="badge blue" style={{ marginTop:8 }}>{selected.tag}</span>
          </div>
          <div className="divider"/>

          {/* AI Co-pilot summary */}
          <div style={{ marginBottom:14 }}>
            <div style={{ display:'flex',alignItems:'center',gap:6,marginBottom:8 }}>
              <Sparkles size={14} color="var(--purple)"/>
              <span style={{ fontWeight:600,fontSize:12,color:'var(--purple)',textTransform:'uppercase',letterSpacing:'0.5px' }}>AI Co-pilot</span>
            </div>
            <button className="btn btn-secondary btn-sm" onClick={summariseConversation} disabled={aiSummaryLoading} style={{ width:'100%',justifyContent:'center',fontSize:12,marginBottom:8 }}>
              {aiSummaryLoading ? 'Summarising…' : '✨ Summarise conversation'}
            </button>
            {aiSummary && (
              <div style={{ fontSize:12,padding:'10px 12px',background:'rgba(139,92,246,0.06)',border:'1px solid rgba(139,92,246,0.18)',borderRadius:8,whiteSpace:'pre-wrap',lineHeight:1.5 }}>
                {aiSummary}
              </div>
            )}
            {aiError && !aiSummary && (
              <div style={{ fontSize:11,color:'#fca5a5',marginTop:4 }}>{aiError}</div>
            )}
          </div>
          <div className="divider"/>

          {[
            { label:'Lead Score',     value:`${selected.leadScore}/100 ${selected.leadEmoji}` },
            { label:'First contact',  value: selected.firstContact },
            { label:'Total messages', value:`${msgs.length}` },
            { label:'Sentiment',      value:`${selected.sentiment.emoji} ${selected.sentiment.label}` },
            { label:'Language',       value: selected.language },
            { label:'Channel',        value: selected.channel },
          ].map((f,i) => (
            <div key={i} style={{ display:'flex',justifyContent:'space-between',padding:'8px 0',borderBottom:'1px solid var(--border)',fontSize:13 }}>
              <span style={{ color:'var(--muted)' }}>{f.label}</span>
              <span style={{ fontWeight:500 }}>{f.value}</span>
            </div>
          ))}
          <div style={{ marginTop:16 }}>
            <div style={{ fontWeight:600,fontSize:12,color:'var(--muted)',marginBottom:8,textTransform:'uppercase',letterSpacing:'0.5px' }}>Labels</div>
            <div style={{ display:'flex',flexWrap:'wrap',gap:6 }}>
              {selected.labels.map(t => <span key={t} className="tag">{t}</span>)}
              <button className="btn btn-ghost btn-xs">+ Add</button>
            </div>
          </div>
          <div style={{ marginTop:16 }}>
            <div style={{ fontWeight:600,fontSize:12,color:'var(--muted)',marginBottom:8,textTransform:'uppercase',letterSpacing:'0.5px' }}>Internal Notes</div>
            <textarea placeholder="Add a note (not visible to customer)..." rows={3} style={{ fontSize:12 }}/>
            <button className="btn btn-secondary btn-sm" style={{ marginTop:8,width:'100%' }}>Save Note</button>
          </div>
          <div style={{ marginTop:16 }}>
            <div style={{ fontWeight:600,fontSize:12,color:'var(--muted)',marginBottom:8,textTransform:'uppercase',letterSpacing:'0.5px' }}>Quick Actions</div>
            <div style={{ display:'flex',flexDirection:'column',gap:6 }}>
              <button className="btn btn-secondary btn-sm w-full">📅 Book Appointment</button>
              <button className="btn btn-secondary btn-sm w-full">💳 Send Payment Link</button>
              <button className="btn btn-secondary btn-sm w-full">🤖 Start Bot Flow</button>
              <button className="btn btn-danger btn-sm w-full">🚫 Block Contact</button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
