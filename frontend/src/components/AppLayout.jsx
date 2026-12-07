/**
 * AppLayout — authenticated application shell.
 *
 * Desktop: a fixed navigation rail with grouped career workflows, the signed-in
 * account and logout. Mobile: the rail becomes an accessible slide-over drawer
 * behind a compact top bar. The same links are used in both layouts, so there is
 * no duplicated menu to keep in sync.
 *
 * The drawer closes on route change, on Escape (restoring focus to the trigger)
 * and via its backdrop. Hidden mobile links are removed from the tab order with
 * `visibility: hidden` in CSS.
 */

import { useEffect, useId, useRef, useState } from 'react'
import { Link, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'
import Icon from './Icon'
import Logo from './Logo'

const STUDENT_SECTIONS = [
  {
    label: 'Overview',
    links: [{ to: '/dashboard', label: 'Dashboard', icon: 'compass' }],
  },
  {
    label: 'Plan your path',
    links: [
      { to: '/career-gap', label: 'Skill gap', icon: 'target' },
      { to: '/roadmap', label: 'Learning roadmap', icon: 'route' },
      { to: '/advisor', label: 'Career advisor', icon: 'spark' },
    ],
  },
  {
    label: 'Build evidence',
    links: [
      { to: '/profile', label: 'Profile', icon: 'users' },
      { to: '/resume', label: 'Resume', icon: 'file' },
      { to: '/assessments', label: 'Assessments', icon: 'checkCircle' },
      { to: '/verification', label: 'Verification', icon: 'shield' },
    ],
  },
  {
    label: 'Community',
    links: [{ to: '/mentors', label: 'Mentors', icon: 'graduation' }],
  },
]

const ALUMNI_SECTIONS = [
  {
    label: 'Overview',
    links: [{ to: '/dashboard', label: 'Dashboard', icon: 'compass' }],
  },
  {
    label: 'Mentoring',
    links: [
      { to: '/mentors', label: 'Mentorship requests', icon: 'graduation' },
      { to: '/profile', label: 'Mentor profile', icon: 'users' },
    ],
  },
]

const OTHER_SECTIONS = [
  {
    label: 'Account',
    links: [
      { to: '/dashboard', label: 'Dashboard', icon: 'compass' },
      { to: '/profile', label: 'Profile', icon: 'users' },
    ],
  },
]

const ROLE_LABEL = {
  student: 'Student',
  alumni: 'Alumni mentor',
  admin: 'Administrator',
}

function sectionsForRole(role) {
  if (role === 'student') return STUDENT_SECTIONS
  if (role === 'alumni') return ALUMNI_SECTIONS
  return OTHER_SECTIONS
}

export default function AppLayout({ children }) {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [openPath, setOpenPath] = useState(null)
  const menuId = useId()
  const toggleRef = useRef(null)
  const drawerRef = useRef(null)
  const menuOpen = openPath === location.pathname
  const sections = sectionsForRole(user?.role)

  const closeMenu = ({ restoreFocus = false } = {}) => {
    setOpenPath(null)
    if (restoreFocus) toggleRef.current?.focus()
  }

  // Escape closes the drawer; Tab stays inside it while it is open. Both are
  // required for the drawer to behave like an accessible modal surface.
  useEffect(() => {
    if (!menuOpen) return undefined
    const handleKeyDown = (event) => {
      if (event.key === 'Escape') {
        setOpenPath(null)
        toggleRef.current?.focus()
        return
      }
      if (event.key !== 'Tab') return
      const focusable = drawerRef.current?.querySelectorAll(
        'a[href], button:not([disabled]), [tabindex]:not([tabindex="-1"])'
      )
      if (!focusable?.length) return
      const first = focusable[0]
      const last = focusable[focusable.length - 1]
      const activeInside = drawerRef.current.contains(document.activeElement)
      if (event.shiftKey && (!activeInside || document.activeElement === first)) {
        event.preventDefault()
        last.focus()
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault()
        first.focus()
      }
    }
    document.addEventListener('keydown', handleKeyDown)
    return () => document.removeEventListener('keydown', handleKeyDown)
  }, [menuOpen])

  // Keep the page behind the drawer from scrolling on small screens.
  useEffect(() => {
    if (!menuOpen) return undefined
    const previousOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    const firstLink = drawerRef.current?.querySelector('a')
    firstLink?.focus()
    return () => {
      document.body.style.overflow = previousOverflow
    }
  }, [menuOpen])

  // Signing out intentionally ends on the sign-in page. The protected-route
  // guard would redirect here once the session clears; naming the destination
  // keeps the outcome explicit instead of depending on render ordering.
  const handleLogout = () => {
    closeMenu()
    logout()
    navigate('/login', { replace: true })
  }

  return (
    <div className="app-shell">
      <header className="app-mobilebar">
        <Logo />
        <button
          ref={toggleRef}
          type="button"
          className="app-menu-toggle"
          aria-expanded={menuOpen}
          aria-controls={menuId}
          aria-label={menuOpen ? 'Close navigation menu' : 'Open navigation menu'}
          onClick={() => setOpenPath(menuOpen ? null : location.pathname)}
        >
          <Icon name={menuOpen ? 'close' : 'menu'} size={20} />
        </button>
      </header>

      <button
        type="button"
        className={`app-backdrop${menuOpen ? ' is-open' : ''}`}
        aria-label="Dismiss navigation menu"
        tabIndex={-1}
        onClick={() => closeMenu()}
      />

      <aside
        id={menuId}
        ref={drawerRef}
        className={`app-sidebar${menuOpen ? ' is-open' : ''}`}
        aria-label="Application navigation"
      >
        <div className="app-sidebar-brand">
          <Logo />
          <span className="app-sidebar-tagline">Evidence-based career planning</span>
        </div>

        <nav className="app-sidebar-nav" aria-label="Primary">
          {sections.map((section) => (
            <div key={section.label} className="app-nav-section">
              <p className="app-nav-label">{section.label}</p>
              <ul>
                {section.links.map((link) => {
                  const active = location.pathname === link.to
                  return (
                    <li key={link.to}>
                      <Link
                        to={link.to}
                        className="app-nav-link"
                        aria-current={active ? 'page' : undefined}
                        onClick={() => closeMenu()}
                      >
                        <Icon name={link.icon} size={17} />
                        <span>{link.label}</span>
                        {active && <span className="app-nav-active-dot" aria-hidden="true" />}
                      </Link>
                    </li>
                  )
                })}
              </ul>
            </div>
          ))}
        </nav>

        <div className="app-sidebar-footer">
          <div className="app-account">
            <span className="app-avatar" aria-hidden="true">
              {user?.full_name?.[0]?.toUpperCase() || '?'}
            </span>
            <span className="app-account-copy">
              <strong>{user?.full_name || 'Signed in'}</strong>
              <span>{ROLE_LABEL[user?.role] || 'Member'}</span>
            </span>
          </div>
          <button
            type="button"
            className="app-logout"
            onClick={handleLogout}
            aria-label="Log out"
          >
            <Icon name="logout" size={16} />
            <span>Log out</span>
          </button>
        </div>
      </aside>

      <div className="app-workspace" inert={menuOpen || undefined}>
        <main id="main-content" className="app-main">
          {children || <Outlet />}
        </main>
      </div>
    </div>
  )
}
