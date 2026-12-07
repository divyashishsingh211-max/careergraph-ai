/**
 * Dashboard building blocks.
 *
 * Everything here is presentational: values come from API payloads passed in as
 * props. The page owns loading, error and empty-state decisions so a failed
 * request is never rendered as a real zero.
 */

import { Link } from 'react-router-dom'
import EmptyState from '../EmptyState'
import Icon from '../Icon'

const LEVEL_BADGE = {
  advanced: 'badge-strong',
  intermediate: 'badge-info',
  beginner: 'badge-medium',
}

const STATUS_BADGE = {
  accepted: 'badge-strong',
  pending: 'badge-medium',
  declined: 'badge-missing',
}

export function PlatformStatusChip({ health, loading }) {
  if (loading) {
    return (
      <span className="status-chip" role="status">
        <span className="status-dot status-dot-wait" aria-hidden="true" />
        Checking platform…
      </span>
    )
  }
  if (!health) {
    return (
      <span className="status-chip status-chip-warn">
        <span className="status-dot status-dot-warn" aria-hidden="true" />
        Status unavailable
      </span>
    )
  }
  const healthy = health.status === 'ok' && health.database === 'connected'
  return (
    <span className={`status-chip ${healthy ? '' : 'status-chip-warn'}`}>
      <span className={`status-dot ${healthy ? 'status-dot-ok' : 'status-dot-warn'}`} aria-hidden="true" />
      {healthy ? 'Platform operational' : 'Platform degraded'}
    </span>
  )
}

export function ReadinessPanel({ gap, hasTargetRole, loading, error }) {
  return (
    <article className="panel readiness-panel" aria-labelledby="readiness-heading">
      <div className="panel-head">
        <div>
          <p className="panel-eyebrow">Deterministic analysis</p>
          <h2 id="readiness-heading">Career readiness</h2>
        </div>
        <Link to="/career-gap" className="text-link">
          {gap ? 'Open analysis' : 'Analyse'} <Icon name="arrowRight" size={14} />
        </Link>
      </div>

      {loading ? (
        <div className="readiness-body" aria-busy="true" aria-label="Loading readiness">
          <span className="score-skeleton skeleton" />
          <div className="stack" style={{ flex: 1 }}>
            <span className="skeleton" style={{ height: 22, width: '58%' }} />
            <span className="skeleton" style={{ height: 14, width: '90%' }} />
            <span className="skeleton" style={{ height: 14, width: '76%' }} />
          </div>
        </div>
      ) : gap ? (
        <>
          <div className="readiness-body">
            <div
              className="score-ring"
              style={{ '--score-angle': `${gap.readiness_score * 3.6}deg` }}
              role="img"
              aria-label={`Readiness ${gap.readiness_score} percent, ${gap.readiness_band}`}
            >
              <div className="score-ring-inner">
                <span className="score-ring-value">
                  {gap.readiness_score}<small>%</small>
                </span>
                <span className="score-ring-band">{gap.readiness_band}</span>
              </div>
            </div>

            <div className="readiness-copy">
              <h3>{gap.occupation_name}</h3>
              <p className="small muted">
                {gap.matched_count} of {gap.required_count} required skills covered. Weighted
                coverage — not a hiring probability.
              </p>
              {gap.missing_skills?.length > 0 ? (
                <>
                  <p className="metric-overline">Next skills to close</p>
                  <div className="token-row">
                    {gap.missing_skills.slice(0, 6).map((skill) => (
                      <span key={skill.name} className="token token-gap">{skill.name}</span>
                    ))}
                    {gap.missing_skills.length > 6 && (
                      <span className="token">+{gap.missing_skills.length - 6}</span>
                    )}
                  </div>
                </>
              ) : (
                <p className="panel-note panel-note-positive">
                  <Icon name="checkCircle" size={15} /> All required skills are covered.
                </p>
              )}
              <Link to="/career-gap" className="btn btn-primary btn-sm" style={{ alignSelf: 'flex-start' }}>
                Review the breakdown <Icon name="arrowRight" size={14} />
              </Link>
            </div>
          </div>
          {gap.matched_skills?.length > 0 && (
            <div className="readiness-footer">
              <span className="metric-overline">Covered now</span>
              <div className="token-row">
                {gap.matched_skills.map((skill) => (
                  <span key={skill.name} className="token token-ok">{skill.name}</span>
                ))}
              </div>
            </div>
          )}
        </>
      ) : error ? (
        <p className="panel-note">Readiness unavailable. Reload to retry.</p>
      ) : (
        <EmptyState
          icon={<Icon name="chart" size={18} />}
          title={hasTargetRole ? 'Readiness not calculated yet' : 'Set a target role first'}
          action={<Link to="/career-gap" className="btn btn-secondary btn-sm">Open gap analysis</Link>}
        >
          {hasTargetRole
            ? 'Run an analysis to see which required skills are covered and which are still missing.'
            : 'Readiness is measured against the role you are preparing for.'}
        </EmptyState>
      )}
    </article>
  )
}

