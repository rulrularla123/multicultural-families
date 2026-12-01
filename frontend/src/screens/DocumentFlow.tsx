import { useCallback, useEffect, useRef, useState } from 'react'
import { useApp } from '../appState'
import { cancelAnalysis, getAnalysis } from '../api/documents'
import type { Analysis } from '../api/types'
import { ErrorBox, Loading } from '../components/States'
import Questions from './Questions'
import Progress from './Progress'
import Result from './Result'
import Steps from '../components/Steps'

const POLL_MS = 2000

export default function DocumentFlow({ id }: { id: string }) {
  const { t, navigate, refreshDocuments } = useApp()
  const [analysis, setAnalysis] = useState<Analysis | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [cancelError, setCancelError] = useState<string | null>(null)
  const [canceling, setCanceling] = useState(false)
  const [reloadTick, setReloadTick] = useState(0)
  const timerRef = useRef<number | null>(null)

  const reload = useCallback(() => {
    setError(null)
    setReloadTick((n) => n + 1)
  }, [])

  useEffect(() => {
    let active = true
    getAnalysis(id)
      .then((a) => {
        if (!active) return
        setAnalysis(a)
        setError(null)
      })
      .catch(() => {
        if (active) setError(t('common.error.notFound'))
      })
    return () => {
      active = false
    }
  }, [id, reloadTick, t])

  useEffect(() => {
    if (!analysis) return
    const active = analysis.status === 'uploaded' || analysis.status === 'analyzing'
    if (!active) return
    timerRef.current = window.setTimeout(() => setReloadTick((n) => n + 1), POLL_MS)
    return () => {
      if (timerRef.current) window.clearTimeout(timerRef.current)
    }
  }, [analysis])

  useEffect(() => {
    if (analysis?.status === 'canceled') navigate({ name: 'myDocuments' })
  }, [analysis, navigate])

  async function cancelUploaded(analysisId: string) {
    if (!window.confirm(t('progress.cancelConfirm'))) return
    setCancelError(null)
    setCanceling(true)
    try {
      await cancelAnalysis(analysisId)
      refreshDocuments()
      reload()
    } catch {
      setCancelError(t('myDocuments.actionError'))
    } finally {
      setCanceling(false)
    }
  }

  if (error) return <ErrorBox message={error} onRetry={reload} />
  if (!analysis) return <Loading />

  const step = { uploaded: 1, questions: 2, analyzing: 3, failed: 3, review: 4, done: 4, canceled: 0 }[analysis.status]

  function body(a: Analysis) {
    switch (a.status) {
      case 'uploaded':
        return (
          <div className="stack">
            <Loading label={t('progress.title')} />
            {cancelError && <ErrorBox message={cancelError} />}
            <button
              type="button"
              className="btn btn--secondary"
              disabled={canceling}
              onClick={() => void cancelUploaded(a.id)}
            >
              {t('progress.cancel')}
            </button>
          </div>
        )
      case 'questions':
        return <Questions analysis={a} onSubmitted={reload} />
      case 'analyzing':
      case 'failed':
        return <Progress analysis={a} onChanged={reload} />
      case 'review':
      case 'done':
        return <Result analysis={a} onChanged={reload} />
      default:
        return null
    }
  }

  if (!step) return null
  return (
    <div>
      <Steps current={step} done={analysis.status === 'done'} />
      {body(analysis)}
    </div>
  )
}
