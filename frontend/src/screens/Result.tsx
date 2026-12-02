import { ArrowUpRight } from 'lucide-react'
import { useState } from 'react'
import { useApp } from '../appState'
import { cancelAnalysis, setChecklistItem } from '../api/documents'
import type { Analysis, Clause, ClauseCitation } from '../api/types'
import LegalTranslation from '../components/LegalTranslation'
import { DevFakeBanner, ErrorBox } from '../components/States'

const CATEGORY_ORDER: Clause['category'][] = ['must_check', 'caution', 'general']

function CitationBadges({ cite, t }: { cite: ClauseCitation; t: (key: string) => string }) {
  return (
    <>
      <span
        className={`badge ${cite.verified !== false ? 'badge--general' : 'badge--caution'}`}
        style={{ marginLeft: 6 }}
      >
        {cite.verified !== false ? t('chat.citation.verified') : t('chat.citation.unverified')}
      </span>
      {cite.effective !== undefined && cite.effective !== null && (
        <span className={`badge ${cite.effective ? 'badge--general' : 'badge--caution'}`} style={{ marginLeft: 6 }}>
          {cite.effective ? t('provision.current') : t('provision.notCurrent')}
        </span>
      )}
      {cite.version_warning && (
        <span className="badge badge--caution" style={{ marginLeft: 6 }}>
          {t(`version.${cite.version_warning}`)}
        </span>
      )}
    </>
  )
}

function escapeRegex(s: string): string {
  return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
}

function collectHighlightRanges(text: string, highlights: string[]): [number, number][] {
  const ranges: [number, number][] = []
  for (const h of highlights) {
    if (!h) continue
    let foundExact = false
    let from = 0
    for (let i = text.indexOf(h, from); i !== -1; i = text.indexOf(h, from)) {
      ranges.push([i, i + h.length])
      from = i + h.length
      foundExact = true
    }
    if (foundExact) continue

    const normalized = h.replace(/^[….\s]+|[….\s]+$/g, '')
    const tokens = normalized.split(/\s+/).filter(Boolean)
    if (tokens.length === 0) continue
    const pattern = tokens.map(escapeRegex).join('\\s+')
    const re = new RegExp(pattern, 'g')
    let match: RegExpExecArray | null
    while ((match = re.exec(text)) !== null) {
      if (match[0].length === 0) break
      ranges.push([match.index, match.index + match[0].length])
    }
  }
  return ranges
}

/** 서류 원문에서 결과가 짚은 문구를 형광펜(<mark>)으로 칠한다. 원문에 없는 문구는 건너뛴다. */
function HighlightedText({ text, highlights }: { text: string; highlights: string[] }) {
  const ranges = collectHighlightRanges(text, highlights)
  ranges.sort((a, b) => a[0] - b[0])
  const parts: React.ReactNode[] = []
  let pos = 0
  for (const [start, end] of ranges) {
    if (end <= pos) continue
    const s = Math.max(start, pos)
    if (s > pos) parts.push(text.slice(pos, s))
    parts.push(<mark key={s}>{text.slice(s, end)}</mark>)
    pos = end
  }
  if (pos < text.length) parts.push(text.slice(pos))
  return <p className="clause-original">{parts}</p>
}

