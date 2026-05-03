const KEY = 'bs_api_key'
const BASE = 'bs_api_base'

export function getApiKey(): string {
  return localStorage.getItem(KEY) || ''
}

export function setApiKey(value: string): void {
  if (value) localStorage.setItem(KEY, value)
  else localStorage.removeItem(KEY)
}

export function getApiBase(): string {
  const saved = localStorage.getItem(BASE)
  if (saved) return saved
  return import.meta.env.PROD ? '' : '/api'
}

export function setApiBase(value: string): void {
  const normalized = value.trim() || (import.meta.env.PROD ? '' : '/api')
  localStorage.setItem(BASE, normalized)
}

export interface Response<T = any> {
  data: T
  status: number
  ok: boolean
}

type Init = Omit<RequestInit, 'body'> & { body?: unknown }

async function request<T = any>(path: string, init: Init = {}): Promise<Response<T>> {
  const base = getApiBase()
  const url = path.startsWith('http') ? path : `${base}${path}`
  const headers = new Headers(init.headers as HeadersInit | undefined)
  if (init.body !== undefined) headers.set('Content-Type', 'application/json')
  const key = getApiKey()
  if (key) headers.set('Authorization', `Bearer ${key}`)

  let res: globalThis.Response
  try {
    res = await fetch(url, {
      ...init,
      headers,
      body: init.body !== undefined ? JSON.stringify(init.body) : undefined,
    })
  } catch (cause) {
    const err = new Error(`Could not reach BotSphere API at ${base || window.location.origin}`)
    ;(err as Error & { cause?: unknown }).cause = cause
    throw err
  }

  const text = await res.text()
  const data = text ? parseBody(text) : null
  if (!res.ok) {
    const detail = typeof data === 'object' && data !== null && 'detail' in data
      ? String((data as { detail: unknown }).detail)
      : `${res.status} ${res.statusText}`
    const err = new Error(detail)
    ;(err as Error & { status?: number; data?: unknown }).status = res.status
    ;(err as Error & { status?: number; data?: unknown }).data = data
    throw err
  }
  return { data: data as T, status: res.status, ok: true }
}

function parseBody(text: string): unknown {
  try { return JSON.parse(text) } catch { return text }
}

const api = {
  get:   <T = any>(path: string)                 => request<T>(path),
  post:  <T = any>(path: string, body?: unknown) => request<T>(path, { method: 'POST',  body }),
  patch: <T = any>(path: string, body?: unknown) => request<T>(path, { method: 'PATCH', body }),
  put:   <T = any>(path: string, body?: unknown) => request<T>(path, { method: 'PUT',   body }),
  del:   <T = any>(path: string)                 => request<T>(path, { method: 'DELETE' }),
}

export default api
