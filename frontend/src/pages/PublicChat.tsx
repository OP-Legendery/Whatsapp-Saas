import { useEffect, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import api from '../api/client'
import { Send, MessageCircle } from 'lucide-react'

interface ChatConfig {
  org_slug: string
  org_name: string
  welcome_message: string
  brand_colour: string
  logo_url?: string | null
}

interface Message {
  direction: 'in' | 'out'
  text: string
  created_at: string
}

export default function PublicChat() {
  const { slug = '' } = useParams<{ slug: string }>()
  const [config, setConfig] = useState<ChatConfig | null>(null)
  const [error,  setError]  = useState('')
  const [name,   setName]   = useState('')
  const [email,  setEmail]  = useState('')
  const [first,  setFirst]  = useState('')
  const [sessionId, setSessionId] = useState<string | null>(null)
  const [messages,  setMessages]  = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)
  const endRef = useRef<HTMLDivElement>(null)
  const sinceRef = useRef<string | null>(null)

  // Load org config
  useEffect(() => {
    let alive = true
    ;(async () => {
      try {
        const r = await api.get<ChatConfig>(`/public/chat/${slug}`)
        if (alive) setConfig(r.data)
      } catch (e: any) {
        if (alive) setError(e?.data?.detail || 'Workspace not found')
      }
    })()
    return () => { alive = false }
  }, [slug])

  // Long-poll messages once a session exists
  useEffect(() => {
    if (!sessionId) return
    let alive = true
    let timer: ReturnType<typeof setTimeout>

    async function poll() {
      try {
        const since = sinceRef.current ? `?since=${encodeURIComponent(sinceRef.current)}` : ''
        const r = await api.get<{ messages: Message[]; status: string }>(`/public/chat/${sessionId}/messages${since}`)
        if (!alive) return
        const incoming = r.data.messages
        if (incoming.length) {
          setMessages(prev => {
            // dedupe by created_at + text just in case
            const seen = new Set(prev.map(m => `${m.created_at}|${m.text}`))
            const next = [...prev]
            for (const m of incoming) {
              const key = `${m.created_at}|${m.text}`
              if (!seen.has(key)) next.push(m)
            }
            return next
          })
          sinceRef.current = incoming[incoming.length - 1].created_at
        }
      } catch { /* swallow polling errors */ }
      if (alive) timer = setTimeout(poll, 2500)
    }
    poll()
    return () => { alive = false; clearTimeout(timer) }
  }, [sessionId])

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages.length])

  async function startSession(e?: React.FormEvent) {
    e?.preventDefault()
    if (!name.trim()) return
    try {
      const r = await api.post<{ session_id: string }>(`/public/chat/${slug}/start`, {
        name: name.trim(),
        email: email.trim() || undefined,
        initial_message: first.trim() || undefined,
      })
      setSessionId(r.data.session_id)
      if (first.trim()) {
        setMessages([{ direction: 'in', text: first.trim(), created_at: new Date().toISOString() }])
        sinceRef.current = new Date().toISOString()
      }
    } catch (err: any) {
      setError(err?.data?.detail || 'Could not start chat')
    }
  }

  async function send() {
    const text = input.trim()
    if (!text || !sessionId || sending) return
    setSending(true)
    setInput('')
    setMessages(m => [...m, { direction: 'in', text, created_at: new Date().toISOString() }])
    try {
      await api.post(`/public/chat/${sessionId}/message`, { text })
    } catch (e: any) {
      setError(e?.data?.detail || 'Send failed')
    } finally {
      setSending(false)
    }
  }

  if (error && !config) {
    return (
      <div style={shell}>
        <div style={{ ...card, textAlign: 'center', maxWidth: 360 }}>
          <MessageCircle size={32} color="#94a3b8" />
          <h2 style={{ marginTop: 12 }}>Workspace not found</h2>
          <p style={{ color: '#94a3b8', fontSize: 14 }}>{error}</p>
        </div>
      </div>
    )
  }

  if (!config) {
    return <div style={shell}><div style={card}>Loading…</div></div>
  }

  const accent = config.brand_colour || '#6366f1'

  return (
    <div style={shell}>
      <div style={{ ...card, height: '90vh', maxHeight: 700, display: 'flex', flexDirection: 'column' }}>
        {/* header */}
        <div style={{
          padding: '14px 18px', borderBottom: '1px solid #1f2937',
          background: `linear-gradient(135deg, ${accent}, ${accent}cc)`,
          color: 'white', borderTopLeftRadius: 16, borderTopRightRadius: 16,
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            {config.logo_url ? (
              <img src={config.logo_url} alt="" style={{ width: 28, height: 28, borderRadius: 8 }} />
            ) : (
              <div style={{
                width: 28, height: 28, borderRadius: 8, background: 'rgba(255,255,255,0.18)',
                display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 14,
              }}>{config.org_name[0]}</div>
            )}
            <div>
              <div style={{ fontWeight: 700, fontSize: 14 }}>{config.org_name}</div>
              <div style={{ fontSize: 11, opacity: 0.85 }}>● Online · usually replies within an hour</div>
            </div>
          </div>
        </div>

        {/* body */}
        {!sessionId ? (
          <form onSubmit={startSession} style={{ flex: 1, padding: 24, display: 'flex', flexDirection: 'column', gap: 12, overflow: 'auto' }}>
            <div style={{
              padding: '12px 16px', borderRadius: 12,
              background: '#1e293b', color: '#e2e8f0', alignSelf: 'flex-start',
              maxWidth: '85%', fontSize: 14, lineHeight: 1.5,
            }}>{config.welcome_message}</div>
            <label style={lbl}>Your name *</label>
            <input value={name} onChange={e => setName(e.target.value)} placeholder="e.g. Priya"
                   style={inp} required />
            <label style={lbl}>Email (optional)</label>
            <input type="email" value={email} onChange={e => setEmail(e.target.value)} placeholder="you@email.com" style={inp} />
            <label style={lbl}>How can we help?</label>
            <textarea value={first} onChange={e => setFirst(e.target.value)} rows={3}
                      placeholder="Type your question here…"
                      style={{ ...inp, resize: 'vertical' }} />
            <button type="submit" disabled={!name.trim()}
                    style={{ ...btn, background: accent, marginTop: 8 }}>
              Start chat →
            </button>
            {error && <div style={errBox}>{error}</div>}
          </form>
        ) : (
          <>
            <div style={{ flex: 1, padding: 18, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: 10 }}>
              {messages.length === 0 && (
                <div style={{ color: '#94a3b8', fontSize: 13, textAlign: 'center' }}>
                  Connected. Send your first message ↓
                </div>
              )}
              {messages.map((m, i) => (
                <div key={i} style={{
                  alignSelf: m.direction === 'in' ? 'flex-end' : 'flex-start',
                  background: m.direction === 'in' ? accent : '#1e293b',
                  color: m.direction === 'in' ? 'white' : '#e2e8f0',
                  padding: '10px 14px', borderRadius: 16, maxWidth: '75%',
                  fontSize: 14, lineHeight: 1.5, whiteSpace: 'pre-wrap',
                }}>
                  {m.text}
                </div>
              ))}
              <div ref={endRef} />
            </div>
            <div style={{ padding: 14, borderTop: '1px solid #1f2937', display: 'flex', gap: 8 }}>
              <input value={input} onChange={e => setInput(e.target.value)}
                     onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send() } }}
                     placeholder="Type a message…"
                     style={{ ...inp, flex: 1 }} />
              <button onClick={send} disabled={sending || !input.trim()}
                      style={{ ...btn, background: accent, padding: '0 16px' }}>
                <Send size={16} />
              </button>
            </div>
          </>
        )}
      </div>
      <div style={{ marginTop: 12, fontSize: 11, color: '#64748b' }}>
        Powered by <Link to="/" style={{ color: '#94a3b8' }}>BotSphere AI</Link>
      </div>
    </div>
  )
}