export default function Result({ analysis, onChanged }: { analysis: Analysis; onChanged: () => void }) {
  const { t, navigate, refreshDocuments } = useApp()
  const result = analysis.result
  const checklist = analysis.checklist ?? []
  const [pending, setPending] = useState<Set<number>>(new Set())
  const [checklistError, setChecklistError] = useState<string | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)
  const [canceling, setCanceling] = useState(false)

  if (!result) return null

  const isDevFake =
    result.summary.includes('[DEV FAKE RESPONSE]') || result.summary_simple.includes('[DEV FAKE RESPONSE]')

  const sortedClauses = [...result.clauses].sort(
    (a, b) => CATEGORY_ORDER.indexOf(a.category) - CATEGORY_ORDER.indexOf(b.category),
  )

  async function toggle(index: number, done: boolean) {
    setChecklistError(null)
    setPending((prev) => new Set(prev).add(index))
    try {
      await setChecklistItem(analysis.id, index, done)
      refreshDocuments()
      onChanged()
    } catch {
      setChecklistError(t('result.checklist.error'))
    } finally {
      setPending((prev) => {
        const next = new Set(prev)
        next.delete(index)
        return next
      })
    }
  }

  async function cancel() {
    if (!window.confirm(t('result.cancelConfirm'))) return
    setActionError(null)
    setCanceling(true)
    try {
      await cancelAnalysis(analysis.id)
      refreshDocuments()
      onChanged()
    } catch {
      setActionError(t('myDocuments.actionError'))
    } finally {
      setCanceling(false)
    }
  }

  return (
    <div className="stack">
      <h1 className="page-title">{result.title}</h1>

      {isDevFake && <DevFakeBanner text={t('chat.devFake')} />}
      {result.not_immigration && <div className="state state--error">{t('result.notImmigration')}</div>}
      {actionError && <ErrorBox message={actionError} />}

      <div className="result-summary-card">
        <p style={{ margin: 0, fontWeight: 600 }}>{t('result.summary')}</p>
        <p style={{ margin: '6px 0' }}>{result.summary_simple || result.summary}</p>
        {result.situation_note && (
          <p style={{ margin: 0, fontSize: 13, color: 'var(--muted)' }}>
            {t('result.situationNote')}: {result.situation_note}
          </p>
        )}

        <div className="result-counts">
          <span className="badge badge--must_check">
            {t('result.counts.must_check')} {result.counts.must_check}
          </span>
          <span className="badge badge--caution">
            {t('result.counts.caution')} {result.counts.caution}
          </span>
          <span className="badge badge--general">
            {t('result.counts.general')} {result.counts.general}
          </span>
        </div>

        <span className={`badge badge--confidence-${result.confidence}`}>
          {t('result.confidence')}: {t(`chat.confidence.${result.confidence}`)}
        </span>

        {result.notice && <p className="page-desc" style={{ marginTop: 8 }}>{result.notice}</p>}

        {result.needs_expert && (
          <div className="state state--error" style={{ marginTop: 8, textAlign: 'left' }}>
            <strong>{t('result.needsExpert')}</strong>
            <p style={{ margin: '4px 0 0' }}>{t('result.needsExpert.desc')}</p>
          </div>
        )}
      </div>

      <div className="result-grid">
        <div>
          <h2 className="section-title">{t('result.clauses.title')}</h2>
          <div className="stack" style={{ gap: 8 }}>
            {sortedClauses.map((clause) => (
              <div key={clause.id} className={`clause-card ${clause.category}`}>
                <div className="clause-card__head">
                  <p className="clause-card__title">{clause.title}</p>
                  <span className={`badge badge--${clause.category}`}>{t(`result.category.${clause.category}`)}</span>
                </div>
                <p style={{ margin: 0, fontSize: 13 }}>{clause.explanation_simple}</p>
                {clause.highlights.length > 0 && (
                  <div>
                    {clause.highlights.map((h, i) => (
                      <span key={i} className="highlight-chip">
                        {h}
                      </span>
                    ))}
                  </div>
                )}
                {(clause.text || clause.explanation_detail || clause.citations.length > 0) && (
                  <details>
                    <summary>{t('result.clauses.viewOriginal')}</summary>
                    <div className="clause-card__detail">
                      {clause.text && <HighlightedText text={clause.text} highlights={clause.highlights} />}
                      {clause.explanation_detail && <p>{clause.explanation_detail}</p>}
                      {clause.citations.map((c, i) => (
                        <div key={i} style={{ marginTop: 8 }}>
                          <button
                            className="citation-card__link"
                            onClick={() => navigate({ name: 'provision', id: c.provision_id })}
                          >
                            {c.provision_id} <ArrowUpRight size={13} aria-hidden />
                            <CitationBadges cite={c} t={t} />
                          </button>
                          <p style={{ margin: '4px 0' }}>{c.quote_ko}</p>
                          <LegalTranslation text={c.quote_translation} status={c.translation_status} />
                        </div>
                      ))}
                    </div>
                  </details>
                )}
              </div>
            ))}
          </div>
        </div>

        <aside className="result-aside">
          {result.cautions.length > 0 && (
            <div>
              <h2 className="section-title">{t('result.cautions.title')}</h2>
              <div className="stack" style={{ gap: 8 }}>
                {result.cautions.map((c, i) => (
                  <div key={i} className="caution-card">
                    <div className="clause-card__head">
                      <p style={{ margin: 0, fontWeight: 600 }}>{c.title}</p>
                      <span className="badge badge--caution">{t(`result.caution.kind.${c.kind}`)}</span>
                    </div>
                    <p style={{ margin: '4px 0 0', fontSize: 13 }}>{c.explanation_simple}</p>
                    {(c.explanation_detail || c.detail || c.citations.length > 0) && (
                      <details style={{ marginTop: 6 }}>
                        <summary>{t('result.caution.detail')}</summary>
                        <div className="clause-card__detail">
                          {(c.explanation_detail || c.detail) && <p>{c.explanation_detail || c.detail}</p>}
                          {c.citations.map((cite, ci) => (
                            <div key={ci} style={{ marginTop: 8 }}>
                              <button
                                className="citation-card__link"
                                onClick={() => navigate({ name: 'provision', id: cite.provision_id })}
                              >
                                {cite.path || cite.provision_id} <ArrowUpRight size={13} aria-hidden />
                                <CitationBadges cite={cite} t={t} />
                              </button>
                              <p style={{ margin: '4px 0' }}>{cite.quote_ko}</p>
                              <LegalTranslation text={cite.quote_translation} status={cite.translation_status} />
                            </div>
                          ))}
                        </div>
                      </details>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {result.next_actions.length > 0 && (
            <div>
              <h2 className="section-title">
                {t('result.checklist.title')}
                <span className="count">
                  {checklist.filter((c) => c.done).length} / {result.next_actions.length}
                </span>
              </h2>
              {checklistError && <ErrorBox message={checklistError} />}
              <div className="checklist-progress" aria-hidden="true">
                <span
                  style={{
                    width: `${(checklist.filter((c) => c.done).length / Math.max(1, result.next_actions.length)) * 100}%`,
                  }}
                />
              </div>
              <div className="stack" style={{ gap: 8 }}>
                {result.next_actions.map((action, index) => {
                  const done = checklist.find((c) => c.index === index)?.done ?? false
                  return (
                    <label key={action.id} className={`next-action-item${done ? ' done' : ''}`}>
                      <input
                        type="checkbox"
                        checked={done}
                        disabled={pending.has(index)}
                        onChange={(e) => void toggle(index, e.target.checked)}
                      />
                      <span>
                        <span className="next-action-text">{action.text}</span>
                        {action.due && <span className="next-action-due">{action.due}</span>}
                      </span>
                    </label>
                  )
                })}
              </div>
            </div>
          )}

          {result.open_questions.length > 0 && (
            <div>
              <h2 className="section-title">{t('result.openQuestions.title')}</h2>
              <div className="stack" style={{ gap: 8 }}>
                {result.open_questions.map((q) => (
                  <div key={q.id} className="card">
                    <p style={{ margin: 0, fontWeight: 600 }}>{q.question}</p>
                    <p style={{ margin: '4px 0 0', fontSize: 13, color: 'var(--muted)' }}>{q.why}</p>
                    <button
                      type="button"
                      className="open-question-btn"
                      onClick={() => navigate({ name: 'chat', analysisId: analysis.id, q: q.question })}
                    >
                      {t('result.openQuestions.ask')} <ArrowUpRight size={13} aria-hidden />
                    </button>
                  </div>
                ))}
              </div>
            </div>
          )}

          <button className="btn btn--block" onClick={() => navigate({ name: 'chat', analysisId: analysis.id })}>
            {t('result.askMore')}
          </button>

          {analysis.status === 'review' && (
            <button
              type="button"
              className="btn btn--secondary btn--block"
              disabled={canceling}
              onClick={() => void cancel()}
            >
              {t('result.cancel')}
            </button>
          )}
        </aside>
      </div>
    </div>
  )
}
