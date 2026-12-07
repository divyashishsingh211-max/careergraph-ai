/**
 * App — root component with routing and layout landmarks.
 *
 * Layouts:
 *   PublicLayout     marketing and auth pages with the top navigation.
 *   ProtectedLayout  signed-in workspace with the application sidebar.
 *
 * Route protection:
 *   ProtectedRoute   redirects to /login when there is no session.
 *   PublicOnlyRoute  redirects authenticated users away from auth pages.
 *
 * A single skip link precedes the chrome, and each layout exposes exactly one
 * <main> landmark. Scroll position resets on navigation.
 */

import { lazy, Suspense, useEffect } from 'react'
import { BrowserRouter, Routes, Route, Navigate, Outlet, useLocation } from 'react-router-dom'
import AuthProvider from './context/AuthProvider'
import { useAuth } from './hooks/useAuth'
import AppLayout from './components/AppLayout'
import Navbar from './components/Navbar'

const LandingPage = lazy(() => import('./pages/LandingPage'))
const LoginPage = lazy(() => import('./pages/LoginPage'))
const RegisterPage = lazy(() => import('./pages/RegisterPage'))
const DashboardPage = lazy(() => import('./pages/DashboardPage'))
const ProfilePage = lazy(() => import('./pages/ProfilePage'))
const ResumePage = lazy(() => import('./pages/ResumePage'))
const CareerGapPage = lazy(() => import('./pages/CareerGapPage'))
const RoadmapPage = lazy(() => import('./pages/RoadmapPage'))
const AssessmentsPage = lazy(() => import('./pages/AssessmentsPage'))
const MentorsPage = lazy(() => import('./pages/MentorsPage'))
const VerificationPage = lazy(() => import('./pages/VerificationPage'))
const AdvisorPage = lazy(() => import('./pages/AdvisorPage'))
const NotFoundPage = lazy(() => import('./pages/NotFoundPage'))

function Loader({ message = 'Loading page…' }) {
  return (
    <div
      className="page-container"
      style={{ textAlign: 'center', paddingTop: '5rem' }}
      role="status"
      aria-live="polite"
    >
      <span className="spinner" style={{ margin: '0 auto 1rem' }} />
      <p className="muted small">{message}</p>
    </div>
  )
}

function ProtectedRoute({ children }) {
  const { isAuthenticated, initialCheckDone } = useAuth()
  if (!initialCheckDone && localStorage.getItem('cg_token')) {
    return <Loader message="Verifying your session…" />
  }
  return isAuthenticated ? children : <Navigate to="/login" replace />
}

function PublicOnlyRoute({ children }) {
  const { isAuthenticated, initialCheckDone } = useAuth()
  if (!initialCheckDone && localStorage.getItem('cg_token')) {
    return <Loader message="Verifying your session…" />
  }
  return !isAuthenticated ? children : <Navigate to="/dashboard" replace />
}

function PublicLayout() {
  return (
    <>
      <Navbar />
      <main id="main-content">
        <Suspense fallback={<Loader />}>
          <Outlet />
        </Suspense>
      </main>
    </>
  )
}

function ProtectedLayout() {
  return (
    <ProtectedRoute>
      <AppLayout>
        <Suspense fallback={<Loader />}>
          <Outlet />
        </Suspense>
      </AppLayout>
    </ProtectedRoute>
  )
}

function ScrollToTop() {
  const { pathname } = useLocation()
  useEffect(() => {
    window.scrollTo({ top: 0, left: 0, behavior: 'auto' })
  }, [pathname])
  return null
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <ScrollToTop />
        <a className="skip-link" href="#main-content">Skip to content</a>
        <Routes>
          <Route element={<PublicLayout />}>
            <Route path="/" element={<LandingPage />} />
            <Route
              path="/login"
              element={<PublicOnlyRoute><LoginPage /></PublicOnlyRoute>}
            />
            <Route
              path="/register"
              element={<PublicOnlyRoute><RegisterPage /></PublicOnlyRoute>}
            />
            <Route path="*" element={<NotFoundPage />} />
          </Route>

          <Route element={<ProtectedLayout />}>
            <Route path="/dashboard" element={<DashboardPage />} />
            <Route path="/profile" element={<ProfilePage />} />
            <Route path="/resume" element={<ResumePage />} />
            <Route path="/career-gap" element={<CareerGapPage />} />
            <Route path="/roadmap" element={<RoadmapPage />} />
            <Route path="/assessments" element={<AssessmentsPage />} />
            <Route path="/mentors" element={<MentorsPage />} />
            <Route path="/verification" element={<VerificationPage />} />
            <Route path="/advisor" element={<AdvisorPage />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}
