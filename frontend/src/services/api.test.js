import { describe, it, expect } from 'vitest'
import { API_BASE_URL, formatApiError } from './api'

describe('API_BASE_URL', () => {
  it('defaults to the /api proxy path when VITE_API_URL is unset', () => {
    expect(API_BASE_URL).toBe('/api')
  })
})

describe('formatApiError', () => {
  it('returns a plain string detail unchanged', () => {
    expect(formatApiError({ response: { data: { detail: 'Not found' } } })).toBe('Not found')
  })

  it('flattens FastAPI 422 validation arrays into a readable string', () => {
    const err = {
      response: {
        data: {
          detail: [
            { loc: ['body', 'occupation'], msg: 'Field required' },
            { loc: ['body', 'state'], msg: 'Invalid value' },
          ],
        },
      },
    }
    expect(formatApiError(err)).toBe('occupation: Field required, state: Invalid value')
  })

  it('handles object details', () => {
    expect(formatApiError({ response: { data: { detail: { msg: 'Bad request' } } } })).toBe('Bad request')
  })

  it('falls back to the error message and then the default', () => {
    expect(formatApiError({ message: 'Network Error' })).toBe('Network Error')
    expect(formatApiError({}, 'Fallback text')).toBe('Fallback text')
  })
})

describe('expired-session interceptor', () => {
  it('does not clear a newer session when an old request returns 401', async () => {
    const { default: api } = await import('./api')
    localStorage.setItem('cg_token', 'new-token')
    localStorage.setItem('cg_user', '{"email":"new@example.com"}')
    const error = {
      response: { status: 401 },
      config: { url: '/profile/me', headers: { Authorization: 'Bearer old-token' } },
    }
    const rejected = api.interceptors.response.handlers[0].rejected
    await expect(rejected(error)).rejects.toBe(error)
    expect(localStorage.getItem('cg_token')).toBe('new-token')
    expect(localStorage.getItem('cg_user')).toContain('new@example.com')
    localStorage.clear()
  })
})