export function FocusPanel({ profile, completion, isStudent }) {
  return (
    <article className="panel focus-panel" aria-labelledby="focus-heading">
      <div className="panel-head">
        <div>
          <p className="panel-eyebrow">{isStudent ? 'Your direction' : 'Mentor profile'}</p>
          <h2 id="focus-heading">{isStudent ? 'Target career' : 'Mentorship portfolio'}</h2>
        </div>
        <Link to="/profile" className="text-link">Edit</Link>
      </div>

      {isStudent ? (
        <>
          <div className="focus-role">
            <span className="metric-overline">Target role</span>
            <h3>{profile?.target_role || 'Not set yet'}</h3>
            <p className="small muted">
              Target window: <strong>{profile?.target_timeline_months ? `${profile.target_timeline_months} months` : 'Not specified'}</strong>
            </p>
          </div>
          <dl className="detail-list">
            <div>
              <dt>Degree</dt>
              <dd>{profile?.degree || 'Not provided'}</dd>
            </div>
            <div>
              <dt>Graduation</dt>
              <dd>{profile?.graduation_year || 'Not provided'}</dd>
            </div>
            <div>
              <dt>Profile</dt>
              <dd>{completion}% complete</dd>
            </div>
          </dl>
        </>
      ) : (
        <>
          <div className="focus-role">
            <span className="metric-overline">Current role</span>
            <h3>{profile?.job_title || 'Not configured'}</h3>
            <p className="small muted">{profile?.company || 'Add your company and role'}</p>
          </div>
          <dl className="detail-list">
            <div>
              <dt>Experience</dt>
              <dd>{profile?.years_of_experience != null ? `${profile.years_of_experience} years` : 'Not specified'}</dd>
            </div>
            <div>
              <dt>Capacity</dt>
              <dd>{profile?.max_mentees ?? 'Not set'} mentees</dd>
            </div>
            <div>
              <dt>Status</dt>
              <dd>{profile?.is_available_for_mentoring ? 'Open to mentees' : 'Paused'}</dd>
            </div>
          </dl>
        </>
      )}

      <div className="focus-footer">
        <div className="spread small">
          <span className="muted">Profile strength</span>
          <strong>{completion}%</strong>
        </div>
        <div
          className="progress-bar-track"
          role="progressbar"
          aria-valuenow={completion}
          aria-valuemin={0}
          aria-valuemax={100}
          aria-label="Profile strength"
        >
          <div className="progress-bar-fill" style={{ width: `${completion}%` }} />
        </div>
        <Link to="/profile" className="btn btn-secondary btn-sm" style={{ width: '100%' }}>
          <Icon name="users" size={14} /> {isStudent ? 'Complete your profile' : 'Edit mentor profile'}
        </Link>
      </div>
    </article>
  )
}

