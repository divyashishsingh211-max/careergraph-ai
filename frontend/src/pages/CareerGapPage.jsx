/**
 * CareerGapPage — Phase 4: Skill gaps & career readiness.
 *
 * Shows a deterministic, explainable readiness analysis for a target
 * occupation: matched vs missing required skills, bonus skills, the
 * per-skill contribution, and the explanation + disclaimer returned by the API.
 *
 * Every value shown comes from the backend; nothing is hardcoded or invented.
 */

import { useState, useEffect, useCallback } from 'react'
import { Link } from 'react-router-dom'
import { careerAPI, profileAPI, formatApiError } from '../services/api'

const BAND_COLORS = {
  'Role-ready': 'var(--color-accent-green)',
  Proficient: '#34d399',
  Developing: 'var(--color-accent-yellow)',
  Emerging: 'var(--color-accent-red)',
}

function SkillBadge({ skill, tone }) {
  const cls = tone === 'matched' ? 'badge-strong' : tone === 'bonus' ? 'badge-info' : 'badge-missing'
  const title = `${skill.category ? `${skill.category} · ` : ''}Importance ${skill.weight} of 5`
  return (
    <span
      className={`badge ${cls}`}
      title={title}
      aria-label={`${skill.name}, importance ${skill.weight} of 5`}
    >
      {skill.name}
      <span aria-hidden="true" style={{ opacity: 0.7, fontSize: '0.68rem', marginLeft: '0.35rem' }}>
        {skill.weight}/5
      </span>
    </span>
  )
}

