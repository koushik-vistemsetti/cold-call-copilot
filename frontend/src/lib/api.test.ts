import { describe, expect, it, vi, beforeEach } from 'vitest'
import { ApiError, api, clearSession, getToken, setSession } from './api'

const fetchMock = vi.fn()
vi.stubGlobal('fetch', fetchMock)

function jsonResponse(status: number, body: unknown) {
  return Promise.resolve(new Response(JSON.stringify(body), {
    status, headers: { 'Content-Type': 'application/json' },
  }))
}

describe('api client', () => {
  beforeEach(() => {
    fetchMock.mockReset()
    clearSession()
    localStorage.clear()
  })

  it('attaches bearer token', async () => {
    setSession('tok123', 'a@b.com')
    fetchMock.mockReturnValueOnce(jsonResponse(200, { ok: true }))
    await api.get('/health')
    const [, init] = fetchMock.mock.calls[0]
    expect(init.headers.Authorization).toBe('Bearer tok123')
  })

  it('returns parsed json', async () => {
    fetchMock.mockReturnValueOnce(jsonResponse(200, { total: 3 }))
    const data = await api.get<{ total: number }>('/prospects')
    expect(data.total).toBe(3)
  })

  it('throws ApiError with envelope on failure', async () => {
    fetchMock.mockReturnValueOnce(jsonResponse(404, {
      error: { code: 'not_found', message: 'Prospect not found', details: null },
    }))
    await expect(api.get('/prospects/x')).rejects.toMatchObject({
      status: 404, code: 'not_found', message: 'Prospect not found',
    })
  })

  it('clears session on 401', async () => {
    setSession('expired', 'a@b.com')
    fetchMock.mockReturnValueOnce(jsonResponse(401, {
      error: { code: 'unauthorized', message: 'Invalid token' },
    }))
    await expect(api.get('/prospects')).rejects.toBeInstanceOf(ApiError)
    expect(getToken()).toBeNull()
  })

  it('sends idempotency key header', async () => {
    fetchMock.mockReturnValueOnce(jsonResponse(201, { id: 'c1' }))
    await api.post('/calls', { prospect_id: 'p1' }, { idempotencyKey: 'k1' })
    const [, init] = fetchMock.mock.calls[0]
    expect(init.headers['Idempotency-Key']).toBe('k1')
  })
})