export function MetricGrid({ items, loading }) {
  return (
    <div className="metric-grid" aria-label="Career evidence at a glance">
      {items.map((item) => (
        <Link key={item.label} to={item.to} className="metric-tile">
          <span className="metric-icon" aria-hidden="true"><Icon name={item.icon} size={17} /></span>
          <span className="metric-body">
            <span className="metric-label">{item.label}</span>
            {loading || item.loading ? (
              <span className="skeleton metric-skeleton" aria-hidden="true" />
            ) : (
              <strong className="metric-value">{item.value}</strong>
            )}
            <span className="metric-meta">{item.meta}</span>
          </span>
          <Icon name="arrowRight" size={15} className="metric-arrow" />
        </Link>
      ))}
    </div>
  )
}

export function PlanPanel({ roadmap, assessments, loading, roadmapError, assessmentError }) {
  const completed = assessments.filter((attempt) => attempt.status === 'completed')
  const latest = completed[0]

  return (
    <article className="panel" aria-labelledby="plan-heading">
      <div className="panel-head">
        <div>
          <p className="panel-eyebrow">Keep moving</p>
          <h2 id="plan-heading">Your plan</h2>
        </div>
        <Link to="/roadmap" className="text-link">Roadmap <Icon name="arrowRight" size={14} /></Link>
      </div>

      <div className="panel-block">
        <div className="spread">
          <span className="block-label"><Icon name="route" size={15} /> Learning roadmap</span>
          {roadmap && <span className="badge badge-info">{roadmap.progress.percent_complete}%</span>}
        </div>
        {loading ? (
          <span className="skeleton skeleton-line" aria-hidden="true" />
        ) : roadmapError ? (
          <p className="panel-note">Roadmap unavailable. Reload to retry.</p>
        ) : roadmap ? (
          <>
            <p className="small muted">{roadmap.occupation_name}</p>
            <div
              className="progress-bar-track"
              role="progressbar"
              aria-valuenow={roadmap.progress.percent_complete}
              aria-valuemin={0}
              aria-valuemax={100}
              aria-label="Roadmap progress"
            >
              <div className="progress-bar-fill" style={{ width: `${roadmap.progress.percent_complete}%` }} />
            </div>
            <p className="tiny muted">
              {roadmap.progress.completed_steps} of {roadmap.progress.total_steps} steps complete
              {roadmap.next_action ? ` · Next: ${roadmap.next_action}` : ''}
            </p>
            {roadmap.next_action && (
              <Link to="/roadmap" className="btn btn-secondary btn-sm">Continue roadmap</Link>
            )}
          </>
        ) : (
          <p className="panel-note">
            No roadmap yet. <Link to="/roadmap">Build one from your target role.</Link>
          </p>
        )}
      </div>

      <div className="panel-block">
        <div className="spread">
          <span className="block-label"><Icon name="checkCircle" size={15} /> Latest assessment</span>
          {latest && (
            <span className={`badge ${latest.passed ? 'badge-strong' : 'badge-medium'}`}>
              {latest.passed ? 'Passed' : 'Not passed'}
            </span>
          )}
        </div>
        {loading ? (
          <span className="skeleton skeleton-line" aria-hidden="true" />
        ) : assessmentError ? (
          <p className="panel-note">Assessments unavailable. Reload to retry.</p>
        ) : latest ? (
          <>
            <p className="small">
              <strong>{latest.assessment_name}</strong> · {latest.score_percent}%
            </p>
            <p className="tiny muted">
              {completed.length} completed attempt{completed.length === 1 ? '' : 's'}
              {latest.passed_skills?.length ? ` · Confirmed: ${latest.passed_skills.slice(0, 3).join(', ')}` : ''}
            </p>
            <Link to="/assessments" className="btn btn-secondary btn-sm">View history</Link>
          </>
        ) : (
          <p className="panel-note">
            No completed assessments. <Link to="/assessments">Take a short skills check.</Link>
          </p>
        )}
      </div>
    </article>
  )
}