const shell: React.CSSProperties = {
  minHeight: '100vh', background: '#0b1220',
  display: 'flex', alignItems: 'center', justifyContent: 'center',
  flexDirection: 'column', padding: 16, fontFamily: 'system-ui, -apple-system, sans-serif',
}
const card: React.CSSProperties = {
  width: '100%', maxWidth: 420, background: '#0f172a',
  border: '1px solid #1f2937', borderRadius: 16, color: '#e2e8f0',
  boxShadow: '0 24px 60px rgba(0,0,0,0.5)',
}
const inp: React.CSSProperties = {
  background: '#0b1220', border: '1px solid #334155', borderRadius: 8,
  padding: '8px 12px', color: '#e2e8f0', fontSize: 14, fontFamily: 'inherit', outline: 'none',
}
const lbl: React.CSSProperties = {
  fontSize: 12, color: '#94a3b8', fontWeight: 600,
}
const btn: React.CSSProperties = {
  background: '#6366f1', color: 'white', border: 'none', borderRadius: 8,
  padding: '10px 16px', fontSize: 14, fontWeight: 700, cursor: 'pointer',
  display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 6,
}
const errBox: React.CSSProperties = {
  color: '#fecaca', fontSize: 12, background: 'rgba(239,68,68,0.12)',
  padding: '8px 12px', borderRadius: 8,
}
