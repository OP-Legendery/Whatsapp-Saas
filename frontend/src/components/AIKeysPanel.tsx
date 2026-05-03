import { useEffect, useState } from 'react'
import api from '../api/client'
import { Sparkles, ExternalLink, Trash2, CheckCircle2, AlertCircle, Eye, EyeOff } from 'lucide-react'

interface ProviderSpec {
  id: string
  name: string
  free_tier: string
  signup_url: string
  default_model: string
  available_models: string[]
}

interface KeyEntry {
  provider: string
  default_model: string | null
  key_preview: string
  configured_at: string | null
  updated_at: string | null
}

export default function AIKeysPanel() {
  const [providers, setProviders] = useState<ProviderSpec[]>([])
  const [keys, setKeys]           = useState<KeyEntry[]>([])
  const [selected, setSelected]   = useState<string>('groq')
  const [apiKey, setApiKey]       = useState('')
  const [model, setModel]         = useState('')
  const [showKey, setShowKey]     = useState(false)
  const [saving, setSaving]       = useState(false)
  const [testing, setTesting]     = useState(false)
  const [testOut, setTestOut]     = useState('')
  const [err, setErr]             = useState('')
  const [info, setInfo]           = useState('')

  async function reload() {
    try {
      const [p, k] = await Promise.all([
        api.get<{ providers: ProviderSpec[] }>('/llm/providers'),
        api.get<{ keys: KeyEntry[] }>('/llm/keys'),
      ])
      setProviders(p.data.providers)
      setKeys(k.data.keys)
      if (!selected) setSelected(p.data.providers[0]?.id || 'groq')
    } catch (e: any) {
      setErr(e?.data?.detail || e?.message || 'Failed to load AI key catalogue')
    }
  }

  useEffect(() => { void reload() /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, [])

  const spec = providers.find(p => p.id === selected)

  async function save() {
    setErr(''); setInfo(''); setSaving(true)
    try {
      await api.post('/llm/keys', {
        provider: selected,
        api_key: apiKey,
        default_model: model || spec?.default_model,
      })
      setInfo(`${spec?.name} key saved.`)
      setApiKey('')
      await reload()
    } catch (e: any) {
      setErr(e?.data?.detail || e?.message || 'Save failed')
    } finally { setSaving(false) }
  }

  async function remove(provider: string) {
    if (!confirm(`Remove the ${provider} key?`)) return
    try {
      await api.del(`/llm/keys/${provider}`)
      await reload()
    } catch (e: any) {
      setErr(e?.data?.detail || 'Delete failed')
    }
  }

  async function testKey() {
    setErr(''); setTestOut(''); setTesting(true)
    try {
      const r = await api.post<{ text: string; model: string; provider: string }>('/llm/chat', {
        provider: selected,
        messages: [
          { role: 'system', content: 'Reply with a single short sentence confirming you are working.' },
          { role: 'user',   content: 'Hello, are you online?' },
        ],
      })
      setTestOut(`${r.data.provider} (${r.data.model}): ${r.data.text}`)
    } catch (e: any) {
      setErr(e?.data?.detail || e?.message || 'Test failed')
    } finally { setTesting(false) }
  }

  return (
    <div>
      <div className="card" style={{ marginBottom: 16 }}>
        <div style={{ display: 'flex', alignItems: 'flex-start', gap: 12, marginBottom: 12 }}>
          <Sparkles size={20} color="var(--purple)" />
          <div>
            <div style={{ fontWeight: 700 }}>Bring your own AI key</div>
            <div style={{ fontSize: 12, color: 'var(--text-secondary)', marginTop: 4, lineHeight: 1.6 }}>
              BotSphere proxies AI requests through your free-tier provider so AI features cost you exactly $0.
              Pick a provider, paste a key, save. Your key is stored only on the server, never returned to the browser.
            </div>
          </div>
        </div>

        {/* Configured keys */}
        {keys.length > 0 && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 8, marginTop: 8 }}>
            {keys.map(k => (
              <div key={k.provider} style={{
                display: 'flex', alignItems: 'center', justifyContent: 'space-between',
                padding: '10px 14px', background: 'var(--panel-2)',
                border: '1px solid var(--border)', borderRadius: 8,
              }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                  <CheckCircle2 size={16} color="var(--accent-2)" />
                  <div>
                    <div style={{ fontWeight: 600, fontSize: 13 }}>
                      {providers.find(p => p.id === k.provider)?.name || k.provider}
                    </div>
                    <div style={{ fontSize: 11, color: 'var(--text-secondary)' }}>
                      {k.key_preview} · {k.default_model || '—'}
                      {k.key_preview === '(env)' && ' (server env)'}
                    </div>
                  </div>
                </div>
                {k.key_preview !== '(env)' && (
                  <button onClick={() => remove(k.provider)} className="btn btn-sm btn-ghost"
                          style={{ color: 'var(--danger)' }}>
                    <Trash2 size={14} />
                  </button>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Add / replace */}
      <div className="card">
        <div style={{ fontWeight: 700, marginBottom: 14 }}>Add or replace key</div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))', gap: 8, marginBottom: 14 }}>
          {providers.map(p => (
            <button
              key={p.id}
              onClick={() => { setSelected(p.id); setModel(p.default_model) }}
              className="card-sm"
              style={{
                cursor: 'pointer', textAlign: 'left',
                border: `1px solid ${selected === p.id ? 'var(--accent)' : 'var(--border)'}`,
                background: selected === p.id ? 'var(--accent-dim)' : 'var(--panel-2)',
                padding: 12,
              }}
            >
              <div style={{ fontWeight: 700, fontSize: 13 }}>{p.name}</div>
              <div style={{ fontSize: 11, color: 'var(--text-secondary)', marginTop: 4 }}>{p.free_tier}</div>
            </button>
          ))}
        </div>

        {spec && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <a href={spec.signup_url} target="_blank" rel="noreferrer"
               style={{ fontSize: 12, color: 'var(--accent)', display: 'inline-flex', alignItems: 'center', gap: 4 }}>
              Get a free {spec.name} API key <ExternalLink size={12} />
            </a>
            <div>
              <label style={{ fontSize: 12, color: 'var(--text-secondary)', display: 'block', marginBottom: 4 }}>
                {spec.name} API key
              </label>
              <div style={{ position: 'relative' }}>
                <input
                  type={showKey ? 'text' : 'password'}
                  value={apiKey}
                  onChange={e => setApiKey(e.target.value)}
                  placeholder={`Paste your ${spec.name} key`}
                  style={{ paddingRight: 36 }}
                />
                <button
                  onClick={() => setShowKey(s => !s)}
                  style={{
                    position: 'absolute', right: 6, top: 6, background: 'transparent', border: 'none',
                    color: 'var(--text-secondary)', cursor: 'pointer', padding: 6,
                  }}
                >
                  {showKey ? <EyeOff size={14} /> : <Eye size={14} />}
                </button>
              </div>
            </div>
            <div>
              <label style={{ fontSize: 12, color: 'var(--text-secondary)', display: 'block', marginBottom: 4 }}>
                Default model
              </label>
              <select value={model || spec.default_model} onChange={e => setModel(e.target.value)}>
                {spec.available_models.map(m => <option key={m} value={m}>{m}</option>)}
              </select>
            </div>

            {err && (
              <div style={{ color: '#fecaca', fontSize: 12, background: 'rgba(239,68,68,0.12)',
                            padding: '8px 12px', borderRadius: 8, display: 'flex', alignItems: 'center', gap: 6 }}>
                <AlertCircle size={14} /> {err}
              </div>
            )}
            {info && (
              <div style={{ color: 'var(--accent-2)', fontSize: 12, background: 'rgba(16,185,129,0.10)',
                            padding: '8px 12px', borderRadius: 8 }}>
                {info}
              </div>
            )}

            <div style={{ display: 'flex', gap: 8 }}>
              <button className="btn btn-sm" onClick={save} disabled={saving || apiKey.length < 8}>
                {saving ? 'Saving…' : 'Save key'}
              </button>
              <button className="btn btn-sm btn-secondary" onClick={testKey} disabled={testing}>
                {testing ? 'Testing…' : 'Test connection'}
              </button>
            </div>
            {testOut && (
              <div style={{ fontSize: 12, color: 'var(--text)', background: 'var(--panel-2)',
                            border: '1px solid var(--border)', padding: '8px 12px', borderRadius: 8 }}>
                <CheckCircle2 size={12} color="var(--accent-2)" /> {testOut}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
