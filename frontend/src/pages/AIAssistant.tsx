import { useState, useRef, useEffect } from 'react'
import Layout from '../components/Layout'
import api from '../api/client'
import { Send, Sparkles, Bot, Copy, ThumbsUp, RotateCcw, Zap } from 'lucide-react'

const QUICK_PROMPTS = [
  'Draft a welcome message for new leads',
  'Write a promotional broadcast template',
  'Create a win-back campaign for 30-day inactive users',
  'Compose a post-purchase follow-up message',
  'Write an appointment reminder template',
  'Draft a payment reminder for overdue invoices',
  'Create a festive offer announcement template',
  'Write an abandoned cart recovery sequence',
]

const OFFLINE_REPLIES = [
  {
    match: ['welcome', 'new lead'],
    text: `Welcome template\n\nHi {{1}}, thanks for contacting {{2}}. I can help you choose the right product, answer questions, and complete your order here on WhatsApp.\n\nReply 1 for product catalogue, 2 for pricing, or 3 to speak with a human.`
  },
  {
    match: ['broadcast', 'promotional', 'offer'],
    text: `Promotional broadcast\n\nHi {{1}}, {{2}} is live for the next {{3}} hours. Get {{4}} off on your favourite picks.\n\nTap here to shop: {{5}}\n\nReply STOP to opt out.`
  },
  {
    match: ['win-back', 'inactive', '30-day'],
    text: `30-day win-back sequence\n\nDay 1: Hi {{1}}, we saved a personal offer for you. Want to see it?\nDay 3: Still interested? Reply YES and we will send the best option for your budget.\nDay 7: Last call: {{2}} expires tonight. Reply HELP if you want a human to assist.`
  },
  {
    match: ['payment', 'overdue', 'invoice'],
    text: `Payment reminder\n\nHi {{1}}, your invoice {{2}} for {{3}} is pending. You can pay securely here: {{4}}\n\nIf you already paid, reply PAID and our team will verify it.`
  },
  {
    match: ['appointment', 'reminder', 'booking'],
    text: `Appointment reminder\n\nHi {{1}}, your appointment with {{2}} is confirmed for {{3}} at {{4}}.\n\nReply C to confirm or R to reschedule. We look forward to seeing you.`
  },
  {
    match: ['cart', 'abandoned'],
    text: `Abandoned cart recovery\n\nHi {{1}}, your cart is still waiting. Complete checkout in the next {{2}} hours and get {{3}} off.\n\nCheckout link: {{4}}\n\nNeed help choosing? Reply HELP.`
  },
]

interface Message {
  id: number
  role: 'user' | 'assistant'
  content: string
  ts: string
  source?: 'ai' | 'offline'
}

let msgId = 0

