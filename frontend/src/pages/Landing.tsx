import { Link } from 'react-router-dom'
import {
  MessageCircle, Bot, Workflow, Inbox, BarChart3, Zap, Shield, Globe,
  Users, Calendar, CreditCard, GitBranch, Sparkles, Lock, ArrowRight,
  Check, Github, PlayCircle,
} from 'lucide-react'

const features = [
  { icon: Inbox,        title: 'Unified Inbox',      desc: 'Real-time WebSocket inbox across WhatsApp, Instagram, Telegram, SMS — with AI co-pilot.' },
  { icon: Workflow,     title: 'Visual Flow Builder', desc: 'Drag-and-drop chatbot flows, A/B branches, conditional logic, no code.' },
  { icon: Bot,          title: 'AI That Sells',       desc: 'Intent, churn, upsell, sentiment & next-best-action — bring your own Groq/Gemini key.' },
  { icon: BarChart3,    title: 'Revenue Analytics',   desc: 'Funnel, ROI, RFM segments, agent performance, forecasting — drill into every rupee.' },
  { icon: Calendar,     title: 'Bookings Engine',     desc: 'Slot calendars, Google sync, branded booking pages — all on WhatsApp.' },
  { icon: CreditCard,   title: 'Payments + UPI',      desc: 'Razorpay links, UPI intents, subscriptions, in-chat checkout.' },
  { icon: Users,        title: 'Multi-Tenant Agency', desc: 'Run unlimited brands under one login. White-label, RBAC, audit trail.' },
  { icon: GitBranch,    title: 'Drip & Sequences',    desc: 'Time-based campaigns, A/B broadcasts with bandit optimisation, smart send-times.' },
  { icon: Sparkles,     title: 'AI FAQ Trainer',      desc: 'Upload docs → instant chatbot. Catches every common question, even at 3am.' },
  { icon: Shield,       title: 'Meta Compliant',      desc: 'Template lifecycle, opt-in/out, signature verification, rate-tier handling baked in.' },
  { icon: Globe,        title: 'Open Source',         desc: 'Self-host on your own server. Inspect, fork, contribute. No vendor lock-in.' },
  { icon: Lock,         title: 'Bring-Your-Own Keys', desc: 'Plug in your own Meta, Razorpay, AI keys. Your data, your bill, your moat.' },
]

const compare = [
  { feat: 'Pricing',                 us: '$0 (self-host)',  wati: '$49–$299/mo', aisensy: '$25–$200/mo', interakt: '$24–$140/mo' },
  { feat: 'Open source',             us: 'Yes',             wati: 'No',          aisensy: 'No',          interakt: 'No' },
  { feat: 'Self-hostable',           us: 'Yes',             wati: 'No',          aisensy: 'No',          interakt: 'No' },
  { feat: 'Bring-your-own AI key',   us: 'Yes',             wati: 'No',          aisensy: 'No',          interakt: 'No' },
  { feat: 'Live demo without signup',us: 'Yes',             wati: 'Sales call',  aisensy: 'Limited',     interakt: 'Sales call' },
  { feat: 'Visual flow builder',     us: 'Yes',             wati: 'Yes',         aisensy: 'Yes',         interakt: 'Yes' },
  { feat: 'Multi-tenant agency',     us: 'Yes',             wati: 'Add-on',      aisensy: 'Yes',         interakt: 'No' },
  { feat: 'Revenue intelligence',    us: 'Yes',             wati: 'Basic',       aisensy: 'Basic',       interakt: 'Basic' },
  { feat: 'Booking engine',          us: 'Native',          wati: 'No',          aisensy: 'Add-on',      interakt: 'No' },
  { feat: 'WhatsApp Pay + UPI',      us: 'Yes',             wati: 'Add-on',      aisensy: 'Yes',         interakt: 'Yes' },
]

