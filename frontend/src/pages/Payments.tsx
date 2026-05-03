import { useState } from 'react'
import Layout from '../components/Layout'
import { Plus, Link, Copy, CheckCircle, Clock, XCircle, Send } from 'lucide-react'
import api from '../api/client'

const TRANSACTIONS = [
  { id:'txn_001', contact:'Priya Sharma', amount:9999, status:'paid', method:'UPI', date:'Apr 27, 2026', note:'Monthly subscription' },
  { id:'txn_002', contact:'Amit Patel', amount:24999, status:'paid', method:'Card', date:'Apr 26, 2026', note:'Enterprise plan' },
  { id:'txn_003', contact:'Dev Kumar', amount:4999, status:'pending', method:'UPI', date:'Apr 26, 2026', note:'Growth plan' },
  { id:'txn_004', contact:'Anita Singh', amount:2500, status:'paid', method:'NetBanking', date:'Apr 25, 2026', note:'Consultation fee' },
  { id:'txn_005', contact:'Meena Gupta', amount:1999, status:'failed', method:'Card', date:'Apr 24, 2026', note:'Starter plan' },
  { id:'txn_006', contact:'Vikram Nair', amount:14999, status:'paid', method:'UPI', date:'Apr 23, 2026', note:'Growth plan annual' },
]

