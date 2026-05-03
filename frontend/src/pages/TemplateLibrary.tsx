import { useState } from 'react'
import Layout from '../components/Layout'

const LIBRARY = [
  {
    id:'tl1', name:'Order Confirmation', category:'eCommerce', lang:'en', tags:['orders','retail'],
    body:`Hello {{1}}! 🎉\n\nYour order *#{{2}}* has been confirmed.\n\n📦 Item: {{3}}\n💰 Total: ₹{{4}}\n🚚 Delivery: {{5}}\n\nTrack your order: {{6}}\n\nThank you for shopping with us! 🙏`,
    vars:['customer_name','order_id','item_name','amount','delivery_date','tracking_link'], usedBy:1240, rating:4.8
  },
  {
    id:'tl2', name:'Appointment Reminder', category:'Healthcare', lang:'en', tags:['booking','clinic'],
    body:`Hi {{1}} 👋\n\nThis is a reminder for your appointment:\n\n📅 Date: *{{2}}*\n⏰ Time: *{{3}}*\n📍 Location: {{4}}\n\nPlease reply *CONFIRM* or *RESCHEDULE*.\n\nSee you soon! 😊`,
    vars:['patient_name','date','time','location'], usedBy:890, rating:4.9
  },
  {
    id:'tl3', name:'Flash Sale Alert', category:'Marketing', lang:'en', tags:['sale','discount'],
    body:`🔥 *FLASH SALE ALERT* 🔥\n\nHi {{1}}!\n\n*{{2}}% OFF* on everything for the next *{{3}} hours*!\n\n👉 Shop now: {{4}}\n\nUse code: *{{5}}*\n\n_Offer ends at midnight. Limited stock!_`,
    vars:['customer_name','discount_pct','hours','shop_link','coupon_code'], usedBy:3400, rating:4.7
  },
  {
    id:'tl4', name:'Welcome Message', category:'Onboarding', lang:'en', tags:['welcome','new-user'],
    body:`Welcome to *{{1}}*, {{2}}! 🎉\n\nWe're excited to have you onboard.\n\nHere's what you can do:\n✅ Browse our catalog\n✅ Place orders\n✅ Track deliveries\n✅ Get instant support\n\nReply *HELP* anytime for assistance! 💬`,
    vars:['business_name','customer_name'], usedBy:2100, rating:4.9
  },
  {
    id:'tl5', name:'Payment Received', category:'Finance', lang:'en', tags:['payment','receipt'],
    body:`✅ *Payment Confirmed!*\n\nHi {{1}},\n\nWe've received your payment of *₹{{2}}* for {{3}}.\n\n🧾 Receipt ID: {{4}}\n📅 Date: {{5}}\n\nDownload receipt: {{6}}\n\nThank you! 🙏`,
    vars:['customer_name','amount','purpose','receipt_id','date','receipt_link'], usedBy:780, rating:4.8
  },
  {
    id:'tl6', name:'Abandoned Cart Recovery', category:'eCommerce', lang:'en', tags:['cart','recovery'],
    body:`Hey {{1}}! 👋\n\nYou left something behind! 🛒\n\nYour cart has:\n🛍️ {{2}}\n💰 Total: ₹{{3}}\n\nComplete your order now and get *FREE shipping*!\n\n👉 {{4}}\n\n_Offer expires in 24 hours!_`,
    vars:['customer_name','cart_items','cart_total','checkout_link'], usedBy:1890, rating:4.9
  },
  {
    id:'tl7', name:'Feedback Request', category:'Support', lang:'en', tags:['feedback','csat'],
    body:`Hi {{1}}! 😊\n\nHow was your experience with us today?\n\nRate us from 1-5:\n⭐ 1 - Poor\n⭐⭐ 2 - Fair\n⭐⭐⭐ 3 - Good\n⭐⭐⭐⭐ 4 - Great\n⭐⭐⭐⭐⭐ 5 - Excellent!\n\nYour feedback helps us improve! 🚀`,
    vars:['customer_name'], usedBy:567, rating:4.6
  },
  {
    id:'tl8', name:'Shipping Update', category:'eCommerce', lang:'en', tags:['shipping','logistics'],
    body:`📦 *Order Shipped!*\n\nHi {{1}},\n\nYour order *#{{2}}* is on the way!\n\n🚚 Courier: {{3}}\n🔍 Tracking: {{4}}\n📅 Expected: {{5}}\n\nTrack here: {{6}}`,
    vars:['customer_name','order_id','courier','tracking_id','eta','tracking_link'], usedBy:1320, rating:4.8
  },
]

