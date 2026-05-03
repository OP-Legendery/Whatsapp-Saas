import { useState, useRef, useEffect } from 'react'
import Layout from '../components/Layout'

const FLOWS = [
  { id:'f1', name:'Welcome Flow',       desc:'Greet new customers with options' },
  { id:'f2', name:'Order Support',      desc:'Handle order queries' },
  { id:'f3', name:'Lead Qualification', desc:'Qualify and score leads' },
  { id:'f4', name:'Booking Flow',       desc:'Schedule appointments' },
]

const BOT_RESPONSES: Record<string,string[]> = {
  hi: ['👋 Hello! Welcome to BotSphere AI Demo. How can I help you today?\n\n1️⃣ Place an Order\n2️⃣ Track Order\n3️⃣ Get Support\n4️⃣ Talk to Agent'],
  hello: ['👋 Hello! Welcome to BotSphere AI Demo. How can I help you today?\n\n1️⃣ Place an Order\n2️⃣ Track Order\n3️⃣ Get Support\n4️⃣ Talk to Agent'],
  '1': ['🛍️ Great! What product are you looking for?\n\nType a product name or browse our catalog:'],
  '2': ['🔍 Please enter your Order ID (e.g., ORD-12345):'],
  '3': ['🛟 I\'m here to help! What\'s the issue?\n\n1. Payment problem\n2. Delivery issue\n3. Product query\n4. Refund request'],
  '4': ['🙋 Connecting you to a live agent...\n\n⏱ Estimated wait: 2 minutes'],
  order: ['📦 I can help you place an order! What product are you interested in?\n\nWe have:\n• Pro Plan — ₹5,000/mo\n• Growth Plan — ₹2,500/mo\n• Starter — ₹999/mo'],
  price: ['💰 Here are our current pricing plans:\n\n🥉 Starter — ₹999/mo\n🥈 Growth — ₹2,500/mo\n🥇 Pro — ₹5,000/mo\n💎 Enterprise — Custom\n\nReply with a plan name to get started!'],
  pro: ['🥇 *Pro Plan — ₹5,000/mo*\n\n✅ Unlimited contacts\n✅ 50,000 messages/mo\n✅ AI suggestions\n✅ All integrations\n✅ Priority support\n\nReady to upgrade? Reply YES!'],
  yes: ['🎉 Awesome! Let me create your payment link...\n\n💳 Pay ₹5,000: https://pay.botsphere.ai/demo\n\nYour account will be activated instantly!'],
  refund: ['💸 I\'ll process your refund request right away!\n\nOrder ID: Please provide your order ID'],
  thanks: ['😊 You\'re welcome! Is there anything else I can help you with?\n\nReply *MENU* to see all options.'],
  menu: ['📋 Main Menu:\n\n1️⃣ Place Order\n2️⃣ Track Order\n3️⃣ Support\n4️⃣ Pricing\n5️⃣ Talk to Human'],
  default: [
    '🤖 I understood your message! Let me help you with that...',
    '💬 Thanks for your message! For the best help, try:\n• Type *MENU* for all options\n• Type *PRICE* for pricing\n• Type *ORDER* to buy',
    '🔍 I\'m analyzing your request... \n\nCould you be more specific? You can also type *HELP* for a list of commands.',
  ]
}

function getBotReply(msg: string): string {
  const lower = msg.toLowerCase().trim()
  for (const key of Object.keys(BOT_RESPONSES)) {
    if (key !== 'default' && lower.includes(key)) {
      const responses = BOT_RESPONSES[key]
      return responses[Math.floor(Math.random() * responses.length)]
    }
  }
  const defaults = BOT_RESPONSES.default
  return defaults[Math.floor(Math.random() * defaults.length)]
}

interface Msg { id:number; from:'user'|'bot'; text:string; time:string; status?:string }

