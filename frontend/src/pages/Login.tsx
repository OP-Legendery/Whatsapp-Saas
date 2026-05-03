import { useState, useEffect, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import api, { setApiKey, setApiBase, getApiBase } from '../api/client'

// Animated particle canvas
function ParticleCanvas() {
  const ref = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    const canvas = ref.current!
    const ctx = canvas.getContext('2d')!
    let raf: number

    const resize = () => { canvas.width = window.innerWidth; canvas.height = window.innerHeight }
    resize()
    window.addEventListener('resize', resize)

    const particles = Array.from({ length: 60 }, () => ({
      x: Math.random() * canvas.width,
      y: Math.random() * canvas.height,
      vx: (Math.random() - 0.5) * 0.4,
      vy: (Math.random() - 0.5) * 0.4,
      r: Math.random() * 2 + 0.5,
      alpha: Math.random() * 0.5 + 0.1,
    }))

    function draw() {
      ctx.clearRect(0, 0, canvas.width, canvas.height)
      particles.forEach(p => {
        p.x += p.vx; p.y += p.vy
        if (p.x < 0) p.x = canvas.width; if (p.x > canvas.width) p.x = 0
        if (p.y < 0) p.y = canvas.height; if (p.y > canvas.height) p.y = 0
        ctx.beginPath()
        ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2)
        ctx.fillStyle = `rgba(99,102,241,${p.alpha})`
        ctx.fill()
      })
      particles.forEach((a, i) => {
        particles.slice(i + 1).forEach(b => {
          const dist = Math.hypot(a.x - b.x, a.y - b.y)
          if (dist < 120) {
            ctx.beginPath()
            ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y)
            ctx.strokeStyle = `rgba(99,102,241,${0.15 * (1 - dist / 120)})`
            ctx.lineWidth = 0.5
            ctx.stroke()
          }
        })
      })
      raf = requestAnimationFrame(draw)
    }
    draw()
    return () => { cancelAnimationFrame(raf); window.removeEventListener('resize', resize) }
  }, [])
  return <canvas ref={ref} style={{ position: 'fixed', inset: 0, pointerEvents: 'none', zIndex: 0 }} />
}

const DIFFERENTIATORS = [
  { icon: '🤖', label: 'AI Assistant',   sub: 'Bring your own key' },
  { icon: '⚡',  label: 'Automations',    sub: 'Trigger → Action' },
  { icon: '💰', label: 'Revenue Intel',  sub: 'Cohort & LTV' },
  { icon: '🎯', label: 'Lead Scoring',   sub: 'AI-graded leads' },
  { icon: '🔀', label: 'Flow Builder',   sub: 'Visual editor' },
  { icon: '📊', label: 'CSAT & NPS',     sub: 'Customer happiness' },
  { icon: '🏢', label: 'Agency Mode',    sub: 'White-label ready' },
  { icon: '🔗', label: 'Integrations',   sub: 'Shopify, Zoho & more' },
]

type Tab = 'demo' | 'login' | 'signup' | 'forgot'

interface AuthResponse {
  access_token: string
  refresh_token: string
  token_type: string
  user: { user_id: string; email: string; org_id: string; role: string; name?: string }
  organisation: { org_id: string; name: string; slug: string }
}

