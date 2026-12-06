import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'

vi.mock('../hooks/useAuth', () => ({
  useAuth: () => ({ user: { role: 'student', full_name: 'Test Student', email: 'student@example.com' } }),
}))
vi.mock('../services/api', () => ({
  profileAPI: { getMeProfile: vi.fn(), getAlumniMentors: vi.fn() },
  healthAPI: { check: vi.fn() },
  mentorshipAPI: { listRequests: vi.fn() },
  resumeAPI: { getLatestResume: vi.fn() },
  careerAPI: { getGapAnalysis: vi.fn() },
  roadmapAPI: { getCurrent: vi.fn() },
  assessmentAPI: { history: vi.fn() },
  verificationAPI: { getStatus: vi.fn() },
  formatApiError: (_err, fallback) => fallback,
}))

import DashboardPage from './DashboardPage'
import { profileAPI, healthAPI, mentorshipAPI, resumeAPI, careerAPI, roadmapAPI, assessmentAPI, verificationAPI } from '../services/api'

const missing = () => Promise.reject({ response: { status: 404 } })

beforeEach(() => {
  vi.resetAllMocks()
  profileAPI.getMeProfile.mockResolvedValue({ data: { completion_percentage: 80, student_profile: { skills: [], target_role: 'Backend Developer' } } })
  profileAPI.getAlumniMentors.mockResolvedValue({ data: [] })
  healthAPI.check.mockResolvedValue({ data: { status: 'ok', database: 'connected' } })
  mentorshipAPI.listRequests.mockResolvedValue({ data: [] })
  resumeAPI.getLatestResume.mockImplementation(missing)
  careerAPI.getGapAnalysis.mockImplementation(missing)
  roadmapAPI.getCurrent.mockImplementation(missing)
  assessmentAPI.history.mockResolvedValue({ data: [] })
  verificationAPI.getStatus.mockResolvedValue({ data: {} })
})

describe('DashboardPage', () => {
  it('does not report normal missing data as a service failure', async () => {
    render(<MemoryRouter><DashboardPage /></MemoryRouter>)
    expect(await screen.findByText('Welcome back, Test')).toBeInTheDocument()
    expect(screen.queryByText('No target role yet')).not.toBeInTheDocument()
    expect(screen.queryByText(/Could not load:/)).not.toBeInTheDocument()
    expect(screen.getByText('Not specified')).toBeInTheDocument()
  })

  it('distinguishes failed widgets and mentorship requests from empty results', async () => {
    assessmentAPI.history.mockRejectedValue(new Error('offline'))
    mentorshipAPI.listRequests.mockRejectedValue(new Error('offline'))
    render(<MemoryRouter><DashboardPage /></MemoryRouter>)
    expect(await screen.findByText(/Could not load: Assessments/)).toBeInTheDocument()
    expect(await screen.findByText(/Could not load mentorship requests/)).toBeInTheDocument()
    expect(screen.queryByText('No assessments yet')).not.toBeInTheDocument()
  })

  it('does not render a fabricated zero-percent profile when profile loading fails', async () => {
    profileAPI.getMeProfile.mockRejectedValue(new Error('offline'))
    render(<MemoryRouter><DashboardPage /></MemoryRouter>)
    expect(await screen.findByText(/could not load your profile/i)).toBeInTheDocument()
    expect(screen.queryByText('0%')).not.toBeInTheDocument()
  })
})
