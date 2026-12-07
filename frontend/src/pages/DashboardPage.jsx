/**
 * DashboardPage — the signed-in command center.
 *
 * Loads the profile first, then the career evidence in parallel for students.
 * The page deliberately separates:
 *   - data that is missing because the student has not started (honest empty),
 *   - data that failed to load (explicit error, never rendered as zero).
 *
 * All figures come from the API. No placeholder metrics are displayed.
 */

import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import Icon from '../components/Icon'
import {
  AlumniRequestsPanel,
  BuildDetails,
  EvidencePanel,
  FocusPanel,
  MetricGrid,
  PlanPanel,
  PlatformStatusChip,
  ReadinessPanel,
  SupportPanel,
} from '../components/dashboard/DashboardCards'
import { useAuth } from '../hooks/useAuth'
import {
  assessmentAPI,
  careerAPI,
  formatApiError,
  healthAPI,
  mentorshipAPI,
  profileAPI,
  resumeAPI,
  roadmapAPI,
  verificationAPI,
} from '../services/api'

const PLATFORM_PHASES = [
  { number: 1, label: 'Foundation & authentication', done: true },
  { number: 2, label: 'Profiles & mentor directory', done: true },
  { number: 3, label: 'Resume intelligence', done: true },
  { number: 4, label: 'Skill gaps & readiness', done: true },
  { number: 5, label: 'Skill graph & learning roadmaps', done: true },
  { number: 6, label: 'GitHub verification & LinkedIn link', done: true },
  { number: 7, label: 'Grounded career advisor (optional LLM)', done: true },
  { number: 8, label: 'Assessments & alumni matching', done: true },
]

function DashboardSkeleton() {
  return (
    <div className="dashboard-skeleton" role="status" aria-live="polite">
      <span className="sr-only">Loading your profile…</span>
      <div className="skeleton" style={{ height: 210, borderRadius: 'var(--radius-lg)' }} />
      <div className="skeleton" style={{ height: 210, borderRadius: 'var(--radius-lg)' }} />
      <div className="metric-grid">
        {[0, 1, 2, 3].map((item) => (
          <div key={item} className="skeleton" style={{ height: 84, borderRadius: 'var(--radius-md)' }} />
        ))}
      </div>
    </div>
  )
}