export function EvidencePanel({ resume, github, skills, loading, errors }) {
  const resumeError = errors.includes('Resume')
  const githubError = errors.includes('GitHub')

  return (
    <article className="panel" aria-labelledby="evidence-heading">
      <div className="panel-head">
        <div>
          <p className="panel-eyebrow">You confirm what counts</p>
          <h2 id="evidence-heading">Evidence</h2>
        </div>
        <Link to="/verification" className="text-link">Verify <Icon name="arrowRight" size={14} /></Link>
      </div>

      <div className="evidence-row">
        <span className="evidence-icon"><Icon name="file" size={16} /></span>
        <div className="evidence-copy">
          <strong>Resume</strong>
          {loading ? (
            <span className="skeleton skeleton-line" aria-hidden="true" />
          ) : resumeError ? (
            <span className="tiny muted">Unavailable. Reload to retry.</span>
          ) : resume ? (
            <span className="tiny muted">
              {resume.filename} · {resume.extracted_skills?.length || 0} skills extracted
            </span>
          ) : (
            <span className="tiny muted">No resume analysed yet.</span>
          )}
        </div>
        <Link to="/resume" className="btn btn-ghost btn-sm">
          {resume ? 'Review' : 'Upload'}
        </Link>
      </div>

      <div className="evidence-row">
        <span className="evidence-icon"><Icon name="code" size={16} /></span>
        <div className="evidence-copy">
          <strong>GitHub</strong>
          {loading ? (
            <span className="skeleton skeleton-line" aria-hidden="true" />
          ) : githubError ? (
            <span className="tiny muted">Unavailable. Reload to retry.</span>
          ) : github ? (
            <span className="tiny muted">
              @{github.account.username} · {github.repos_analyzed} repositories analysed
            </span>
          ) : (
            <span className="tiny muted">Not linked yet.</span>
          )}
        </div>
        <Link to="/verification" className="btn btn-ghost btn-sm">
          {github ? 'Review' : 'Link'}
        </Link>
      </div>

      <div className="panel-block">
        <div className="spread">
          <span className="block-label"><Icon name="spark" size={15} /> Skills ({skills?.length || 0})</span>
          <Link to="/profile" className="card-action">Edit</Link>
        </div>
        {skills?.length ? (
          <div className="token-row">
            {skills.slice(0, 8).map((skill) => (
              <span key={skill.name} className={`token ${LEVEL_BADGE[skill.level] ? '' : 'token-muted'}`}>
                {skill.name}
              </span>
            ))}
            {skills.length > 8 && <span className="token token-muted">+{skills.length - 8}</span>}
          </div>
        ) : (
          <p className="panel-note">
            No skills recorded. <Link to="/profile">Add your first skill.</Link>
          </p>
        )}
      </div>
    </article>
  )
}

export function SupportPanel({ mentors, requests, loading, mentorError, requestError }) {
  const active = requests.filter((request) => request.status === 'accepted')
  const pending = requests.filter((request) => request.status === 'pending')

  return (
    <article className="panel" aria-labelledby="support-heading">
      <div className="panel-head">
        <div>
          <p className="panel-eyebrow">People, not just scores</p>
          <h2 id="support-heading">Support</h2>
        </div>
        <Link to="/mentors" className="text-link">Mentors <Icon name="arrowRight" size={14} /></Link>
      </div>

      {requestError ? (
        <p className="panel-note">Mentorship requests unavailable. Reload to retry.</p>
      ) : (
        <div className="support-summary">
          <div>
            <strong>{active.length}</strong>
            <span>active</span>
          </div>
          <div>
            <strong>{pending.length}</strong>
            <span>pending</span>
          </div>
          <Link to="/mentors" className="btn btn-secondary btn-sm">
            {active.length || pending.length ? 'View requests' : 'Find a mentor'}
          </Link>
        </div>
      )}

      <div className="panel-block">
        <span className="block-label"><Icon name="users" size={15} /> Suggested alumni</span>
        {loading ? (
          <span className="skeleton skeleton-line" aria-hidden="true" />
        ) : mentorError ? (
          <p className="panel-note">Mentor suggestions unavailable. Reload to retry.</p>
        ) : mentors.length === 0 ? (
          <p className="panel-note">No mentors are available right now.</p>
        ) : (
          <ul className="support-list">
            {mentors.slice(0, 2).map((mentor) => (
              <li key={mentor.user_id}>
                <span className="support-avatar" aria-hidden="true">
                  {mentor.full_name?.[0]?.toUpperCase() || '?'}
                </span>
                <span className="support-copy">
                  <strong>{mentor.full_name}</strong>
                  <span className="tiny muted">
                    {[mentor.job_title, mentor.company].filter(Boolean).join(' · ')}
                  </span>
                </span>
              </li>
            ))}
          </ul>
        )}
      </div>

      <div className="advisor-cta">
        <span className="card-icon" aria-hidden="true"><Icon name="spark" size={16} /></span>
        <div>
          <strong>Need a grounded explanation?</strong>
          <p className="tiny muted">Ask about your gaps, roadmap order or cited sources.</p>
        </div>
        <Link to="/advisor" className="btn btn-primary btn-sm">Ask</Link>
      </div>
    </article>
  )
}