export default function CareerGapPage() {
  const [occupations, setOccupations] = useState([])
  const [selected, setSelected] = useState('')
  const [gap, setGap] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [notice, setNotice] = useState(null)
  const [recommendations, setRecommendations] = useState(null)
  const [oppQuery, setOppQuery] = useState('')
  const [oppType, setOppType] = useState('')
  const [opportunities, setOpportunities] = useState(null)
  const [oppLoading, setOppLoading] = useState(false)
  const [oppError, setOppError] = useState(null)

  const runAnalysis = useCallback(async (occupation) => {
    setLoading(true)
    setError(null)
    setNotice(null)
    try {
      const res = await careerAPI.getGapAnalysis(occupation)
      setGap(res.data)
      // Keep the selector in sync with the resolved occupation (the saved
      // target role may be an alias, or may not match an option value).
      setSelected(res.data.occupation_key)
    } catch (err) {
      setGap(null)
      if (err.response?.status === 400) {
        setNotice('Select a target occupation to compute your skill gap and readiness.')
      } else {
        setError(formatApiError(err, 'Failed to compute the skill-gap analysis.'))
      }
    } finally {
      setLoading(false)
    }
  }, [])

  // Initial load: occupations + the student's saved target role.
  useEffect(() => {
    let cancelled = false
    Promise.allSettled([careerAPI.listOccupations(), profileAPI.getMeProfile()]).then(
      ([occRes, profRes]) => {
        if (cancelled) return
        const occs = occRes.status === 'fulfilled' ? occRes.value.data : []
        setOccupations(occs)

        const targetRole =
          profRes.status === 'fulfilled' ? profRes.value.data?.student_profile?.target_role : null
        const initial = targetRole || ''
        setSelected(initial)
        runAnalysis(initial)
      }
    )
    return () => {
      cancelled = true
    }
  }, [runAnalysis])

  // Suggestions are supplementary: a 400 (not enough profile data) simply
  // hides the card, and any other failure never blocks the gap analysis.
  useEffect(() => {
    let cancelled = false
    careerAPI
      .getRecommendations(3)
      .then((res) => {
        if (!cancelled) setRecommendations(res.data)
      })
      .catch(() => {
        if (!cancelled) setRecommendations(null)
      })
    return () => {
      cancelled = true
    }
  }, [])

  // Resolve the selected display name (fall back to the raw value).
  const selectedOption = occupations.find((o) => o.key === selected)
  const suggested = recommendations?.recommendations?.slice(0, 3) || []

  const searchOpportunities = async (event) => {
    event.preventDefault()
    setOppLoading(true)
    setOppError(null)
    try {
      const params = { limit: 5 }
      if (oppQuery.trim()) params.query = oppQuery.trim()
      if (oppType) params.type = oppType
      const res = await careerAPI.getOpportunities(params)
      setOpportunities(res.data)
    } catch (err) {
      setOpportunities(null)
      setOppError(formatApiError(err, 'Failed to load live remote opportunities.'))
    } finally {
      setOppLoading(false)
    }
  }

  const formatSalary = (salary) => {
    if (!salary || (salary.minimum == null && salary.maximum == null)) return null
    const number = (value) => (value == null ? null : Number(value).toLocaleString())
    const range =
      salary.minimum != null && salary.maximum != null
        ? `${number(salary.minimum)} – ${number(salary.maximum)}`
        : number(salary.minimum ?? salary.maximum)
    const currency = salary.currency ? ` ${salary.currency}` : ''
    const period = salary.period ? ` / ${salary.period}` : ''
    return `${range}${currency}${period}`
  }

  return (
    <div className="page-container">
      <div className="fade-up">
        <div className="page-header">
          <div>
            <h1 className="section-title">Skill gaps &amp; career readiness</h1>
            <p className="section-subtitle">
              Compare the skills on your profile against a target role. The score is a deterministic
              weighted-coverage metric — not a prediction of hiring outcomes.
            </p>
          </div>
          <div className="row">
            <Link to="/advisor" className="btn btn-secondary">
              Ask about these gaps
            </Link>
          </div>
        </div>

        {/* Occupation selector */}
        <div className="card" style={{ marginBottom: '1.5rem' }}>
          <label className="label" htmlFor="occupation-select">
            Target occupation
          </label>
          <div style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap' }}>
            <select
              id="occupation-select"
              className="input"
              style={{ maxWidth: '360px' }}
              value={selected}
              onChange={(e) => setSelected(e.target.value)}
            >
              <option value="">— Select an occupation —</option>
              {occupations.map((o) => (
                <option key={o.key} value={o.key}>
                  {o.name}
                </option>
              ))}
            </select>
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => runAnalysis(selected)}
              disabled={!selected || loading}
            >
              {loading ? 'Analyzing…' : 'Analyze gap'}
            </button>
          </div>
          {selectedOption && (
            <p style={{ fontSize: '0.85rem', color: 'var(--color-text-secondary)', marginTop: '0.75rem' }}>
              {selectedOption.description}
            </p>
          )}
        </div>

        {suggested.length > 0 && (
          <section
            className="card"
            data-testid="occupation-recommendations"
            aria-labelledby="recommendations-heading"
            style={{ marginBottom: '1.5rem' }}
          >
            <div className="spread" style={{ gap: '0.75rem', flexWrap: 'wrap', marginBottom: '0.35rem' }}>
              <h2 id="recommendations-heading" style={{ fontSize: '1rem', fontWeight: 700 }}>
                Suggested occupations
              </h2>
              <span className="badge badge-neutral">
                {recommendations.dataset} {recommendations.dataset_version}
              </span>
            </div>
            <p style={{ fontSize: '0.82rem', color: 'var(--color-text-secondary)', marginBottom: '0.875rem' }}>
              Based on {recommendations.input_source === 'latest_resume'
                ? 'your latest resume text'
                : 'the skills on your profile'}.
              Similarity is lexical overlap only — not a probability or a qualification judgement.
            </p>
            <div
              style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))',
                gap: '0.75rem',
              }}
            >
              {suggested.map((item) => (
                <div key={item.code} className="surface-muted">
                  <div className="spread" style={{ gap: '0.5rem', alignItems: 'flex-start' }}>
                    <a
                      href={item.onet_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      aria-label={`${item.title} on O*NET (opens in a new tab)`}
                      style={{ fontWeight: 600, fontSize: '0.9rem' }}
                    >
                      {item.title}
                    </a>
                    <span className="badge badge-info">
                      {Math.round(item.similarity * 100)}% lexical overlap
                    </span>
                  </div>
                  <div className="tiny muted" style={{ marginTop: '0.2rem' }}>
                    O*NET-SOC {item.code}
                  </div>
                  {item.matched_software_skills?.length > 0 ? (
                    <p className="tiny" style={{ marginTop: '0.35rem', color: 'var(--color-text-secondary)' }}>
                      Software evidence: {item.matched_software_skills.slice(0, 3).map((s) => s.onet_example).join(', ')}
                    </p>
                  ) : item.matched_terms?.length > 0 ? (
                    <p className="tiny" style={{ marginTop: '0.35rem', color: 'var(--color-text-secondary)' }}>
                      Matched terms: {item.matched_terms.slice(0, 5).join(', ')}
                    </p>
                  ) : null}
                </div>
              ))}
            </div>
            <p style={{ marginTop: '0.75rem', fontSize: '0.75rem', color: 'var(--color-text-muted)' }}>
              {recommendations.disclaimer}
            </p>
          </section>
        )}

        {/* Live remote listings from Jobicy's public API. Results are always
            attributed and link to the original listing; nothing is fabricated
            when the provider is unavailable. */}
        <section
          className="card"
          data-testid="live-opportunities"
          aria-labelledby="opportunities-heading"
          style={{ marginBottom: '1.5rem' }}
        >
          <div className="spread" style={{ gap: '0.75rem', flexWrap: 'wrap', marginBottom: '0.35rem' }}>
            <h2 id="opportunities-heading" style={{ fontSize: '1rem', fontWeight: 700 }}>
              Live remote opportunities
            </h2>
            <span className="badge badge-neutral">Jobicy</span>
          </div>
          <p style={{ fontSize: '0.82rem', color: 'var(--color-text-secondary)', marginBottom: '0.875rem' }}>
            Search current remote listings from Jobicy&apos;s public API. The skill-overlap
            number is a deterministic coverage heuristic, not a hiring probability.
          </p>

          <form onSubmit={searchOpportunities}>
            <label className="label" htmlFor="opportunity-query">
              Role or skill keyword
            </label>
            <div style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap' }}>
              <input
                id="opportunity-query"
                className="input"
                style={{ maxWidth: '320px' }}
                value={oppQuery}
                onChange={(e) => setOppQuery(e.target.value)}
                placeholder="e.g. python, data analyst"
                maxLength={140}
              />
              <select
                className="input"
                aria-label="Employment type"
                style={{ maxWidth: '200px' }}
                value={oppType}
                onChange={(e) => setOppType(e.target.value)}
              >
                <option value="">Any type</option>
                <option value="internship">Internship</option>
                <option value="full-time">Full-time</option>
                <option value="part-time">Part-time</option>
                <option value="contract">Contract</option>
              </select>
              <button type="submit" className="btn btn-primary" disabled={oppLoading}>
                {oppLoading ? 'Searching…' : 'Search live roles'}
              </button>
            </div>
          </form>

          {oppError && (
            <div className="alert alert-error" role="alert" style={{ marginTop: '0.875rem' }}>
              {oppError}
            </div>
          )}

          {opportunities && !opportunities.available && (
            <div className="alert alert-info" role="status" style={{ marginTop: '0.875rem' }}>
              {opportunities.notice}{' '}
              <a href="https://jobicy.com" target="_blank" rel="noopener noreferrer">
                Browse Jobicy directly
              </a>
              .
            </div>
          )}

          {opportunities?.available && opportunities.items.length > 0 && (
            <div
              style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))',
                gap: '0.75rem',
                marginTop: '0.875rem',
              }}
            >
              {opportunities.items.map((item) => {
                const salary = formatSalary(item.salary)
                return (
                  <div key={item.id} className="surface-muted" data-testid={`opportunity-${item.id}`}>
                    <div className="spread" style={{ gap: '0.5rem', alignItems: 'flex-start' }}>
                      <a
                        href={item.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        aria-label={`${item.title} on Jobicy (opens in a new tab)`}
                        style={{ fontWeight: 600, fontSize: '0.9rem' }}
                      >
                        {item.title}
                      </a>
                      <span className="badge badge-info">{item.match_score}% skill overlap</span>
                    </div>
                    <div className="tiny muted" style={{ marginTop: '0.2rem' }}>
                      {item.company} · {item.location}
                    </div>
                    {item.employment_types?.length > 0 && (
                      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.3rem', marginTop: '0.4rem' }}>
                        {item.employment_types.map((type) => (
                          <span key={type} className="badge badge-medium">
                            {type}
                          </span>
                        ))}
                        {item.level && <span className="badge badge-info">{item.level}</span>}
                      </div>
                    )}
                    {item.excerpt && (
                      <p style={{ fontSize: '0.82rem', color: 'var(--color-text-secondary)', marginTop: '0.45rem' }}>
                        {item.excerpt}
                      </p>
                    )}
                    {item.match_explanation && (
                      <p className="tiny" style={{ marginTop: '0.4rem', color: 'var(--color-text-muted)' }}>
                        {item.match_explanation}
                      </p>
                    )}
                    {salary && (
                      <p className="tiny" style={{ marginTop: '0.3rem' }}>
                        Listed salary: {salary}
                      </p>
                    )}
                    <a
                      href={item.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="tiny"
                      style={{ display: 'inline-block', marginTop: '0.5rem' }}
                    >
                      View original listing on Jobicy
                    </a>
                  </div>
                )
              })}
            </div>
          )}

          {opportunities?.available && opportunities.items.length === 0 && (
            <p style={{ marginTop: '0.875rem', fontSize: '0.85rem', color: 'var(--color-text-muted)' }}>
              {opportunities.notice || 'No live remote listings matched these filters.'}
            </p>
          )}

          {opportunities && (
            <p style={{ marginTop: '0.75rem', fontSize: '0.75rem', color: 'var(--color-text-muted)' }}>
              {opportunities.attribution}{' '}
              <a href={opportunities.source_url} target="_blank" rel="noopener noreferrer">
                Jobicy
              </a>
              . {opportunities.disclaimer}
            </p>
          )}
        </section>

        {loading && (
          <div className="card" style={{ display: 'flex', gap: '0.75rem', alignItems: 'center' }}>
            <span className="spinner" /> Computing your readiness…
          </div>
        )}

        {!loading && notice && (
          <div className="alert alert-info" role="status">
            {notice}{' '}
            {!selected && (
              <>
                You can also set a <Link to="/profile">target role on your profile</Link> to make
                this the default.
              </>
            )}
          </div>
        )}

        {!loading && error && (
          <div className="alert alert-error" role="alert">
            {error}
          </div>
        )}

        {!loading && !error && gap && (
          <div data-testid="gap-analysis">
            {/* Readiness summary */}
            <div className="card" style={{ marginBottom: '1.5rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '1rem' }}>
                <div>
                  <div style={{ fontSize: '1.15rem', fontWeight: 700 }}>{gap.occupation_name}</div>
                  <div style={{ fontSize: '0.85rem', color: 'var(--color-text-secondary)' }}>
                    {gap.occupation_category} · {gap.target_source === 'profile.target_role'
                      ? 'target set on your profile'
                      : 'target selected for this analysis'}
                  </div>
                </div>
                <div style={{ textAlign: 'right' }}>
                  <div
                    style={{
                      fontSize: '2.25rem',
                      fontWeight: 800,
                      color: BAND_COLORS[gap.readiness_band] || 'var(--color-brand-light)',
                      lineHeight: 1,
                    }}
                  >
                    {gap.readiness_score}%
                  </div>
                  <div style={{ fontSize: '0.85rem', color: 'var(--color-text-secondary)' }}>
                    {gap.readiness_band}
                  </div>
                </div>
              </div>

              <div className="progress-bar-track" style={{ marginTop: '1rem' }}>
                <div
                  className="progress-bar-fill"
                  role="progressbar"
                  aria-valuenow={gap.readiness_score}
                  aria-valuemin={0}
                  aria-valuemax={100}
                  aria-label="Readiness score"
                  style={{
                    width: `${gap.readiness_score}%`,
                    background: BAND_COLORS[gap.readiness_band] || undefined,
                  }}
                />
              </div>

              <p style={{ marginTop: '0.875rem', fontSize: '0.9rem' }}>{gap.explanation}</p>
              <p style={{ marginTop: '0.5rem', fontSize: '0.78rem', color: 'var(--color-text-muted)' }}>
                {gap.disclaimer}
              </p>

              <div style={{ marginTop: '1.25rem', display: 'flex', gap: '0.75rem', flexWrap: 'wrap' }}>
                <Link
                  to="/roadmap"
                  className="btn btn-primary"
                  style={{ fontSize: '0.85rem' }}
                >
                  Build my learning roadmap
                </Link>
                <span className="badge badge-info">
                  {gap.matched_count}/{gap.required_count} required skills covered
                </span>
              </div>
            </div>

            {/* Matched / missing */}
            <div
              style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))',
                gap: '1.5rem',
              }}
            >
              <div className="card">
                <h2 style={{ fontSize: '1rem', fontWeight: 700, marginBottom: '0.875rem' }}>
                  Matched required skills ({gap.matched_skills.length})
                </h2>
                {gap.matched_skills.length === 0 ? (
                  <p style={{ fontSize: '0.85rem', color: 'var(--color-text-muted)' }}>
                    None of this role&apos;s required skills are in your profile yet.
                  </p>
                ) : (
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem' }}>
                    {gap.matched_skills.map((s) => (
                      <SkillBadge key={s.name} skill={s} tone="matched" />
                    ))}
                  </div>
                )}
              </div>

              <div className="card">
                <h2 style={{ fontSize: '1rem', fontWeight: 700, marginBottom: '0.875rem' }}>
                  Missing required skills ({gap.missing_skills.length})
                </h2>
                {gap.missing_skills.length === 0 ? (
                  <p style={{ fontSize: '0.85rem', color: 'var(--color-accent-green)' }}>
                    You cover every required skill for this role.
                  </p>
                ) : (
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem' }}>
                    {gap.missing_skills.map((s) => (
                      <SkillBadge key={s.name} skill={s} tone="missing" />
                    ))}
                  </div>
                )}
              </div>

              {gap.bonus_skills.length > 0 && (
                <div className="card">
                  <h2 style={{ fontSize: '1rem', fontWeight: 700, marginBottom: '0.875rem' }}>
                    Bonus skills you already have ({gap.bonus_skills.length})
                  </h2>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem' }}>
                    {gap.bonus_skills.map((s) => (
                      <SkillBadge key={s.name} skill={s} tone="bonus" />
                    ))}
                  </div>
                </div>
              )}

              {gap.unknown_skills.length > 0 && (
                <div className="card">
                  <h2 style={{ fontSize: '1rem', fontWeight: 700, marginBottom: '0.875rem' }}>
                    Skills not in the taxonomy ({gap.unknown_skills.length})
                  </h2>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem' }}>
                    {gap.unknown_skills.map((name) => (
                      <span key={name} className="badge badge-medium">
                        {name}
                      </span>
                    ))}
                  </div>
                  <p style={{ fontSize: '0.78rem', color: 'var(--color-text-muted)', marginTop: '0.75rem' }}>
                    These are recorded on your profile but are not part of the curated taxonomy used
                    for scoring, so they neither help nor hurt the score.
                  </p>
                </div>
              )}
            </div>
            <p style={{ marginTop: '0.75rem', fontSize: '0.78rem', color: 'var(--color-text-muted)' }}>
              Badge numbers show each skill&apos;s importance weight for this role (out of 5), not
              your proficiency level.
            </p>
          </div>
        )}
      </div>
    </div>
  )
}