export default function DashboardPage() {
  const { user } = useAuth()
  const isStudent = user?.role === 'student'
  const isAlumni = user?.role === 'alumni'

  const [health, setHealth] = useState(null)
  const [healthLoading, setHealthLoading] = useState(true)
  const [profileData, setProfileData] = useState(null)
  const [profileLoading, setProfileLoading] = useState(true)
  const [profileError, setProfileError] = useState(null)
  const [mentors, setMentors] = useState([])
  const [latestResume, setLatestResume] = useState(null)
  const [gap, setGap] = useState(null)
  const [roadmap, setRoadmap] = useState(null)
  const [assessments, setAssessments] = useState([])
  const [mentorshipRequests, setMentorshipRequests] = useState([])
  const [verification, setVerification] = useState(null)
  const [widgetsLoading, setWidgetsLoading] = useState(isStudent)
  const [widgetErrors, setWidgetErrors] = useState([])
  const [requestsLoading, setRequestsLoading] = useState(true)
  const [requestsError, setRequestsError] = useState(false)

  useEffect(() => {
    let cancelled = false

    healthAPI
      .check()
      .then((response) => {
        if (!cancelled) setHealth(response.data)
      })
      .catch(() => {
        if (!cancelled) setHealth(null)
      })
      .finally(() => {
        if (!cancelled) setHealthLoading(false)
      })

    mentorshipAPI
      .listRequests()
      .then((response) => {
        if (!cancelled) setMentorshipRequests(response.data)
      })
      .catch(() => {
        if (!cancelled) setRequestsError(true)
      })
      .finally(() => {
        if (!cancelled) setRequestsLoading(false)
      })

    const loadProfile = async () => {
      try {
        const response = await profileAPI.getMeProfile()
        if (cancelled) return
        setProfileData(response.data)

        if (user?.role !== 'student') return

        const results = await Promise.allSettled([
          profileAPI.getAlumniMentors(),
          resumeAPI.getLatestResume(),
          careerAPI.getGapAnalysis(),
          roadmapAPI.getCurrent(),
          assessmentAPI.history(),
          verificationAPI.getStatus(),
        ])
        if (cancelled) return

        const [mentorsResult, resumeResult, gapResult, roadmapResult, assessmentResult, verificationResult] = results
        const labels = ['Mentors', 'Resume', 'Readiness', 'Roadmap', 'Assessments', 'GitHub']
        // A missing resume, roadmap or readiness analysis is a normal empty state.
        const missingAllowed = new Set([1, 2, 3])
        setWidgetErrors(results.flatMap((result, index) =>
          result.status === 'rejected' && !(missingAllowed.has(index) && result.reason?.response?.status === 404)
            ? [labels[index]] : []
        ))
        setMentors(mentorsResult.status === 'fulfilled' ? mentorsResult.value.data : [])
        setLatestResume(resumeResult.status === 'fulfilled' ? resumeResult.value.data : null)
        setGap(gapResult.status === 'fulfilled' ? gapResult.value.data : null)
        setRoadmap(roadmapResult.status === 'fulfilled' ? roadmapResult.value.data : null)
        setAssessments(assessmentResult.status === 'fulfilled' ? assessmentResult.value.data : [])
        setVerification(verificationResult.status === 'fulfilled' ? verificationResult.value.data : null)
      } catch (error) {
        if (!cancelled) {
          setProfileError(formatApiError(error, 'We could not load your profile. Please reload and try again.'))
        }
      } finally {
        if (!cancelled) {
          setProfileLoading(false)
          setWidgetsLoading(false)
        }
      }
    }

    loadProfile()

    return () => {
      cancelled = true
    }
  }, [user])

  const completion = profileData?.completion_percentage ?? 0
  const studentProfile = profileData?.student_profile
  const alumniProfile = profileData?.alumni_profile
  const firstName = user?.full_name?.split(' ')[0] || 'there'
  const showCompletionNotice = !profileLoading && !profileError && completion < 75
  const widgetFailed = (label) => widgetErrors.includes(label)

  const skills = studentProfile?.skills || []
  const completedAssessments = assessments.filter((attempt) => attempt.status === 'completed')
  const latestAssessment = completedAssessments[0]
  const activeMentorships = mentorshipRequests.filter((request) => request.status === 'accepted')
  const pendingMentorships = mentorshipRequests.filter((request) => request.status === 'pending')

  const studentMetrics = [
    {
      label: 'Skills',
      icon: 'spark',
      to: '/profile',
      value: skills.length,
      meta: skills.length ? 'Self-reported & confirmed' : 'Add your first skill',
    },
    {
      label: 'Roadmap',
      icon: 'route',
      to: '/roadmap',
      value: widgetFailed('Roadmap') ? 'Unavailable' : roadmap ? `${roadmap.progress.percent_complete}%` : 'Not built',
      meta: roadmap ? `${roadmap.progress.completed_steps}/${roadmap.progress.total_steps} steps complete` : 'Generate a plan',
      loading: widgetsLoading,
    },
    {
      label: 'Assessments',
      icon: 'checkCircle',
      to: '/assessments',
      value: widgetFailed('Assessments') ? 'Unavailable' : completedAssessments.length || 'None yet',
      meta: latestAssessment ? `${latestAssessment.assessment_name} · ${latestAssessment.score_percent}%` : 'Add assessment evidence',
      loading: widgetsLoading,
    },
    {
      label: 'Mentorship',
      icon: 'graduation',
      to: '/mentors',
      value: requestsError ? 'Unavailable' : activeMentorships.length,
      meta: requestsError ? 'Reload to retry' : `${pendingMentorships.length} pending request${pendingMentorships.length === 1 ? '' : 's'}`,
      loading: requestsLoading,
    },
  ]

  const alumniMetrics = [
    {
      label: 'Pending requests',
      icon: 'graduation',
      to: '/mentors',
      value: requestsError ? 'Unavailable' : pendingMentorships.length,
      meta: 'Waiting for your decision',
      loading: requestsLoading,
    },
    {
      label: 'Active mentees',
      icon: 'users',
      to: '/mentors',
      value: requestsError ? 'Unavailable' : activeMentorships.length,
      meta: 'Accepted relationships',
      loading: requestsLoading,
    },
    {
      label: 'Expertise areas',
      icon: 'spark',
      to: '/profile',
      value: alumniProfile?.expertise_areas?.length || 0,
      meta: 'Topics students can match',
    },
    {
      label: 'Availability',
      icon: 'checkCircle',
      to: '/profile',
      value: alumniProfile?.is_available_for_mentoring ? 'Open' : 'Paused',
      meta: `${alumniProfile?.max_mentees ?? 'No'} mentee capacity`,
    },
  ]

  return (
    <div className="page-container dashboard-page">
      <div className="fade-up">
        <header className="dashboard-header">
          <div className="dashboard-header-copy">
            <p className="eyebrow">
              <Icon name="compass" size={14} />
              Career command center
            </p>
            <h1 className="dashboard-title">Welcome back, {firstName}</h1>
            <p className="page-subtitle">
              {isStudent
                ? studentProfile?.target_role
                  ? `You are preparing for ${studentProfile.target_role}. Every figure below comes from evidence you have added or confirmed.`
                  : 'Set a target role, add your skills and upload a resume to turn this page into a working career plan.'
                : 'Your mentoring profile, incoming requests and the commitments you have already accepted.'}
            </p>
          </div>
          <div className="dashboard-header-actions">
            <PlatformStatusChip health={health} loading={healthLoading} />
            <Link to="/profile" className="btn btn-secondary" id="btn-edit-profile-quick">
              <Icon name="users" size={15} /> Manage profile
            </Link>
            {isStudent && (
              <Link to="/advisor" className="btn btn-primary">
                <Icon name="spark" size={15} /> Ask the advisor
              </Link>
            )}
          </div>
        </header>

        {profileError && (
          <div className="alert alert-error" role="alert" style={{ marginBottom: '1.5rem' }}>
            {profileError}
          </div>
        )}

        {showCompletionNotice && (
          <div className="alert alert-info spread dashboard-completion" role="status">
            <div>
              <strong>Your profile is {completion}% complete.</strong>{' '}
              {isStudent
                ? 'Add a target role and the skills you already have so readiness and roadmap results are meaningful.'
                : 'Add your company, role and mentoring availability to start receiving requests.'}
            </div>
            <Link to="/profile" className="btn btn-primary btn-sm">
              Complete profile <Icon name="arrowRight" size={14} />
            </Link>
          </div>
        )}

        {profileLoading ? (
          <DashboardSkeleton />
        ) : !profileError && (
          <>
            {isStudent ? (
              <section className="dashboard-top" aria-label="Readiness and target career">
                <ReadinessPanel
                  gap={gap}
                  hasTargetRole={Boolean(studentProfile?.target_role)}
                  loading={widgetsLoading}
                  error={widgetFailed('Readiness')}
                />
                <FocusPanel
                  profile={studentProfile}
                  completion={completion}
                  isStudent
                />
              </section>
            ) : (
              <section className="dashboard-top dashboard-top-single" aria-label="Mentor profile">
                <FocusPanel
                  profile={alumniProfile}
                  completion={completion}
                  isStudent={false}
                />
              </section>
            )}

            {(widgetErrors.length > 0 || requestsError) && (
              <div className="dashboard-alerts">
                {widgetErrors.length > 0 && (
                  <div className="alert alert-error" role="alert">
                    Could not load: {widgetErrors.join(', ')}. Reload to retry; unavailable data is not shown as empty.
                  </div>
                )}
                {requestsError && (
                  <div className="alert alert-error" role="alert">
                    Could not load mentorship requests. Reload to retry.
                  </div>
                )}
              </div>
            )}

            <MetricGrid
              items={isStudent ? studentMetrics : alumniMetrics}
              loading={false}
            />

            {isStudent ? (
              <div className="dashboard-columns">
                <PlanPanel
                  roadmap={roadmap}
                  assessments={assessments}
                  loading={widgetsLoading}
                  roadmapError={widgetFailed('Roadmap')}
                  assessmentError={widgetFailed('Assessments')}
                />
                <EvidencePanel
                  resume={latestResume}
                  github={verification?.github}
                  skills={skills}
                  loading={widgetsLoading}
                  errors={widgetErrors}
                />
                <SupportPanel
                  mentors={mentors}
                  requests={mentorshipRequests}
                  loading={widgetsLoading}
                  mentorError={widgetFailed('Mentors')}
                  requestError={requestsError}
                />
              </div>
            ) : isAlumni ? (
              <div className="dashboard-columns dashboard-columns-2">
                <AlumniRequestsPanel
                  requests={mentorshipRequests}
                  loading={requestsLoading}
                  error={requestsError}
                />
                <article className="panel" aria-labelledby="expertise-heading">
                  <div className="panel-head">
                    <div>
                      <p className="panel-eyebrow">What you offer</p>
                      <h2 id="expertise-heading">Expertise &amp; availability</h2>
                    </div>
                    <Link to="/profile" className="text-link">Edit <Icon name="arrowRight" size={14} /></Link>
                  </div>
                  <p className="metric-overline">Mentoring topics</p>
                  {alumniProfile?.expertise_areas?.length ? (
                    <div className="token-row">
                      {alumniProfile.expertise_areas.map((area) => (
                        <span key={area} className="token">{area}</span>
                      ))}
                    </div>
                  ) : (
                    <p className="panel-note">
                      No topics yet. <Link to="/profile">Add the areas you can advise on.</Link>
                    </p>
                  )}
                  <dl className="detail-list" style={{ marginTop: '1rem' }}>
                    <div>
                      <dt>Availability</dt>
                      <dd>{alumniProfile?.is_available_for_mentoring ? 'Open to mentees' : 'Paused'}</dd>
                    </div>
                    <div>
                      <dt>Capacity</dt>
                      <dd>{alumniProfile?.max_mentees ?? 'Not set'} mentees</dd>
                    </div>
                    <div>
                      <dt>Meeting link</dt>
                      <dd>{alumniProfile?.meeting_link ? 'Added' : 'Not added'}</dd>
                    </div>
                  </dl>
                </article>
              </div>
            ) : null}

            <BuildDetails phases={PLATFORM_PHASES} />
          </>
        )}
      </div>
    </div>
  )
}