export default function Landing() {
  return (
    <div style={{ minHeight: '100%', background: 'var(--bg)' }}>
      {/* Nav */}
      <header style={{
        position: 'sticky', top: 0, zIndex: 50,
        backdropFilter: 'blur(12px)', background: 'rgba(8,12,20,0.85)',
        borderBottom: '1px solid var(--border)',
      }}>
        <div className="landing-container" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '14px 0' }}>
          <Link to="/" style={{ display: 'flex', alignItems: 'center', gap: 10, color: 'var(--text)', fontWeight: 700, fontSize: 18 }}>
            <span style={{
              display: 'inline-flex', alignItems: 'center', justifyContent: 'center',
              width: 32, height: 32, borderRadius: 8,
              background: 'linear-gradient(135deg, var(--accent), var(--purple))',
            }}>
              <MessageCircle size={18} color="white" />
            </span>
            BotSphere AI
          </Link>
          <nav style={{ display: 'flex', alignItems: 'center', gap: 20 }}>
            <a href="#features"  style={{ color: 'var(--text-secondary)', fontSize: 14 }}>Features</a>
            <a href="#compare"   style={{ color: 'var(--text-secondary)', fontSize: 14 }}>Compare</a>
            <a href="#pricing"   style={{ color: 'var(--text-secondary)', fontSize: 14 }}>Pricing</a>
            <a href="https://github.com/new?template_name=botsphere-ai" target="_blank" rel="noreferrer" style={{ color: 'var(--text-secondary)', fontSize: 14, display: 'flex', alignItems: 'center', gap: 6 }}>
              <Github size={14} /> GitHub
            </a>
            <Link to="/login" className="btn btn-secondary btn-sm">Log in</Link>
            <Link to="/dashboard" className="btn btn-sm">
              Try the demo <ArrowRight size={14} />
            </Link>
          </nav>
        </div>
      </header>

      {/* Hero */}
      <section style={{ padding: '80px 0 60px', position: 'relative', overflow: 'hidden' }}>
        <div className="landing-container" style={{ textAlign: 'center', position: 'relative', zIndex: 2 }}>
          <div style={{
            display: 'inline-flex', alignItems: 'center', gap: 6,
            padding: '6px 14px', borderRadius: 999,
            border: '1px solid var(--border-bright)', background: 'var(--accent-dim)',
            color: 'var(--accent)', fontSize: 12, fontWeight: 600, marginBottom: 20,
          }}>
            <Sparkles size={12} /> Open-source · Self-hostable · No vendor lock-in
          </div>
          <h1 style={{
            margin: 0,
            fontSize: 'clamp(36px, 6vw, 68px)', fontWeight: 700, lineHeight: 1.05, letterSpacing: '-0.02em',
            background: 'linear-gradient(135deg, #fff 0%, #93c5fd 50%, #c4b5fd 100%)',
            WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent',
          }}>
            The WhatsApp CRM that<br />actually works for you.
          </h1>
          <p style={{
            margin: '24px auto 36px', maxWidth: 720,
            fontSize: 'clamp(15px, 1.6vw, 18px)', color: 'var(--text-secondary)', lineHeight: 1.65,
          }}>
            BotSphere AI is the open-source WhatsApp Business platform with everything Wati, AiSensy and Interakt charge you for —
            unified inbox, visual flow builder, AI co-pilot, bookings, payments, agency mode, revenue analytics — and a few things they don't.
          </p>
          <div style={{ display: 'flex', justifyContent: 'center', gap: 12, flexWrap: 'wrap' }}>
            <Link to="/dashboard" className="btn" style={{ padding: '12px 24px', fontSize: 15 }}>
              <PlayCircle size={18} /> Try the live demo
            </Link>
            <a href="#features" className="btn btn-secondary" style={{ padding: '12px 24px', fontSize: 15 }}>
              See what's inside
            </a>
          </div>
          <div style={{ marginTop: 28, display: 'flex', justifyContent: 'center', gap: 24, flexWrap: 'wrap', color: 'var(--muted)', fontSize: 13 }}>
            <span style={{ display: 'flex', alignItems: 'center', gap: 6 }}><Check size={14} color="var(--accent-2)" /> No credit card</span>
            <span style={{ display: 'flex', alignItems: 'center', gap: 6 }}><Check size={14} color="var(--accent-2)" /> No sales call</span>
            <span style={{ display: 'flex', alignItems: 'center', gap: 6 }}><Check size={14} color="var(--accent-2)" /> 134 backend endpoints</span>
            <span style={{ display: 'flex', alignItems: 'center', gap: 6 }}><Check size={14} color="var(--accent-2)" /> 29 product pages</span>
          </div>
        </div>
        {/* Decorative gradient */}
        <div aria-hidden style={{
          position: 'absolute', top: '-200px', left: '50%', transform: 'translateX(-50%)',
          width: 1000, height: 600, borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(59,130,246,0.18), transparent 60%)',
          pointerEvents: 'none', zIndex: 1,
        }} />
      </section>

      {/* Stats */}
      <section style={{ padding: '40px 0' }}>
        <div className="landing-container" style={{
          display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px,1fr))', gap: 16,
        }}>
          {[
            { k: '11k+',   v: 'Lines of code' },
            { k: '134',    v: 'API endpoints' },
            { k: '29',     v: 'Product pages' },
            { k: '$0',     v: 'Forever for self-host' },
          ].map(s => (
            <div key={s.v} className="card" style={{ textAlign: 'center', padding: 24 }}>
              <div style={{ fontSize: 34, fontWeight: 700, color: 'var(--text)', fontFamily: 'var(--font-mono)' }}>{s.k}</div>
              <div style={{ marginTop: 6, color: 'var(--text-secondary)', fontSize: 13 }}>{s.v}</div>
            </div>
          ))}
        </div>
      </section>

      {/* Features */}
      <section id="features" style={{ padding: '60px 0' }}>
        <div className="landing-container">
          <div style={{ textAlign: 'center', marginBottom: 48 }}>
            <h2 style={{ fontSize: 36, fontWeight: 700, margin: 0, letterSpacing: '-0.01em' }}>Everything. Built in.</h2>
            <p style={{ color: 'var(--text-secondary)', fontSize: 16, marginTop: 12 }}>
              Every checkbox the closed-source SaaS competitors charge a monthly fee for — already in the box.
            </p>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px,1fr))', gap: 16 }}>
            {features.map(({ icon: Icon, title, desc }) => (
              <div key={title} className="card" style={{ padding: 24 }}>
                <div style={{
                  display: 'inline-flex', alignItems: 'center', justifyContent: 'center',
                  width: 44, height: 44, borderRadius: 10,
                  background: 'var(--accent-dim)', color: 'var(--accent)',
                  marginBottom: 14,
                }}>
                  <Icon size={22} />
                </div>
                <h3 style={{ margin: 0, fontSize: 16, fontWeight: 600 }}>{title}</h3>
                <p style={{ margin: '8px 0 0', color: 'var(--text-secondary)', fontSize: 14, lineHeight: 1.6 }}>{desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Compare */}
      <section id="compare" style={{ padding: '60px 0' }}>
        <div className="landing-container">
          <div style={{ textAlign: 'center', marginBottom: 36 }}>
            <h2 style={{ fontSize: 36, fontWeight: 700, margin: 0, letterSpacing: '-0.01em' }}>How we stack up</h2>
            <p style={{ color: 'var(--text-secondary)', fontSize: 16, marginTop: 12 }}>
              Honest comparison. Real numbers. Updated April 2026.
            </p>
          </div>
          <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
            <div style={{ overflowX: 'auto' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 700 }}>
                <thead>
                  <tr style={{ background: 'var(--panel-2)', borderBottom: '1px solid var(--border)' }}>
                    <th style={thStyle}>Feature</th>
                    <th style={{ ...thStyle, color: 'var(--accent)' }}>BotSphere AI</th>
                    <th style={thStyle}>Wati</th>
                    <th style={thStyle}>AiSensy</th>
                    <th style={thStyle}>Interakt</th>
                  </tr>
                </thead>
                <tbody>
                  {compare.map(row => (
                    <tr key={row.feat} style={{ borderBottom: '1px solid var(--border)' }}>
                      <td style={tdStyle}><strong>{row.feat}</strong></td>
                      <td style={{ ...tdStyle, color: 'var(--accent-2)', fontWeight: 600 }}>{row.us}</td>
                      <td style={tdStyle}>{row.wati}</td>
                      <td style={tdStyle}>{row.aisensy}</td>
                      <td style={tdStyle}>{row.interakt}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </section>

      {/* Pricing */}
      <section id="pricing" style={{ padding: '60px 0' }}>
        <div className="landing-container">
          <div style={{ textAlign: 'center', marginBottom: 36 }}>
            <h2 style={{ fontSize: 36, fontWeight: 700, margin: 0, letterSpacing: '-0.01em' }}>Pricing nobody else can match</h2>
            <p style={{ color: 'var(--text-secondary)', fontSize: 16, marginTop: 12 }}>
              You only pay Meta for actual WhatsApp conversations (first 1,000/month free). The platform itself is on us.
            </p>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px,1fr))', gap: 16, maxWidth: 900, margin: '0 auto' }}>
            {[
              {
                name: 'Self-host',
                price: '$0',
                tag: 'Forever',
                cta: 'Clone on GitHub',
                features: ['Unlimited everything', 'No row limits', 'Bring your own infra', 'Full source code', 'Community support'],
                highlight: false,
              },
              {
                name: 'Cloud',
                price: '$0',
                tag: 'Beta',
                cta: 'Try the demo',
                features: ['Hosted by us', 'Up to 5,000 contacts', 'All features unlocked', 'Free MongoDB Atlas + Render', 'Discord support'],
                highlight: true,
              },
              {
                name: 'Agency',
                price: '$0 + Meta cost',
                tag: 'Pay only what you use',
                cta: 'Contact us',
                features: ['White-label your brand', 'Unlimited sub-tenants', 'Resell at any price', 'Priority support', 'No per-seat fees'],
                highlight: false,
              },
            ].map(p => (
              <div key={p.name} className="card" style={{
                padding: 28, position: 'relative',
                borderColor: p.highlight ? 'var(--accent)' : 'var(--border)',
                boxShadow: p.highlight ? '0 0 0 3px var(--accent-dim)' : 'none',
              }}>
                {p.highlight && (
                  <div style={{
                    position: 'absolute', top: -10, left: '50%', transform: 'translateX(-50%)',
                    background: 'var(--accent)', color: 'white', fontSize: 11, fontWeight: 700,
                    padding: '4px 10px', borderRadius: 999,
                  }}>MOST POPULAR</div>
                )}
                <div style={{ color: 'var(--text-secondary)', fontSize: 13, fontWeight: 600 }}>{p.name}</div>
                <div style={{ fontSize: 44, fontWeight: 700, marginTop: 6, fontFamily: 'var(--font-mono)' }}>{p.price}</div>
                <div style={{ color: 'var(--muted)', fontSize: 13, marginBottom: 18 }}>{p.tag}</div>
                <ul style={{ listStyle: 'none', padding: 0, margin: '0 0 22px', display: 'grid', gap: 10 }}>
                  {p.features.map(f => (
                    <li key={f} style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 14, color: 'var(--text)' }}>
                      <Check size={16} color="var(--accent-2)" /> {f}
                    </li>
                  ))}
                </ul>
                <Link to="/dashboard" className={p.highlight ? 'btn' : 'btn btn-secondary'} style={{ width: '100%', justifyContent: 'center' }}>{p.cta}</Link>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section style={{ padding: '60px 0' }}>
        <div className="landing-container">
          <div className="card" style={{
            padding: '56px 32px', textAlign: 'center',
            background: 'linear-gradient(135deg, var(--accent-dim), var(--purple-dim))',
            borderColor: 'var(--border-bright)',
          }}>
            <Zap size={36} color="var(--accent)" />
            <h2 style={{ fontSize: 32, fontWeight: 700, margin: '12px 0 10px' }}>Ship your WhatsApp business today.</h2>
            <p style={{ color: 'var(--text-secondary)', fontSize: 15, maxWidth: 600, margin: '0 auto 24px' }}>
              Stop paying $200/month for a clunky Wati clone. Self-host BotSphere AI in 5 minutes or click through the live demo right now.
            </p>
            <div style={{ display: 'flex', justifyContent: 'center', gap: 12, flexWrap: 'wrap' }}>
              <Link to="/dashboard" className="btn" style={{ padding: '12px 24px', fontSize: 15 }}>
                <PlayCircle size={18} /> Open the live demo
              </Link>
              <Link to="/onboarding" className="btn btn-secondary" style={{ padding: '12px 24px', fontSize: 15 }}>
                Connect my WhatsApp
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer style={{ borderTop: '1px solid var(--border)', padding: '32px 0', marginTop: 40 }}>
        <div className="landing-container" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 16 }}>
          <div style={{ color: 'var(--muted)', fontSize: 13 }}>© {new Date().getFullYear()} BotSphere AI. MIT licensed.</div>
          <div style={{ display: 'flex', gap: 16, color: 'var(--text-secondary)', fontSize: 13 }}>
            <Link to="/dashboard">Demo</Link>
            <Link to="/login">Log in</Link>
            <a href="https://github.com/new?template_name=botsphere-ai" target="_blank" rel="noreferrer">GitHub</a>
          </div>
        </div>
      </footer>
    </div>
  )
}

const thStyle: React.CSSProperties = {
  textAlign: 'left', padding: '14px 18px', fontSize: 13, fontWeight: 600,
  color: 'var(--text-secondary)',
}
const tdStyle: React.CSSProperties = {
  padding: '14px 18px', fontSize: 14, color: 'var(--text)',
}