export default function Sandbox() {
  const [msgs, setMsgs]         = useState<Msg[]>([
    { id:1, from:'bot', text:'👋 Welcome to the BotSphere AI Sandbox! This is a live preview of your bot.\n\nType anything to test your flow — no real WhatsApp credits are used here.', time:'10:00' }
  ])
  const [input, setInput]       = useState('')
  const [flow, setFlow]         = useState('f1')
  const [typing, setTyping]     = useState(false)
  const [phone, setPhone]       = useState('+91 98765 43210')
  const [logView, setLogView]   = useState(false)
  const [logs, setLogs]         = useState<string[]>(['[10:00] Sandbox session started', '[10:00] Flow: Welcome Flow loaded'])
  const bottomRef               = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior:'smooth' })
  }, [msgs, typing])

  function send() {
    if (!input.trim()) return
    const userMsg: Msg = { id: Date.now(), from:'user', text:input, time:new Date().toLocaleTimeString('en-IN',{hour:'2-digit',minute:'2-digit'}), status:'sent' }
    setMsgs(m => [...m, userMsg])
    const userInput = input
    setInput('')
    setLogs(l => [...l, `[${userMsg.time}] USER: ${userInput}`])

    setTyping(true)
    setTimeout(() => {
      const reply = getBotReply(userInput)
      const botMsg: Msg = { id: Date.now()+1, from:'bot', text:reply, time:new Date().toLocaleTimeString('en-IN',{hour:'2-digit',minute:'2-digit'}) }
      setMsgs(m => [...m, botMsg])
      setLogs(l => [...l, `[${botMsg.time}] BOT: ${reply.slice(0,60)}…`])
      setTyping(false)
    }, 800 + Math.random() * 700)
  }

  function resetChat() {
    setMsgs([{ id:1, from:'bot', text:'👋 Chat reset! Start testing your flow again.', time:new Date().toLocaleTimeString('en-IN',{hour:'2-digit',minute:'2-digit'}) }])
    setLogs(l => [...l, '--- Chat reset ---'])
  }

  return (
    <Layout>
      <div style={{ display:'flex', justifyContent:'space-between', alignItems:'center', marginBottom:16 }}>
        <div>
          <h1 style={{ margin:0 }}>🧪 Sandbox</h1>
          <div style={{ color:'#64748b', fontSize:12 }}>Test your bot without burning real WhatsApp credits</div>
        </div>
        <div style={{ display:'flex', gap:8 }}>
          <button className="btn btn-sm btn-secondary" onClick={()=>setLogView(!logView)}>📋 {logView?'Hide':'Show'} Logs</button>
          <button className="btn btn-sm btn-secondary" onClick={resetChat}>🔄 Reset</button>
        </div>
      </div>

      <div style={{ display:'grid', gridTemplateColumns:'240px 1fr'+(logView?' 260px':''), gap:16, height:'calc(100vh-220px)' }}>
        {/* Config panel */}
        <div style={{ display:'flex', flexDirection:'column', gap:12 }}>
          <div className="card">
            <div style={{ fontWeight:700, fontSize:12, color:'#64748b', marginBottom:10 }}>TEST SETTINGS</div>

            <label style={{ fontSize:11, color:'#64748b', display:'block', marginBottom:4 }}>Test Flow</label>
            <select value={flow} onChange={e=>setFlow(e.target.value)} style={{ marginBottom:12 }}>
              {FLOWS.map(f => <option key={f.id} value={f.id}>{f.name}</option>)}
            </select>

            <label style={{ fontSize:11, color:'#64748b', display:'block', marginBottom:4 }}>Simulated Phone</label>
            <input value={phone} onChange={e=>setPhone(e.target.value)} style={{ marginBottom:12, fontSize:12 }} />

            <label style={{ fontSize:11, color:'#64748b', display:'block', marginBottom:4 }}>Test Variables</label>
            <div style={{ display:'flex', flexDirection:'column', gap:6 }}>
              {[['customer_name','Test User'],['business_name','My Business']].map(([k,v]) => (
                <div key={k} style={{ display:'flex', gap:4 }}>
                  <input defaultValue={v} style={{ flex:1, fontSize:10 }} />
                </div>
              ))}
            </div>
          </div>

          <div className="card">
            <div style={{ fontWeight:700, fontSize:12, color:'#64748b', marginBottom:10 }}>QUICK TRIGGERS</div>
            <div style={{ display:'flex', flexDirection:'column', gap:4 }}>
              {[
                { label:'👋 Send "Hi"',          msg:'Hi' },
                { label:'📦 Test Order Flow',    msg:'1' },
                { label:'💰 Ask Pricing',        msg:'price' },
                { label:'🛟 Support Request',    msg:'3' },
                { label:'✅ Say Thanks',         msg:'thanks' },
                { label:'📋 View Menu',          msg:'menu' },
              ].map(t => (
                <button key={t.label} className="btn btn-sm btn-secondary" style={{ fontSize:11, textAlign:'left', justifyContent:'flex-start' }}
                  onClick={()=>{ setInput(t.msg); setTimeout(()=>{ setInput(''); const userMsg: Msg = { id: Date.now(), from:'user', text:t.msg, time:new Date().toLocaleTimeString('en-IN',{hour:'2-digit',minute:'2-digit'}) }; setMsgs(m=>[...m,userMsg]); setTyping(true); setTimeout(()=>{ const reply = getBotReply(t.msg); setMsgs(m=>[...m,{ id:Date.now()+1, from:'bot', text:reply, time:new Date().toLocaleTimeString('en-IN',{hour:'2-digit',minute:'2-digit'}) }]); setTyping(false) }, 700) }, 10) }}>
                  {t.label}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Phone mockup */}
        <div style={{ display:'flex', justifyContent:'center' }}>
          <div style={{ width:380, display:'flex', flexDirection:'column', background:'#0b131a', border:'8px solid #2a3a4a', borderRadius:32, overflow:'hidden', boxShadow:'0 20px 60px rgba(0,0,0,0.5)' }}>
            {/* WA Header */}
            <div style={{ background:'#1f2c33', padding:'10px 14px', display:'flex', alignItems:'center', gap:10 }}>
              <div style={{ width:36, height:36, borderRadius:'50%', background:'#6366f1', display:'flex', alignItems:'center', justifyContent:'center', fontWeight:700 }}>B</div>
              <div style={{ flex:1 }}>
                <div style={{ fontWeight:700, fontSize:14 }}>BotSphere Bot</div>
                <div style={{ fontSize:11, color:'#8696a0' }}>{typing?'typing…':'online'}</div>
              </div>
              <div style={{ fontSize:20 }}>📞</div>
            </div>

            {/* Messages */}
            <div style={{ flex:1, overflowY:'auto', padding:12, background:'#0b1120', minHeight:400, maxHeight:500 }}>
              {msgs.map(m => (
                <div key={m.id} style={{ display:'flex', justifyContent:m.from==='user'?'flex-end':'flex-start', marginBottom:8 }}>
                  <div style={{ maxWidth:'78%', padding:'6px 10px', borderRadius:m.from==='user'?'10px 10px 2px 10px':'10px 10px 10px 2px',
                    background:m.from==='user'?'#005c4b':'#202c33' }}>
                    <div style={{ fontSize:12, color:'white', whiteSpace:'pre-wrap', lineHeight:1.5 }}>{m.text}</div>
                    <div style={{ fontSize:9, color:'rgba(255,255,255,0.4)', textAlign:'right', marginTop:3 }}>
                      {m.time} {m.from==='user'?'✓✓':''}
                    </div>
                  </div>
                </div>
              ))}
              {typing && (
                <div style={{ display:'flex', gap:4, padding:'6px 10px', background:'#202c33', borderRadius:'10px 10px 10px 2px', width:56, marginBottom:8 }}>
                  {[0,1,2].map(i => (
                    <div key={i} style={{ width:8, height:8, borderRadius:'50%', background:'#8696a0',
                      animation:'bounce 1.2s infinite', animationDelay:`${i*0.2}s` }} />
                  ))}
                </div>
              )}
              <div ref={bottomRef} />
            </div>

            {/* Input */}
            <div style={{ background:'#1f2c33', padding:'8px 10px', display:'flex', gap:8, alignItems:'center' }}>
              <div style={{ flex:1, background:'#2a3942', borderRadius:99, padding:'6px 14px', display:'flex', alignItems:'center' }}>
                <input value={input} onChange={e=>setInput(e.target.value)}
                  onKeyDown={e=>e.key==='Enter'&&send()}
                  placeholder="Type a message…"
                  style={{ background:'none', border:'none', outline:'none', color:'white', fontSize:13, width:'100%' }} />
              </div>
              <button onClick={send}
                style={{ width:40, height:40, borderRadius:'50%', background:'#00a884', border:'none', cursor:'pointer', fontSize:18, display:'flex', alignItems:'center', justifyContent:'center' }}>
                ↗
              </button>
            </div>
          </div>
        </div>

        {/* Log panel */}
        {logView && (
          <div className="card" style={{ fontFamily:'monospace', fontSize:10, overflowY:'auto', maxHeight:600 }}>
            <div style={{ fontWeight:700, marginBottom:8, color:'#64748b', fontFamily:'sans-serif', fontSize:12 }}>📋 Message Logs</div>
            {logs.map((log,i) => (
              <div key={i} style={{ padding:'2px 0', borderBottom:'1px solid #1e293b', color:log.includes('BOT')?'#6366f1':log.includes('USER')?'#22c55e':'#64748b' }}>
                {log}
              </div>
            ))}
          </div>
        )}
      </div>

      <style>{`
        @keyframes bounce {
          0%, 60%, 100% { transform: translateY(0); }
          30% { transform: translateY(-4px); }
        }
      `}</style>
    </Layout>
  )
}
