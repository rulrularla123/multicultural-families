import { useState } from 'react'
import { useApp } from '../appState'
import { cancelAnalysis, submitAnswers } from '../api/documents'
import type { Analysis } from '../api/types'
import { ErrorBox } from '../components/States'

const STEPS = ['extracted', 'searching', 'analyzing', 'verifying']

export default function Progress({ analysis, onChanged }: { analysis: Analysis; onChanged: () => void }) {
  const { t, navigate, refreshDocuments } = useApp()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const currentIndex = STEPS.indexOf(analysis.stage ?? '')

  async function cancel() {
    if (!window.confirm(t('progress.cancelConfirm'))) return
    setError(null)
    setBusy(true)
    try {
      await cancelAnalysis(analysis.id)
      refreshDocuments()
      navigate({ name: 'myDocuments' })
    } catch {
      setError(t('myDocuments.actionError'))
    } finally {
      setBusy(false)
    }
  }

  async function retry() {
    setError(null)
    setBusy(true)
    try {
      await submitAnswers(analysis.id, analysis.answers ?? [])
      refreshDocuments()
      onChanged()
    } catch {
      setError(t('upload.error.generic'))
    } finally {
      setBusy(false)
    }
  }

  if (analysis.status === 'failed') {
    return (
      <div className="stack">
        <h1 className="page-title">{t('progress.failed.title')}</h1>
        <ErrorBox message={error ?? analysis.error ?? t('upload.error.generic')} />
        <button className="btn" disabled={busy} onClick={() => void retry()}>
          {t('progress.failed.retry')}
        </button>
      </div>
    )
  }

  return (
    <div className="stack">
      <h1 className="page-title">{t('progress.title')}</h1>
      {error && <ErrorBox message={error} />}
      <div className="progress-steps">
        {STEPS.map((step, i) => (
          <div
            key={step}
            className={`progress-step${i === currentIndex ? ' active' : ''}${
              currentIndex >= 0 && i < currentIndex ? ' done' : ''
            }`}
          >
            <span className="progress-dot" />
            {t(`progress.stage.${step}`)}
          </div>
        ))}
      </div>
      <button className="btn btn--secondary" disabled={busy} onClick={() => void cancel()}>
        {t('progress.cancel')}
      </button>
    </div>
  )
}