export default function PaymentsPage() {
  const [showCreate, setShowCreate] = useState(false)
  const [form, setForm] = useState({ contact:'', amount:'', note:'' })
  const [createdLink, setCreatedLink] = useState('')
  const [creating, setCreating] = useState(false)
  const [error, setError] = useState('')

  const total = TRANSACTIONS.filter(t=>t.status==='paid').reduce((a,t)=>a+t.amount,0)
  const pending = TRANSACTIONS.filter(t=>t.status==='pending').reduce((a,t)=>a+t.amount,0)

  async function createLink() {
    setCreating(true)
    setError('')
    try {
      const amountPaise = Math.round((Number(form.amount) || 0) * 100)
      const response = await api.post<{ short_url: string }>('/payments/link', {
        phone_number_id: 'demo_phone_001',
        user_phone: '919876543210',
        amount_paise: amountPaise,
        purpose: 'custom',
        description: form.note || `Payment request for ${form.contact || 'customer'}`,
        send_on_whatsapp: false,
      })
      setCreatedLink(response.data.short_url)
    } catch (e: any) {
      setError(e?.data?.detail || 'Could not create the payment link. Check your API settings and try again.')
    } finally {
      setCreating(false)
    }
  }

  return (
    <Layout>
      <div className="page-header">
        <div>
          <h1 className="page-title">Payments</h1>
          <p className="page-subtitle">Send payment links via WhatsApp and track collections</p>
        </div>
        <button className="btn btn-sm" onClick={()=>setShowCreate(true)}><Plus size={14}/> Create Payment Link</button>
      </div>

      <div className="content">
        <div className="grid grid-4" style={{ marginBottom:20 }}>
          {[
            { label:'Total Collected', value:`₹${total.toLocaleString()}`, color:'green' },
            { label:'Pending', value:`₹${pending.toLocaleString()}`, color:'orange' },
            { label:'Transactions', value: TRANSACTIONS.length, color:'blue' },
            { label:'Success Rate', value:'83%', color:'purple' },
          ].map((s,i)=>(
            <div key={i} className={`stat-card ${s.color}`}>
              <div className="stat-value">{s.value}</div>
              <div className="stat-label">{s.label}</div>
            </div>
          ))}
        </div>

        <div className="card" style={{ padding:0,overflow:'hidden' }}>
          <div style={{ padding:'14px 16px',borderBottom:'1px solid var(--border)',fontWeight:700,fontSize:14 }}>
            Recent Transactions
          </div>
          <table>
            <thead>
              <tr><th>Contact</th><th>Amount</th><th>Method</th><th>Status</th><th>Date</th><th>Note</th><th>Actions</th></tr>
            </thead>
            <tbody>
              {TRANSACTIONS.map(t=>(
                <tr key={t.id}>
                  <td style={{ fontWeight:600,fontSize:13 }}>{t.contact}</td>
                  <td style={{ fontWeight:700,fontSize:14,color:'var(--accent-2)' }}>₹{t.amount.toLocaleString()}</td>
                  <td><span className="badge gray">{t.method}</span></td>
                  <td>
                    {t.status==='paid' ? <span className="badge green"><CheckCircle size={10}/>Paid</span>
                    : t.status==='pending' ? <span className="badge yellow"><Clock size={10}/>Pending</span>
                    : <span className="badge red"><XCircle size={10}/>Failed</span>}
                  </td>
                  <td style={{ fontSize:12,color:'var(--muted)' }}>{t.date}</td>
                  <td style={{ fontSize:12,color:'var(--text-secondary)' }}>{t.note}</td>
                  <td>
                    <div style={{ display:'flex',gap:4 }}>
                      {t.status==='pending' && <button className="btn btn-xs"><Send size={11}/> Remind</button>}
                      {t.status==='failed' && <button className="btn btn-secondary btn-xs"><Link size={11}/> Resend</button>}
                      {t.status==='paid' && <button className="btn btn-secondary btn-xs">Receipt</button>}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {showCreate && (
        <div className="modal-backdrop" onClick={()=>{ setShowCreate(false); setCreatedLink(''); setForm({contact:'',amount:'',note:''}) }}>
          <div className="modal" onClick={e=>e.stopPropagation()}>
            <div className="modal-header">
              <h3 className="modal-title">Create Payment Link</h3>
              <button className="btn btn-ghost btn-icon" onClick={()=>{ setShowCreate(false); setCreatedLink('') }}>✕</button>
            </div>
            {!createdLink ? (
              <>
                <div className="col">
                  <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Contact / Customer</label>
                    <select value={form.contact} onChange={e=>setForm(f=>({...f,contact:e.target.value}))}>
                      <option value="">Select contact...</option>
                      <option>Priya Sharma</option><option>Amit Patel</option><option>Dev Kumar</option>
                    </select>
                  </div>
                  <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Amount (₹) *</label>
                    <input type="number" placeholder="0.00" value={form.amount} onChange={e=>setForm(f=>({...f,amount:e.target.value}))}/></div>
                  <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Description / Note</label>
                    <input type="text" placeholder="e.g. Monthly subscription" value={form.note} onChange={e=>setForm(f=>({...f,note:e.target.value}))}/></div>
                  <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Payment Gateway</label>
                    <select><option>Free local sandbox / Razorpay when configured</option></select></div>
                  <div><label style={{ fontSize:12,color:'var(--muted)',display:'block',marginBottom:4 }}>Expiry</label>
                    <select><option>24 hours</option><option>48 hours</option><option>7 days</option><option>No expiry</option></select></div>
                  {error && <div className="alert danger">{error}</div>}
                </div>
                <div className="modal-footer">
                  <button className="btn btn-secondary" onClick={()=>setShowCreate(false)}>Cancel</button>
                  <button className="btn" onClick={createLink} disabled={!form.amount || creating}>{creating ? 'Generating…' : 'Generate Link'}</button>
                </div>
              </>
            ) : (
              <>
                <div className="alert success" style={{ marginBottom:16 }}>
                  <CheckCircle size={16}/>
                  <span>Payment link created successfully!</span>
                </div>
                <div style={{ background:'var(--panel-2)',borderRadius:'var(--radius)',padding:'14px 16px',marginBottom:16 }}>
                  <div style={{ fontSize:11,color:'var(--muted)',marginBottom:6 }}>Payment Link</div>
                  <div style={{ display:'flex',alignItems:'center',gap:8 }}>
                    <code style={{ flex:1,fontSize:12,wordBreak:'break-all' }}>{createdLink}</code>
                    <button className="btn btn-secondary btn-icon btn-xs" onClick={()=>navigator.clipboard?.writeText(createdLink)}><Copy size={12}/></button>
                  </div>
                </div>
                <div style={{ display:'flex',gap:8 }}>
                  <button className="btn btn-sm flex-1"><Send size={13}/> Send via WhatsApp</button>
                  <button className="btn btn-secondary btn-sm" onClick={()=>{ setShowCreate(false); setCreatedLink('') }}>Done</button>
                </div>
              </>
            )}
          </div>
        </div>
      )}
    </Layout>
  )
}
