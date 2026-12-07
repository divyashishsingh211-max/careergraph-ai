import { beforeEach, describe, expect, it, vi } from 'vitest'
import { act, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import AuthProvider from './AuthProvider'
import { useAuth } from '../hooks/useAuth'

vi.mock('../services/api', () => ({
  authAPI: { me: vi.fn(), login: vi.fn(), register: vi.fn() },
  formatApiError: (_err, fallback) => fallback,
}))
import { authAPI } from '../services/api'

function Consumer() {
  const auth = useAuth()
  return <div>
    <span data-testid="session">{auth.initialCheckDone ? (auth.user?.email || 'signed out') : 'checking'}</span>
    {auth.error && <p role="alert">{auth.error}</p>}
    <button onClick={auth.logout}>Sign out</button>
  </div>
}

beforeEach(() => { localStorage.clear(); vi.resetAllMocks() })

describe('session restoration', () => {
  it('does not authenticate a cached user without a token', () => {
    localStorage.setItem('cg_user', JSON.stringify({ email: 'old@example.com' }))
    render(<AuthProvider><Consumer /></AuthProvider>)
    expect(screen.getByTestId('session')).toHaveTextContent('signed out')
    expect(localStorage.getItem('cg_user')).toBeNull()
    expect(authAPI.me).not.toHaveBeenCalled()
  })

  it('restores a session only after verification', async () => {
    localStorage.setItem('cg_token', 'valid')
    authAPI.me.mockResolvedValue({ data: { email: 'verified@example.com' } })
    render(<AuthProvider><Consumer /></AuthProvider>)
    expect(await screen.findByText('verified@example.com')).toBeInTheDocument()
  })

  it('does not restore a session after logout while verification is pending', async () => {
    localStorage.setItem('cg_token', 'old')
    let resolve
    authAPI.me.mockReturnValue(new Promise((r) => { resolve = r }))
    render(<AuthProvider><Consumer /></AuthProvider>)
    await userEvent.click(screen.getByRole('button', { name: 'Sign out' }))
    await act(async () => resolve({ data: { email: 'old@example.com' } }))
    await waitFor(() => expect(screen.getByTestId('session')).toHaveTextContent('signed out'))
    expect(localStorage.getItem('cg_token')).toBeNull()
    expect(localStorage.getItem('cg_user')).toBeNull()
  })

  it('does not trust cached identity when verification fails due to network', async () => {
    localStorage.setItem('cg_token', 'old')
    localStorage.setItem('cg_user', JSON.stringify({ email: 'cached@example.com' }))
    authAPI.me.mockRejectedValue(new Error('offline'))
    render(<AuthProvider><Consumer /></AuthProvider>)
    expect(await screen.findByRole('alert')).toHaveTextContent('Could not verify your session')
    expect(screen.getByTestId('session')).toHaveTextContent('signed out')
    expect(localStorage.getItem('cg_user')).toBeNull()
  })
})
