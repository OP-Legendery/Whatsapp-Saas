import { useState } from 'react'
import Layout from '../components/Layout'
import { CheckCircle, ExternalLink, Settings, Zap, Plus } from 'lucide-react'

const INTEGRATIONS = [
  { id:'shopify', name:'Shopify', emoji:'🛍️', desc:'Abandoned cart recovery, order notifications, product catalog in WhatsApp', category:'E-commerce', connected:true, events:['orders/create','checkouts/update','orders/paid'] },
  { id:'woo', name:'WooCommerce', emoji:'🛒', desc:'Sync orders, trigger flows on purchase events, send delivery updates', category:'E-commerce', connected:false, events:['woocommerce_new_order','woocommerce_payment_complete'] },
  { id:'gsheets', name:'Google Sheets', emoji:'📊', desc:'Auto-sync leads and contacts to Google Sheets in real-time', category:'Productivity', connected:true, events:['new_contact','new_lead'] },
  { id:'gcal', name:'Google Calendar', emoji:'📅', desc:'Sync bookings to Google Calendar, send meeting reminders', category:'Productivity', connected:false, events:['booking_created','booking_cancelled'] },
  { id:'zoho', name:'Zoho CRM', emoji:'🏢', desc:'Two-way sync with Zoho leads, contacts, and deals', category:'CRM', connected:false, events:['lead_created','deal_won'] },
  { id:'razorpay', name:'Razorpay', emoji:'💳', desc:'Payment links in chat, auto-receipts on payment, subscription billing', category:'Payments', connected:true, events:['payment.captured','subscription.charged'] },
  { id:'instagram', name:'Instagram DM', emoji:'📸', desc:'Unified inbox for Instagram DMs alongside WhatsApp', category:'Messaging', connected:false, events:['direct_message'] },
  { id:'typeform', name:'Typeform', emoji:'📝', desc:'Trigger WhatsApp flows when someone submits your Typeform', category:'Forms', connected:false, events:['form_response'] },
  { id:'stripe', name:'Stripe', emoji:'⚡', desc:'Accept global payments, auto-send receipts via WhatsApp', category:'Payments', connected:false, events:['payment_intent.succeeded'] },
  { id:'hubspot', name:'HubSpot', emoji:'🔶', desc:'Sync contacts, deals, and conversation history with HubSpot CRM', category:'CRM', connected:false, events:['contact.creation','deal.creation'] },
  { id:'notion', name:'Notion', emoji:'📓', desc:'Create Notion pages from WhatsApp conversations automatically', category:'Productivity', connected:false, events:['new_note','new_contact'] },
  { id:'slack', name:'Slack', emoji:'💬', desc:'Get notified in Slack for new leads, urgent messages, and escalations', category:'Notifications', connected:true, events:['new_lead','urgent_message'] },
]

const CATEGORIES = ['All', 'E-commerce', 'CRM', 'Payments', 'Productivity', 'Messaging', 'Forms', 'Notifications']