export default function Login() {
  const navigate = useNavigate()
  const [tab, setTab] = useState<Tab>('demo')

  // Shared form state
  const [email,    setEmail]    = useState('')
  const [password, setPassword] = useState('')
  const [name,     setName]     = useState('')
  const [orgName,  setOrgName]  = useState('')
  const [resetTok, setResetTok] = useState('')
  const [newPw,    setNewPw]    = useState('')
  const [base,     setBase]     = useState(getApiBase() || '/api')
  const [err,      setErr]      = useState('')
  const [info,     setInfo]     = useState('')
  const [loading,  setLoading]  = useState(false)
  const [showAdvanced, setShowAdvanced] = useState(false)

  function persistAuth(r: AuthResponse) {
    setApiKey(r.access_token)
    localStorage.setItem('bs_refresh_token', r.refresh_token)
    localStorage.setItem('bs_user', JSON.stringify(r.user))
    localStorage.setItem('bs_org', JSON.stringify(r.organisation))
  }

  async function doSignup() {
    setErr(''); setInfo(''); setLoading(true)
    try {
      setApiBase(base)
      const r = await api.post<AuthResponse>('/auth/signup', {
        email, password, name: name || undefined, org_name: orgName || undefined,
      })
      persistAuth(r.data)
      navigate('/dashboard')
    } catch (e: any) {
      setErr(e?.data?.detail || e?.message || 'Signup failed')
    } finally { setLoading(false) }
  }

  async function doLogin() {
    setErr(''); setInfo(''); setLoading(true)
    try {
      setApiBase(base)
      const r = await api.post<AuthResponse>('/auth/login', { email, password })
      persistAuth(r.data)
      navigate('/dashboard')
    } catch (e: any) {
      setErr(e?.data?.detail || e?.message || 'Invalid credentials')
    } finally { setLoading(false) }
  }

  async function doForgot() {
    setErr(''); setInfo(''); setLoading(true)
    try {
      setApiBase(base)
      const r = await api.post<{ ok: boolean; dev_token?: string }>('/auth/password/forgot', { email })
      if (r.data.dev_token) {
        setInfo(`Dev mode reset token: ${r.data.dev_token}`)
        setResetTok(r.data.dev_token)
      } else {
        setInfo('If that email exists, a reset link has been sent.')
      }
    } catch (e: any) {
      setErr(e?.data?.detail || 'Could not send reset email')
    } finally { setLoading(false) }
  }

  async function doReset() {
    setErr(''); setInfo(''); setLoading(true)
    try {
      setApiBase(base)
      await api.post('/auth/password/reset', { token: resetTok, new_password: newPw })
      setInfo('Password reset. You can now log in.')
      setTab('login')
    } catch (e: any) {
      setErr(e?.data?.detail || 'Reset failed')
    } finally { setLoading(false) }
  }

  function demoMode() {
    setApiBase('/api')
    setApiKey('demo-' + Math.random().toString(36).slice(2, 10))
    navigate('/dashboard')
  }

  return (
    <div style={{ minHeight: '100vh', display: 'flex', background: 'var(--bg)', position: 'relative', overflow: 'hidden' }}>
      <ParticleCanvas />

      {/* Left panel — branding (hidden on narrow screens) */}
      <div style={{
        flex: 1, display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'flex-start',
        padding: '60px 80px', position: 'relative', zIndex: 1,
      }} className="login-left">
        <div style={{ display: 'flex', alignItems: 'center', gap: 14, marginBottom: 40 }}>
          <div style={{
            width: 56, height: 56, borderRadius: 16,
            background: 'linear-gradient(135deg,#6366f1,#06b6d4)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            fontSize: 26, boxShadow: '0 0 30px rgba(99,102,241,0.5)',
            animation: 'float 3s ease-in-out infinite',
          }}>🤖</div>
          <div>
            <div style={{
              fontSize: 24, fontWeight: 800, letterSpacing: '-0.03em',
              background: 'linear-gradient(135deg,#a5b4fc,#67e8f9)',
              WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent', backgroundClip: 'text',
            }}>
              BotSphere AI
            </div>
            <div style={{ fontSize: 12, color: 'var(--text-secondary)', marginTop: 2 }}>WhatsApp Business Automation</div>
          </div>
        </div>

        <h1 style={{ fontSize: 42, fontWeight: 900, lineHeight: 1.15, margin: 0, marginBottom: 16, letterSpacing: '-0.03em' }}>
          Outperform every<br />
          <span style={{
            background: 'linear-gradient(135deg,#6366f1,#06b6d4)',
            WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent', backgroundClip: 'text',
          }}>WhatsApp platform</span>
        </h1>
        <p style={{ color: 'var(--text-secondary)', fontSize: 15, lineHeight: 1.7, margin: 0, marginBottom: 40, maxWidth: 440 }}>
          AI-native automation, revenue intelligence, and lead scoring — everything Wati, AiSensy & Interakt charge for, free and open.
        </p>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4,1fr)', gap: 10, width: '100%', maxWidth: 560 }}>
          {DIFFERENTIATORS.map(d => (
            <div key={d.label} style={{
              background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.08)',
              borderRadius: 12, padding: '12px 10px', transition: 'all 0.2s',
            }}>
              <div style={{ fontSize: 20, marginBottom: 4 }}>{d.icon}</div>
              <div style={{ fontSize: 12, fontWeight: 700 }}>{d.label}</div>
              <div style={{ fontSize: 10, color: 'var(--text-secondary)', marginTop: 2 }}>{d.sub}</div>
            </div>
          ))}
        </div>
      </div>

      {/* Right panel — auth form */}
      <div style={{
        width: 460, display: 'flex', alignItems: 'center', justifyContent: 'center',
        padding: 40, position: 'relative', zIndex: 1,
      }}>
        <div style={{
          width: '100%', maxWidth: 400,
          background: 'rgba(8,14,30,0.95)', borderRadius: 24,
          border: '1px solid rgba(99,102,241,0.3)',
          boxShadow: '0 40px 80px rgba(0,0,0,0.7), 0 0 0 1px rgba(99,102,241,0.1)',
          padding: 32, backdropFilter: 'blur(20px)',
        }}>
          {/* Tab switcher */}
          <div style={{ display: 'flex', background: 'rgba(255,255,255,0.05)', borderRadius: 10, padding: 3, marginBottom: 22 }}>
            {(['demo', 'login', 'signup'] as const).map(t => (
              <button
                key={t}
                onClick={() => { setTab(t); setErr(''); setInfo('') }}
                style={{
                  flex: 1, padding: '8px', borderRadius: 8, border: 'none',
                  background: tab === t ? 'var(--accent)' : 'transparent',
                  color: tab === t ? 'white' : 'var(--text-secondary)',
                  fontWeight: 700, fontSize: 13, cursor: 'pointer', transition: 'all 0.2s',
                  textTransform: 'capitalize',
                }}
              >{t === 'demo' ? '✨ Demo' : t === 'login' ? '🔑 Log in' : '🚀 Sign up'}</button>
            ))}
          </div>

          {tab === 'demo' && (
            <>
              <div style={{ textAlign: 'center', marginBottom: 24 }}>
                <div style={{ fontSize: 40, marginBottom: 8, animation: 'float 3s ease-in-out infinite' }}>🚀</div>
                <h2 style={{ margin: 0, marginBottom: 8 }}>Explore the platform</h2>
                <div style={{ color: 'var(--text-secondary)', fontSize: 13, lineHeight: 1.6 }}>
                  Click below to enter a sandbox loaded with realistic demo data — 240 contacts, 1,473 messages, 48 paid orders, 23 bookings.
                </div>
              </div>
              <button className="btn" onClick={demoMode} style={{ width: '100%', justifyContent: 'center', fontSize: 15, padding: '12px 16px' }}>
                ✨ Launch demo dashboard
              </button>
              <div style={{ marginTop: 16, textAlign: 'center', fontSize: 12, color: 'var(--muted)' }}>
                No credit card · No account · No commitment
              </div>
            </>
          )}

          {tab === 'login' && (
            <>
              <div style={{ marginBottom: 18 }}>
                <h2 style={{ margin: 0, marginBottom: 4 }}>Welcome back</h2>
                <div style={{ color: 'var(--text-secondary)', fontSize: 13 }}>Log in to your BotSphere workspace</div>
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                <div>
                  <label style={lbl}>Email</label>
                  <input type="email" autoComplete="email" value={email} onChange={e => setEmail(e.target.value)} placeholder="you@yourcompany.com" />
                </div>
                <div>
                  <label style={lbl}>Password</label>
                  <input type="password" autoComplete="current-password" value={password}
                         onChange={e => setPassword(e.target.value)} placeholder="••••••••"
                         onKeyDown={e => e.key === 'Enter' && doLogin()} />
                </div>
                {err && <div style={errBox}>{err}</div>}
                {info && <div style={infoBox}>{info}</div>}
                <button className="btn" onClick={doLogin} disabled={loading} style={{ width: '100%', justifyContent: 'center', marginTop: 4 }}>
                  {loading ? 'Logging in…' : '🔑 Log in'}
                </button>
                <button onClick={() => { setTab('forgot'); setErr(''); setInfo('') }} style={linkBtn}>
                  Forgot password?
                </button>
              </div>
            </>
          )}

          {tab === 'signup' && (
            <>
              <div style={{ marginBottom: 18 }}>
                <h2 style={{ margin: 0, marginBottom: 4 }}>Create your workspace</h2>
                <div style={{ color: 'var(--text-secondary)', fontSize: 13 }}>Free forever. No credit card required.</div>
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                <div>
                  <label style={lbl}>Your name</label>
                  <input value={name} onChange={e => setName(e.target.value)} placeholder="Jane Doe" />
                </div>
                <div>
                  <label style={lbl}>Workspace name <span style={{ color: 'var(--muted)', fontWeight: 400 }}>(optional)</span></label>
                  <input value={orgName} onChange={e => setOrgName(e.target.value)} placeholder="Acme Inc." />
                </div>
                <div>
                  <label style={lbl}>Email</label>
                  <input type="email" autoComplete="email" value={email} onChange={e => setEmail(e.target.value)} placeholder="you@yourcompany.com" />
                </div>
                <div>
                  <label style={lbl}>Password <span style={{ color: 'var(--muted)', fontWeight: 400 }}>(min 8 chars)</span></label>
                  <input type="password" autoComplete="new-password" value={password}
                         onChange={e => setPassword(e.target.value)} placeholder="••••••••"
                         onKeyDown={e => e.key === 'Enter' && doSignup()} />
                </div>
                {err && <div style={errBox}>{err}</div>}
                <button className="btn" onClick={doSignup} disabled={loading || password.length < 8 || !email}
                        style={{ width: '100%', justifyContent: 'center', marginTop: 4 }}>
                  {loading ? 'Creating…' : '🚀 Create workspace'}
                </button>
              </div>
            </>
          )}

          {tab === 'forgot' && (
            <>
              <div style={{ marginBottom: 18 }}>
                <h2 style={{ margin: 0, marginBottom: 4 }}>Reset password</h2>
                <div style={{ color: 'var(--text-secondary)', fontSize: 13 }}>Enter your email to get a reset token.</div>
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                <div>
                  <label style={lbl}>Email</label>
                  <input type="email" value={email} onChange={e => setEmail(e.target.value)} placeholder="you@yourcompany.com" />
                </div>
                <button className="btn btn-secondary" onClick={doForgot} disabled={loading || !email}
                        style={{ width: '100%', justifyContent: 'center' }}>
                  {loading ? 'Sending…' : 'Send reset token'}
                </button>
                {(resetTok || info) && (
                  <>
                    {info && <div style={infoBox}>{info}</div>}
                    <div>
                      <label style={lbl}>Paste reset token</label>
                      <input value={resetTok} onChange={e => setResetTok(e.target.value)} placeholder="reset token" />
                    </div>
                    <div>
                      <label style={lbl}>New password</label>
                      <input type="password" value={newPw} onChange={e => setNewPw(e.target.value)} placeholder="new password (min 8)" />
                    </div>
                    <button className="btn" onClick={doReset} disabled={loading || newPw.length < 8 || !resetTok}
                            style={{ width: '100%', justifyContent: 'center' }}>
                      Set new password
                    </button>
                  </>
                )}
                {err && <div style={errBox}>{err}</div>}
                <button onClick={() => setTab('login')} style={linkBtn}>← Back to log in</button>
              </div>
            </>
          )}

          {/* Advanced: custom backend URL */}
          <div style={{ marginTop: 18, paddingTop: 14, borderTop: '1px solid rgba(255,255,255,0.06)' }}>
            <button onClick={() => setShowAdvanced(s => !s)} style={linkBtn}>
              {showAdvanced ? '▾' : '▸'} Connect to custom instance
            </button>
            {showAdvanced && (
              <div style={{ marginTop: 8 }}>
                <label style={lbl}>API base URL</label>
                <input value={base} onChange={e => setBase(e.target.value)} placeholder="/api or https://api.example.com" />
              </div>
            )}
          </div>
        </div>
      </div>

      <style>{`
        @keyframes float { 0%,100%{transform:translateY(0)} 50%{transform:translateY(-8px)} }
        @media (max-width: 900px) {
          .login-left { display: none !important; }
        }
        label { font-size: 12px; color: var(--text-secondary); font-weight: 600; margin-bottom: 4px; display: block; }
      `}</style>
    </div>
  )
}

const lbl: React.CSSProperties = { fontSize: 12, color: 'var(--text-secondary)', fontWeight: 600, marginBottom: 4, display: 'block' }
const errBox: React.CSSProperties = { color: '#fecaca', fontSize: 12, background: 'rgba(239,68,68,0.12)', padding: '8px 12px', borderRadius: 8, border: '1px solid rgba(239,68,68,0.25)' }
const infoBox: React.CSSProperties = { color: 'var(--accent-2)', fontSize: 12, background: 'rgba(16,185,129,0.10)', padding: '8px 12px', borderRadius: 8, border: '1px solid rgba(16,185,129,0.25)', wordBreak: 'break-all' }
const linkBtn: React.CSSProperties = { background: 'transparent', border: 'none', color: 'var(--accent)', cursor: 'pointer', fontSize: 12, padding: 0, textAlign: 'left' }
