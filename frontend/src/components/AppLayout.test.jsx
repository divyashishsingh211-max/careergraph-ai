/**
 * AppLayout tests.
 *
 * The shell is the primary navigation for signed-in users, so these tests pin
 * the parts that are easy to break: role-specific sections, the active-route
 * marker, drawer open/close behaviour (including Escape and backdrop), logout,
 * and the single main landmark used by the skip link.
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Routes, Route } from 'react-router-dom'

const auth = vi.hoisted(() => ({
  user: null,
  logout: vi.fn(),
}))

vi.mock('../hooks/useAuth', () => ({
  useAuth: () => ({ user: auth.user, logout: auth.logout }),
}))

import AppLayout from './AppLayout'

const STUDENT = { role: 'student', full_name: 'Aarav Sharma', email: 'aarav@example.com' }
const ALUMNI = { role: 'alumni', full_name: 'Meera Rao', email: 'meera@example.com' }

function renderShell(initialPath = '/dashboard') {
  return render(
    <MemoryRouter initialEntries={[initialPath]}>
      <Routes>
        <Route path="/login" element={<h1>Sign in page</h1>} />
        <Route element={<AppLayout />}>
          <Route path="/dashboard" element={<h1>Dashboard page</h1>} />
          <Route path="/profile" element={<h1>Profile page</h1>} />
          <Route path="/roadmap" element={<h1>Roadmap page</h1>} />
          <Route path="*" element={<h1>Other page</h1>} />
          <Route path="/" element={<h1>Home page</h1>} />
        </Route>
      </Routes>
    </MemoryRouter>
  )
}

describe('AppLayout', () => {
  beforeEach(() => {
    auth.user = STUDENT
    auth.logout.mockClear()
  })

  it('groups student workflows and marks the current route', () => {
    renderShell('/roadmap')

    expect(screen.getByRole('navigation', { name: 'Primary' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Skill gap' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Assessments' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Mentors' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Learning roadmap' }))
      .toHaveAttribute('aria-current', 'page')
    expect(screen.getByRole('link', { name: 'Dashboard' }))
      .not.toHaveAttribute('aria-current')
  })

  it('shows mentoring-focused navigation for alumni', () => {
    auth.user = ALUMNI
    renderShell()

    expect(screen.getByRole('link', { name: 'Mentorship requests' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Mentor profile' })).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'Resume' })).not.toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'Assessments' })).not.toBeInTheDocument()
    expect(screen.getByText('Alumni mentor')).toBeInTheDocument()
  })

  it('opens the drawer with the trigger and closes it again', async () => {
    const user = userEvent.setup()
    renderShell()

    const toggle = screen.getByRole('button', { name: 'Open navigation menu' })
    expect(toggle).toHaveAttribute('aria-expanded', 'false')

    await user.click(toggle)

    const close = screen.getByRole('button', { name: 'Close navigation menu' })
    expect(close).toHaveAttribute('aria-expanded', 'true')
    expect(document.getElementById(close.getAttribute('aria-controls'))).toBeInTheDocument()

    await user.click(close)
    expect(screen.getByRole('button', { name: 'Open navigation menu' }))
      .toHaveAttribute('aria-expanded', 'false')
  })

  it('closes on Escape and restores focus to the trigger', async () => {
    const user = userEvent.setup()
    renderShell()

    const toggle = screen.getByRole('button', { name: 'Open navigation menu' })
    await user.click(toggle)
    await user.keyboard('{Escape}')

    const closed = screen.getByRole('button', { name: 'Open navigation menu' })
    expect(closed).toHaveAttribute('aria-expanded', 'false')
    expect(closed).toHaveFocus()
  })

  it('closes via the backdrop', async () => {
    const user = userEvent.setup()
    renderShell()

    await user.click(screen.getByRole('button', { name: 'Open navigation menu' }))
    await user.click(screen.getByRole('button', { name: 'Dismiss navigation menu' }))

    expect(screen.getByRole('button', { name: 'Open navigation menu' }))
      .toHaveAttribute('aria-expanded', 'false')
  })

  it('closes after navigating from the drawer', async () => {
    const user = userEvent.setup()
    const { container } = renderShell('/dashboard')

    await user.click(screen.getByRole('button', { name: 'Open navigation menu' }))
    const drawer = container.querySelector('.app-sidebar')
    await user.click(within(drawer).getByRole('link', { name: 'Profile' }))

    expect(screen.getByRole('heading', { name: 'Profile page' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Open navigation menu' }))
      .toHaveAttribute('aria-expanded', 'false')
  })

  it('traps Tab inside the open drawer and makes the page inert', async () => {
    const user = userEvent.setup()
    const { container } = renderShell()

    await user.click(screen.getByRole('button', { name: 'Open navigation menu' }))

    const drawer = container.querySelector('.app-sidebar')
    expect(container.querySelector('.app-workspace')).toHaveAttribute('inert')
    expect(within(drawer).getAllByRole('link')[0]).toHaveFocus()

    const logout = within(drawer).getByRole('button', { name: 'Log out' })
    logout.focus()
    await user.tab()
    expect(within(drawer).getAllByRole('link')[0]).toHaveFocus()

    await user.tab({ shift: true })
    expect(logout).toHaveFocus()
  })

  it('logs out and returns to the sign-in page', async () => {
    const user = userEvent.setup()
    renderShell()

    await user.click(screen.getByRole('button', { name: 'Log out' }))

    expect(auth.logout).toHaveBeenCalledTimes(1)
    expect(screen.getByRole('heading', { name: 'Sign in page' })).toBeInTheDocument()
  })

  it('renders exactly one main landmark for the skip link target', () => {
    renderShell()

    const mains = document.querySelectorAll('main')
    expect(mains).toHaveLength(1)
    expect(mains[0]).toHaveAttribute('id', 'main-content')
  })
})
