/**
 * CareerGapPage tests — Phase 4 UI.
 *
 * The API layer is mocked; these tests verify the page renders the backend's
 * deterministic readiness result (score, band, matched/missing skills,
 * explanation and disclaimer) and re-runs the analysis when the target
 * occupation changes.
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'

vi.mock('../services/api', () => ({
  careerAPI: {
    listOccupations: vi.fn(),
    getOccupation: vi.fn(),
    getGapAnalysis: vi.fn(),
    getRecommendations: vi.fn(),
    getOpportunities: vi.fn(),
  },
  profileAPI: { getMeProfile: vi.fn() },
  formatApiError: (_e, fallback) => fallback,
}))

import CareerGapPage from './CareerGapPage'
import { careerAPI, profileAPI } from '../services/api'

const GAP = {
  occupation_key: 'frontend-developer',
  occupation_name: 'Frontend Developer',
  occupation_category: 'Software Engineering',
  target_source: 'profile.target_role',
  readiness_score: 25,
  readiness_band: 'Emerging',
  matched_count: 1,
  required_count: 4,
  matched_skills: [
    { name: 'Python', category: 'Languages', weight: 4, matched: true, user_level: 'advanced', rationale: '' },
  ],
  missing_skills: [
    { name: 'REST APIs', category: 'Concepts & Architecture', weight: 3, matched: false, user_level: null, rationale: '' },
    { name: 'React', category: 'Frameworks & Libraries', weight: 5, matched: false, user_level: null, rationale: '' },
    { name: 'TypeScript', category: 'Languages', weight: 3, matched: false, user_level: null, rationale: '' },
  ],
  bonus_skills: [],
  missing_bonus_skills: [],
  unknown_skills: ['Underwater Basket Weaving'],
  contributions: [],
  explanation: 'Frontend Developer: you cover 1 of 4 required skills.',
  disclaimer: 'It is a deterministic coverage metric, not a probability of getting hired.',
}

const RECOMMENDATIONS = {
  input_source: 'latest_resume',
  resume_id: 7,
  query_skill_count: 9,
  dataset: 'O*NET',
  dataset_version: '31.0',
  license: 'CC BY 4.0',
  attribution: 'U.S. Department of Labor, Employment and Training Administration.',
  methodology: 'TF-IDF cosine similarity over O*NET text.',
  disclaimer: 'Lexical similarity only; not a probability of employment.',
  recommendations: [
    {
      code: '15-1252.00',
      title: 'Software Developers',
      description: 'Develop software applications.',
      similarity: 0.6543,
      matched_terms: ['react', 'javascript', 'api'],
      matched_software_skills: [
        { skill: 'React', onet_example: 'React', hot_technology: true },
        { skill: 'JavaScript', onet_example: 'JavaScript', hot_technology: false },
      ],
      onet_url: 'https://www.onetonline.org/link/summary/15-1252.00',
    },
  ],
}

const OPPORTUNITIES = {
  available: true,
  stale: false,
  cached: false,
  fetched_at: '2026-12-06T05:40:00+00:00',
  source: 'Jobicy',
  source_url: 'https://jobicy.com',
  documentation_url: 'https://jobi.cy/apidocs',
  attribution: 'Remote job listings are provided by Jobicy and link to the original Jobicy listing. Jobicy is credited as the source.',
  returned_count: 1,
  items: [
    {
      id: 101,
      source: 'Jobicy',
      title: 'Junior Python Developer',
      company: 'Example Remote Ltd',
      location: 'APAC',
      remote: true,
      employment_types: ['Full-Time'],
      level: 'Junior',
      industries: ['Software Engineering'],
      url: 'https://jobicy.com/jobs/101-junior-python-developer',
      excerpt: 'Build APIs with Python and SQL.',
      salary: { minimum: 12000, maximum: 18000, currency: 'USD', period: 'yearly' },
      published_at: '2026-12-05T10:00:00+00:00',
      expires_at: null,
      detected_skills: ['Python', 'SQL', 'Docker'],
      matched_skills: ['Python', 'SQL'],
      missing_skills: ['Docker'],
      match_score: 67,
      match_explanation: 'Matches 2 of 3 detected skills (Python, SQL). Skills to explore: Docker.',
      attribution: 'Listing data by Jobicy (jobicy.com).',
    },
  ],
  notice: null,
  filters: { query: 'python', employment_type: 'internship', remote_only: true },
  methodology: 'Live remote-listing search through Jobicy’s public API.',
  disclaimer: 'External listings may close or change at any time.',
}

function renderPage() {
  return render(
    <MemoryRouter>
      <CareerGapPage />
    </MemoryRouter>
  )
}

beforeEach(() => {
  vi.clearAllMocks()
  careerAPI.listOccupations.mockResolvedValue({
    data: [
      { key: 'frontend-developer', name: 'Frontend Developer', description: 'Frontend role' },
      { key: 'backend-developer', name: 'Backend Developer', description: 'Backend role' },
    ],
  })
  profileAPI.getMeProfile.mockResolvedValue({
    data: { student_profile: { target_role: 'Frontend Developer' } },
  })
  careerAPI.getGapAnalysis.mockResolvedValue({ data: GAP })
  careerAPI.getRecommendations.mockResolvedValue({ data: RECOMMENDATIONS })
})

describe('CareerGapPage', () => {
  it('analyses the saved target role on load and renders the result', async () => {
    renderPage()

    expect(await screen.findByTestId('gap-analysis')).toBeInTheDocument()
    expect(careerAPI.getGapAnalysis).toHaveBeenCalledWith('Frontend Developer')

    expect(screen.getByText('25%')).toBeInTheDocument()
    expect(screen.getByText('Emerging')).toBeInTheDocument()
    expect(screen.getByText('1/4 required skills covered')).toBeInTheDocument()
    expect(screen.getByRole('progressbar')).toHaveAttribute('aria-valuenow', '25')
  })

  it('shows matched, missing and unknown skills, plus the disclaimer', async () => {
    renderPage()
    await screen.findByTestId('gap-analysis')

    // Matched section contains Python.
    expect(screen.getByText('Matched required skills (1)')).toBeInTheDocument()
    expect(screen.getByText('Python')).toBeInTheDocument()

    // Missing section.
    expect(screen.getByText('Missing required skills (3)')).toBeInTheDocument()
    expect(screen.getByText('REST APIs')).toBeInTheDocument()

    // Unknown skills are reported, not silently dropped.
    expect(screen.getByText('Underwater Basket Weaving')).toBeInTheDocument()

    // Disclaimer makes the metric's meaning explicit.
    expect(screen.getByText(/not a probability of getting hired/i)).toBeInTheDocument()
  })

  it('re-runs the analysis when a different occupation is chosen', async () => {
    const user = userEvent.setup()
    renderPage()
    await screen.findByTestId('gap-analysis')

    await user.selectOptions(screen.getByLabelText('Target occupation'), 'backend-developer')

    const backendGap = { ...GAP, occupation_key: 'backend-developer', occupation_name: 'Backend Developer' }
    careerAPI.getGapAnalysis.mockResolvedValue({ data: backendGap })

    await user.click(screen.getByRole('button', { name: 'Analyze gap' }))

    expect(careerAPI.getGapAnalysis).toHaveBeenLastCalledWith('backend-developer')
    // Scope to the result panel: the <option> also contains the role name.
    const panel = await screen.findByTestId('gap-analysis')
    expect(within(panel).getByText('Backend Developer')).toBeInTheDocument()
  })

  it('prompts the student to choose an occupation when none is set', async () => {
    profileAPI.getMeProfile.mockResolvedValue({ data: { student_profile: { target_role: null } } })
    const badRequest = Object.assign(new Error('no target'), { response: { status: 400 } })
    careerAPI.getGapAnalysis.mockRejectedValue(badRequest)

    renderPage()

    expect(await screen.findByText(/Select a target occupation/i)).toBeInTheDocument()
    expect(screen.queryByTestId('gap-analysis')).not.toBeInTheDocument()
  })

  it('shows attributed O*NET suggestions with lexical-overlap wording', async () => {
    renderPage()

    const panel = await screen.findByTestId('occupation-recommendations')
    expect(within(panel).getByText('Suggested occupations')).toBeInTheDocument()
    expect(within(panel).getByText('O*NET 31.0')).toBeInTheDocument()
    expect(within(panel).getByText('Software Developers')).toBeInTheDocument()
    expect(within(panel).getByText('65% lexical overlap')).toBeInTheDocument()
    expect(within(panel).getByText(/latest resume text/i)).toBeInTheDocument()
    expect(within(panel).getAllByText(/not a probability/i).length).toBeGreaterThan(0)
    expect(
      within(panel).getByRole('link', { name: /Software Developers on O\*NET/i })
    ).toHaveAttribute('href', 'https://www.onetonline.org/link/summary/15-1252.00')
  })

  it('hides suggestions when there is not enough profile data', async () => {
    careerAPI.getRecommendations.mockRejectedValue(
      Object.assign(new Error('no data'), { response: { status: 400 } })
    )

    renderPage()
    await screen.findByTestId('gap-analysis')

    expect(screen.queryByTestId('occupation-recommendations')).not.toBeInTheDocument()
  })

  it('offers a link to build the roadmap', async () => {
    renderPage()
    await screen.findByTestId('gap-analysis')
    const link = screen.getByRole('link', { name: /Build my learning roadmap/i })
    expect(link).toHaveAttribute('href', '/roadmap')
  })

  it('searches attributed Jobicy listings and shows skill-overlap evidence', async () => {
    const user = userEvent.setup()
    careerAPI.getOpportunities.mockResolvedValue({ data: OPPORTUNITIES })

    renderPage()
    await screen.findByTestId('gap-analysis')

    const panel = screen.getByTestId('live-opportunities')
    await user.type(within(panel).getByLabelText('Role or skill keyword'), 'python')
    await user.selectOptions(within(panel).getByLabelText('Employment type'), 'internship')
    await user.click(within(panel).getByRole('button', { name: 'Search live roles' }))

    expect(careerAPI.getOpportunities).toHaveBeenCalledWith({
      limit: 5,
      query: 'python',
      type: 'internship',
    })

    const card = await screen.findByTestId('opportunity-101')
    expect(within(card).getByText('Junior Python Developer')).toBeInTheDocument()
    expect(within(card).getByText('67% skill overlap')).toBeInTheDocument()
    expect(within(card).getByText(/Matches 2 of 3 detected skills/)).toBeInTheDocument()
    expect(within(card).getByText(/12,000 – 18,000 USD \/ yearly/)).toBeInTheDocument()
    expect(
      within(card).getByRole('link', { name: /Junior Python Developer on Jobicy/i })
    ).toHaveAttribute('href', 'https://jobicy.com/jobs/101-junior-python-developer')
    expect(within(panel).getByText(/provided by Jobicy/i)).toBeInTheDocument()
    expect(within(panel).getByText(/may close or change at any time/i)).toBeInTheDocument()
  })

  it('shows an honest notice when the provider is unavailable and invents no jobs', async () => {
    const user = userEvent.setup()
    careerAPI.getOpportunities.mockResolvedValue({
      data: {
        ...OPPORTUNITIES,
        available: false,
        items: [],
        returned_count: 0,
        notice: 'Live remote-listing data is temporarily unavailable.',
      },
    })

    renderPage()
    await screen.findByTestId('gap-analysis')

    const panel = screen.getByTestId('live-opportunities')
    await user.click(within(panel).getByRole('button', { name: 'Search live roles' }))

    expect(
      await within(panel).findByText(/temporarily unavailable/i)
    ).toBeInTheDocument()
    expect(within(panel).queryByTestId(/^opportunity-/)).not.toBeInTheDocument()
    expect(within(panel).getByRole('link', { name: /Browse Jobicy directly/i })).toHaveAttribute(
      'href',
      'https://jobicy.com'
    )
  })
})