export default function AIAssistant() {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: ++msgId,
      role: 'assistant',
      content: `Hi! I'm BotSphere's AI Assistant.\n\nI can draft WhatsApp templates, campaign sequences, flow scripts, and CRM playbooks. If no free AI key is configured yet, I still work in offline mode with built-in high-converting templates.`,
      ts: new Date().toLocaleTimeString(),
      source: 'offline',
    }
  ])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [mode, setMode] = useState<'auto' | 'offline'>('auto')
  const endRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  async function send(text?: string) {
    const content = text || input.trim()
    if (!content || loading) return
    setInput('')

    const userMsg: Message = { id: ++msgId, role: 'user', content, ts: new Date().toLocaleTimeString() }
    const nextMessages = [...messages, userMsg]
    setMessages(nextMessages)
    setLoading(true)

    if (mode === 'auto') {
      try {
        const history = messages.slice(-10).map(m => ({ role: m.role, content: m.content }))
        const res = await api.post<{ text: string; provider: string; model: string }>('/llm/chat', {
          messages: [
            {
              role: 'system',
              content: 'You are BotSphere AI, an expert WhatsApp Business CRM assistant. Write concise, practical, ready-to-use templates and automation advice. Use placeholders like {{1}} and keep content compliant.'
            },
            ...history,
            { role: 'user', content },
          ],
          temperature: 0.7,
          max_tokens: 900,
        })
        setMessages(prev => [...prev, {
          id: ++msgId,
          role: 'assistant',
          content: res.data.text || offlineReply(content),
          ts: new Date().toLocaleTimeString(),
          source: 'ai',
        }])
        setLoading(false)
        return
      } catch {
        setMode('offline')
      }
    }

    setMessages(prev => [...prev, {
      id: ++msgId,
      role: 'assistant',
      content: offlineReply(content),
      ts: new Date().toLocaleTimeString(),
      source: 'offline',
    }])
    setLoading(false)
  }

  function offlineReply(prompt: string) {
    const lower = prompt.toLowerCase()
    const hit = OFFLINE_REPLIES.find(r => r.match.some(word => lower.includes(word)))
    if (hit) return `${hit.text}\n\nOffline mode: add a free Groq, Gemini, or OpenRouter key in Settings → AI Keys for fully custom generations.`
    return `Recommended WhatsApp playbook\n\n1. Segment the audience by intent, recency, and lead score.\n2. Send one clear message with a single CTA.\n3. Add a fast reply path: BUY, HELP, BOOK, or STOP.\n4. Trigger an automation when the user replies, waits 24 hours, or completes payment.\n5. Track read rate, reply rate, conversion rate, and revenue per broadcast.\n\nDraft copy:\nHi {{1}}, thanks for your interest in {{2}}. We can help you get {{3}} today. Reply YES for details or HELP for a human agent.\n\nOffline mode: add a free AI key in Settings → AI Keys for fully custom generations.`
  }

  function copyMsg(content: string) {
    void navigator.clipboard.writeText(content)
  }

  function renderContent(text: string) {
    return text.split('\n').map((line, i) => {
      const parts = line.split(/(\*\*.*?\*\*)/g)
      return (
        <div key={i} style={{ minHeight: line ? undefined : '0.5em' }}>
          {parts.map((part, j) => part.startsWith('**') && part.endsWith('**')
            ? <strong key={j}>{part.slice(2, -2)}</strong>
            : <span key={j}>{part}</span>
          ) || '\u00a0'}
        </div>
      )
    })
  }

  return (
    <Layout>
      <div className="page-header">
        <div>
          <h1 className="page-title" style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <span style={{ background: 'linear-gradient(135deg,#3b82f6,#a855f7)', borderRadius: 10, width: 34, height: 34, display: 'inline-flex', alignItems: 'center', justifyContent: 'center', fontSize: 18 }}>AI</span>
            AI Assistant
          </h1>
          <div className="page-subtitle">Bring-your-own free AI key, with offline templates as a zero-cost fallback</div>
        </div>
        <span className={`badge ${mode === 'offline' ? 'yellow' : 'purple'}`}>{mode === 'offline' ? 'Offline mode' : 'AI / fallback mode'}</span>
      </div>

      <div className="content ai-shell">
        <div className="card ai-chat-card">
          <div className="ai-messages">
            {messages.map(m => (
              <div key={m.id} style={{ marginBottom: 16, display: 'flex', flexDirection: 'column', alignItems: m.role === 'user' ? 'flex-end' : 'flex-start', gap: 4 }}>
                {m.role === 'assistant' && (
                  <div style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 11, color: 'var(--muted)', paddingLeft: 4 }}>
                    <Bot size={12} /> BotSphere {m.source === 'offline' ? 'Offline' : 'AI'} · {m.ts}
                  </div>
                )}
                <div style={{
                  maxWidth: '78%', padding: '12px 14px', borderRadius: m.role === 'user' ? '16px 16px 4px 16px' : '16px 16px 16px 4px',
                  background: m.role === 'user' ? 'linear-gradient(135deg,var(--accent),var(--accent-3))' : 'var(--panel-2)',
                  border: m.role === 'assistant' ? '1px solid var(--border)' : 'none',
                  color: m.role === 'user' ? 'white' : 'var(--text)', fontSize: 13.5, lineHeight: 1.6,
                }}>
                  {renderContent(m.content)}
                </div>
                {m.role === 'assistant' && (
                  <div style={{ display: 'flex', gap: 4, paddingLeft: 4 }}>
                    <button className="btn btn-ghost btn-xs" onClick={() => copyMsg(m.content)}><Copy size={11} /> Copy</button>
                    <button className="btn btn-ghost btn-xs"><ThumbsUp size={11} /></button>
                  </div>
                )}
              </div>
            ))}
            {loading && (
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, color: 'var(--muted)', fontSize: 13 }}>
                <Sparkles size={14} className="animate-pulse" /> Generating…
              </div>
            )}
            <div ref={endRef} />
          </div>

          <div style={{ padding: 16, borderTop: '1px solid var(--border)' }}>
            <div style={{ display: 'flex', gap: 8 }}>
              <input
                value={input}
                onChange={e => setInput(e.target.value)}
                onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey) void send() }}
                placeholder="Ask for a template, automation, campaign, or strategy…"
                disabled={loading}
              />
              <button className="btn" onClick={() => void send()} disabled={!input.trim() || loading}>
                <Send size={16} /> Send
              </button>
            </div>
          </div>
        </div>

        <div className="ai-side-panel">
          <div className="card" style={{ marginBottom: 16 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontWeight: 700, marginBottom: 12 }}><Zap size={16} color="var(--amber)" /> Quick prompts</div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
              {QUICK_PROMPTS.map(p => (
                <button key={p} onClick={() => void send(p)} className="ai-suggestion" style={{ textAlign: 'left' }}>{p}</button>
              ))}
            </div>
          </div>

          <div className="card">
            <div style={{ fontWeight: 700, marginBottom: 10 }}>Zero-cost setup</div>
            <div style={{ fontSize: 12, color: 'var(--text-secondary)', lineHeight: 1.7 }}>
              Offline mode is built in. For custom AI output, add a free-tier Groq, Gemini, or OpenRouter key in Settings → AI Keys. Keys stay server-side.
            </div>
            <button className="btn btn-secondary btn-sm" style={{ marginTop: 12 }} onClick={() => setMode(m => m === 'offline' ? 'auto' : 'offline')}>
              <RotateCcw size={13} /> {mode === 'offline' ? 'Try AI first' : 'Force offline'}
            </button>
          </div>
        </div>
      </div>
    </Layout>
  )
}