export default function IntegrationsPage() {
  const [integrations, setIntegrations] = useState(INTEGRATIONS)
  const [activeCat, setActiveCat] = useState('All')
  const [showConfig, setShowConfig] = useState<any>(null)
  const [search, setSearch] = useState('')

  const filtered = integrations.filter(i => {
    const matchCat = activeCat === 'All' || i.category === activeCat
    const matchSearch = i.name.toLowerCase().includes(search.toLowerCase())
    return matchCat && matchSearch
  })

  function toggle(id: string) {
    setIntegrations(is => is.map(i => i.id===id ? {...i, connected:!i.connected} : i))
  }

  const connectedCount = integrations.filter(i=>i.connected).length

  return (
    <Layout>
      <div className="page-header">
        <div>
          <h1 className="page-title">Integrations</h1>
          <p className="page-subtitle">{connectedCount} of {integrations.length} connected</p>
        </div>
        <div className="row">
          <input type="search" placeholder="Search integrations..." value={search} onChange={e=>setSearch(e.target.value)} style={{ width:220 }}/>
          <button className="btn btn-secondary btn-sm"><Plus size={13}/> Request Integration</button>
        </div>
      </div>

      <div className="content">
        {/* Connected Banner */}
        <div style={{ background:'linear-gradient(135deg,rgba(16,185,129,0.1),rgba(59,130,246,0.08))',border:'1px solid rgba(16,185,129,0.25)',borderRadius:'var(--radius-lg)',padding:'14px 20px',marginBottom:20,display:'flex',alignItems:'center',gap:12 }}>
          <Zap size={18} color="var(--accent-2)"/>
          <div>
            <div style={{ fontWeight:600,fontSize:14 }}>{connectedCount} integrations active</div>
            <div style={{ fontSize:12,color:'var(--muted)' }}>Your data is flowing between apps in real-time</div>
          </div>
          <div style={{ marginLeft:'auto',display:'flex',gap:8 }}>
            {integrations.filter(i=>i.connected).map(i => (
              <span key={i.id} style={{ fontSize:22 }} title={i.name}>{i.emoji}</span>
            ))}
          </div>
        </div>

        {/* Category Tabs */}
        <div style={{ display:'flex',gap:4,flexWrap:'wrap',marginBottom:20 }}>
          {CATEGORIES.map(c => (
            <button key={c} className={`btn btn-sm ${activeCat===c?'':'btn-secondary'}`} onClick={()=>setActiveCat(c)}>{c}</button>
          ))}
        </div>

        <div className="grid grid-3">
          {filtered.map(i => (
            <div key={i.id} className={`integration-card${i.connected?' connected':''}`}>
              <div style={{ display:'flex',alignItems:'center',justifyContent:'space-between' }}>
                <div style={{ fontSize:36 }}>{i.emoji}</div>
                <div style={{ display:'flex',gap:6,alignItems:'center' }}>
                  {i.connected && <CheckCircle size={16} color="var(--accent-2)"/>}
                  <button
                    className={`toggle${i.connected?' on':''}`}
                    onClick={()=>toggle(i.id)}
                    title={i.connected ? 'Disconnect' : 'Connect'}
                  />
                </div>
              </div>
              <div>
                <div className="integration-name">{i.name}</div>
                <span className="badge gray" style={{ fontSize:10 }}>{i.category}</span>
              </div>
              <div className="integration-desc">{i.desc}</div>
              <div style={{ display:'flex',gap:6,flexWrap:'wrap' }}>
                {i.events.slice(0,2).map(ev => <code key={ev} style={{ fontSize:10 }}>{ev}</code>)}
                {i.events.length > 2 && <span style={{ fontSize:10,color:'var(--muted)' }}>+{i.events.length-2} more</span>}
              </div>
              <div style={{ display:'flex',gap:6 }}>
                {i.connected ? (
                  <button className="btn btn-secondary btn-sm" style={{ flex:1 }} onClick={()=>setShowConfig(i)}><Settings size={12}/> Configure</button>
                ) : (
                  <button className="btn btn-sm" style={{ flex:1 }} onClick={()=>{ toggle(i.id); setShowConfig(i) }}>Connect</button>
                )}
                <button className="btn btn-secondary btn-icon btn-sm"><ExternalLink size={12}/></button>
              </div>
            </div>
          ))}
        </div>
      </div>

      {showConfig && (
        <div className="modal-backdrop" onClick={()=>setShowConfig(null)}>
          <div className="modal" onClick={e=>e.stopPropagation()}>
            <div className="modal-header">
              <h3 className="modal-title" style={{ display:'flex',alignItems:'center',gap:10 }}>
                <span style={{ fontSize:24 }}>{showConfig.emoji}</span> {showConfig.name} — Config
              </h3>
              <button className="btn btn-ghost btn-icon" onClick={()=>setShowConfig(null)}>✕</button>
            </div>
            <div className="col">
              {showConfig.id === 'shopify' && (
                <>
                  <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Store URL</label><input type="text" defaultValue="mystore.myshopify.com"/></div>
                  <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>API Key</label><input type="password" defaultValue="shpat_••••••••"/></div>
                </>
              )}
              {showConfig.id === 'gsheets' && (
                <>
                  <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Spreadsheet ID</label><input type="text" placeholder="1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgVE2upms"/></div>
                  <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Sheet Tab</label><input type="text" defaultValue="Leads"/></div>
                </>
              )}
              {showConfig.id === 'razorpay' && (
                <>
                  <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>API Key ID</label><input type="text" defaultValue="rzp_live_••••••••"/></div>
                  <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>API Key Secret</label><input type="password" defaultValue="••••••••"/></div>
                </>
              )}
              {showConfig.id === 'slack' && (
                <>
                  <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Webhook URL</label><input type="text" defaultValue="https://hooks.slack.com/services/..."/></div>
                  <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Channel</label><input type="text" defaultValue="#botsphere-alerts"/></div>
                </>
              )}
              {!['shopify','gsheets','razorpay','slack'].includes(showConfig.id) && (
                <div style={{ textAlign:'center',padding:'20px 0' }}>
                  <div style={{ fontSize:32,marginBottom:12 }}>{showConfig.emoji}</div>
                  <button className="btn" style={{ marginBottom:12 }}>🔗 Authorize via OAuth</button>
                  <div style={{ fontSize:12,color:'var(--muted)' }}>You'll be redirected to {showConfig.name} to grant permissions</div>
                </div>
              )}
              <div>
                <div style={{ fontWeight:600,fontSize:13,marginBottom:8 }}>Active Triggers</div>
                {showConfig.events.map((ev: string) => (
                  <div key={ev} style={{ display:'flex',alignItems:'center',justifyContent:'space-between',padding:'8px 0',borderBottom:'1px solid var(--border)' }}>
                    <code style={{ fontSize:12 }}>{ev}</code>
                    <div className="toggle on"/>
                  </div>
                ))}
              </div>
            </div>
            <div className="modal-footer">
              <button className="btn btn-danger btn-sm" onClick={()=>{ toggle(showConfig.id); setShowConfig(null) }}>Disconnect</button>
              <button className="btn btn-secondary" onClick={()=>setShowConfig(null)}>Cancel</button>
              <button className="btn" onClick={()=>setShowConfig(null)}>Save</button>
            </div>
          </div>
        </div>
      )}
    </Layout>
  )
}