const CATS = ['All','eCommerce','Marketing','Healthcare','Finance','Onboarding','Support']
const CAT_ICON: Record<string,string> = {
  eCommerce:'🛍️', Marketing:'📣', Healthcare:'🏥', Finance:'💳', Onboarding:'🚀', Support:'🛟', All:'📚'
}

export default function TemplateLibrary() {
  const [templates] = useState(LIBRARY)
  const [cat, setCat] = useState('All')
  const [search, setSearch] = useState('')
  const [preview, setPreview] = useState<any>(null)
  const [imported, setImported] = useState<Set<string>>(new Set())

  const filtered = templates.filter(t => {
    if (cat !== 'All' && t.category !== cat) return false
    if (search && !t.name.toLowerCase().includes(search.toLowerCase()) && !t.tags.some(tg=>tg.includes(search.toLowerCase()))) return false
    return true
  })

  function importTemplate(t: any) {
    setImported(prev => new Set([...prev, t.id]))
  }

  return (
    <Layout>
      <div style={{ display:'flex', justifyContent:'space-between', alignItems:'center', marginBottom:20 }}>
        <div>
          <h1 style={{ margin:0 }}>Template Library</h1>
          <div style={{ color:'#64748b', fontSize:12 }}>{templates.length} ready-to-use WhatsApp templates · Free forever</div>
        </div>
        <button className="btn btn-sm">📤 Submit Your Template</button>
      </div>

      {/* Stats */}
      <div style={{ display:'grid', gridTemplateColumns:'repeat(4,1fr)', gap:12, marginBottom:20 }}>
        {[
          { label:'Templates',    val:templates.length,                              color:'#6366f1' },
          { label:'Categories',   val:CATS.length-1,                                 color:'#22c55e' },
          { label:'Total Used',   val:templates.reduce((s,t)=>s+t.usedBy,0).toLocaleString(), color:'#f59e0b' },
          { label:'Avg Rating',   val:(templates.reduce((s,t)=>s+t.rating,0)/templates.length).toFixed(1)+'★', color:'#f97316' },
        ].map(s => (
          <div key={s.label} className="card" style={{ textAlign:'center' }}>
            <div style={{ fontSize:24, fontWeight:700, color:s.color }}>{s.val}</div>
            <div style={{ fontSize:11, color:'#64748b' }}>{s.label}</div>
          </div>
        ))}
      </div>

      {/* Filters */}
      <div style={{ display:'flex', gap:12, marginBottom:20, alignItems:'center', flexWrap:'wrap' }}>
        <input placeholder="🔍 Search templates…" value={search} onChange={e=>setSearch(e.target.value)}
          style={{ width:220 }} />
        <div style={{ display:'flex', gap:4, flexWrap:'wrap' }}>
          {CATS.map(c => (
            <button key={c} className="btn btn-sm btn-secondary" onClick={()=>setCat(c)}
              style={{ background:cat===c?'#6366f1':'', fontSize:11 }}>
              {CAT_ICON[c]} {c}
            </button>
          ))}
        </div>
      </div>

      <div style={{ display:'grid', gridTemplateColumns:preview?'1fr 400px':'repeat(2,1fr)', gap:16 }}>
        {/* Template cards */}
        <div style={{ display:'grid', gridTemplateColumns:preview?'1fr':'repeat(2,1fr)', gap:12, alignContent:'start' }}>
          {filtered.map(t => (
            <div key={t.id} className="card" style={{ border:`1px solid ${preview?.id===t.id?'#6366f1':'#334155'}`, cursor:'pointer' }}
              onClick={()=>setPreview(preview?.id===t.id?null:t)}>
              <div style={{ display:'flex', justifyContent:'space-between', marginBottom:8 }}>
                <div>
                  <div style={{ fontWeight:700, fontSize:13 }}>{t.name}</div>
                  <div style={{ fontSize:10, color:'#64748b' }}>{CAT_ICON[t.category]} {t.category}</div>
                </div>
                <div style={{ textAlign:'right' }}>
                  <div style={{ fontSize:13, color:'#f59e0b' }}>{'★'.repeat(Math.round(t.rating))}</div>
                  <div style={{ fontSize:10, color:'#64748b' }}>{t.rating}</div>
                </div>
              </div>

              <div style={{ display:'flex', gap:4, flexWrap:'wrap', marginBottom:8 }}>
                {t.tags.map(tg => (
                  <span key={tg} style={{ fontSize:9, padding:'1px 6px', borderRadius:99, background:'#6366f122', color:'#818cf8' }}>#{tg}</span>
                ))}
              </div>

              <div style={{ fontSize:11, color:'#64748b', marginBottom:10 }}>
                {t.vars.length} variables · Used by {t.usedBy.toLocaleString()} businesses
              </div>

              <div style={{ display:'flex', gap:6 }}>
                {imported.has(t.id) ? (
                  <span style={{ fontSize:11, color:'#22c55e', fontWeight:600 }}>✅ Imported</span>
                ) : (
                  <button className="btn btn-sm" style={{ fontSize:11 }} onClick={e=>{e.stopPropagation();importTemplate(t)}}>
                    📥 Import
                  </button>
                )}
                <button className="btn btn-sm btn-secondary" style={{ fontSize:11 }} onClick={e=>{e.stopPropagation();setPreview(t)}}>
                  👁 Preview
                </button>
              </div>
            </div>
          ))}
        </div>

        {/* Preview panel */}
        {preview && (
          <div className="card" style={{ position:'sticky', top:0, height:'fit-content', border:'1px solid #6366f1' }}>
            <div style={{ display:'flex', justifyContent:'space-between', marginBottom:12 }}>
              <div style={{ fontWeight:700 }}>📱 Preview: {preview.name}</div>
              <button onClick={()=>setPreview(null)} style={{ background:'none', border:'none', cursor:'pointer', color:'#64748b', fontSize:18 }}>×</button>
            </div>

            {/* Phone mockup */}
            <div style={{ background:'#1a2332', border:'6px solid #334155', borderRadius:20, padding:16, marginBottom:14 }}>
              <div style={{ background:'#202c33', borderRadius:10, padding:12 }}>
                <div style={{ fontSize:9, color:'#8696a0', marginBottom:6 }}>Today, 10:30 AM</div>
                <div style={{ background:'#005c4b', borderRadius:'10px 10px 10px 2px', padding:'8px 10px', maxWidth:'85%' }}>
                  <div style={{ fontSize:11, color:'white', whiteSpace:'pre-wrap', lineHeight:1.5 }}>
                    {preview.body
                      .replace(/\*(.+?)\*/g, (_:any,m:string) => m.toUpperCase())
                      .replace(/{{(\d+)}}/g, (_:any,n:string) => `[${preview.vars[parseInt(n)-1] || 'value'}]`)}
                  </div>
                  <div style={{ fontSize:9, color:'rgba(255,255,255,0.5)', textAlign:'right', marginTop:4 }}>✓✓ Delivered</div>
                </div>
              </div>
            </div>

            {/* Variables */}
            <div style={{ marginBottom:12 }}>
              <div style={{ fontSize:11, color:'#64748b', fontWeight:700, marginBottom:6 }}>VARIABLES REQUIRED</div>
              {preview.vars.map((v:string, i:number) => (
                <div key={i} style={{ display:'flex', gap:8, alignItems:'center', marginBottom:4 }}>
                  <span style={{ fontSize:10, background:'#6366f122', color:'#818cf8', padding:'1px 6px', borderRadius:4, fontFamily:'monospace' }}>{`{{${i+1}}}`}</span>
                  <span style={{ fontSize:12, color:'#94a3b8' }}>{v.replace(/_/g,' ')}</span>
                </div>
              ))}
            </div>

            <div style={{ display:'flex', gap:6, flexDirection:'column' }}>
              {imported.has(preview.id) ? (
                <span style={{ color:'#22c55e', fontWeight:600, fontSize:12 }}>✅ Already imported to your account</span>
              ) : (
                <button className="btn btn-sm" onClick={()=>importTemplate(preview)}>📥 Import Template</button>
              )}
              <button className="btn btn-sm btn-secondary">📋 Copy Body Text</button>
            </div>
          </div>
        )}
      </div>
    </Layout>
  )
}