export function AlumniRequestsPanel({ requests, loading, error }) {
  const pending = requests.filter((request) => request.status === 'pending')
  return (
    <article className="panel" aria-labelledby="alumni-requests-heading">
      <div className="panel-head">
        <div>
          <p className="panel-eyebrow">Your mentees</p>
          <h2 id="alumni-requests-heading">Mentorship requests</h2>
        </div>
        <Link to="/mentors" className="text-link">Open inbox <Icon name="arrowRight" size={14} /></Link>
      </div>
      {loading ? (
        <span className="skeleton skeleton-line" aria-hidden="true" />
      ) : error ? (
        <p className="panel-note">Requests unavailable. Reload to retry.</p>
      ) : requests.length === 0 ? (
        <p className="panel-note">No requests yet. Students will appear here when they ask for guidance.</p>
      ) : (
        <ul className="request-list">
          {requests.slice(0, 4).map((request) => (
            <li key={request.id}>
              <span className="support-avatar" aria-hidden="true">
                {request.student_name?.[0]?.toUpperCase() || '?'}
              </span>
              <span className="support-copy">
                <strong>{request.student_name || 'Student'}</strong>
                <span className="tiny muted">
                  {request.match_score != null ? `${request.match_score}% skill overlap` : 'Mentorship request'}
                </span>
              </span>
              <span className={`badge ${STATUS_BADGE[request.status] || 'badge-neutral'}`}>
                {request.status}
              </span>
            </li>
          ))}
        </ul>
      )}
      {pending.length > 0 && (
        <p className="tiny muted" style={{ marginTop: '0.75rem' }}>
          {pending.length} request{pending.length === 1 ? '' : 's'} waiting for a decision.
        </p>
      )}
    </article>
  )
}

export function BuildDetails({ phases }) {
  const done = phases.filter((phase) => phase.done).length
  return (
    <details className="build-details">
      <summary>
        <span><Icon name="layers" size={16} /> About this build</span>
        <span className="tiny muted">{done} of {phases.length} milestones shipped</span>
      </summary>
      <div className="build-details-body">
        <div>
          <h3>Milestones</h3>
          <ol className="build-phase-list">
            {phases.map((phase) => (
              <li key={phase.number}>
                <span className="build-check" aria-hidden="true"><Icon name="check" size={10} strokeWidth={3} /></span>
                Phase {phase.number} — {phase.label}
              </li>
            ))}
          </ol>
        </div>
        <div>
          <h3>What the numbers mean</h3>
          <p className="small muted">
            Scores are deterministic weighted coverage, not hiring probabilities. Resume and
            GitHub skills remain suggestions until you confirm them. LinkedIn links are
            self-declared and marked unverified. The advisor uses local lexical retrieval; an
            optional LLM may explain cited sources but cannot change your score or roadmap order.
          </p>
        </div>
      </div>
    </details>
  )
}
