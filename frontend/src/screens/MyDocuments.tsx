import { Plus } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { useApp } from '../appState'
import { cancelAnalysis, deleteAnalysis, listMyAnalyses } from '../api/documents'
import type { AnalysisListItem } from '../api/types'
import AnalysisTable from '../components/AnalysisTable'
import PageHeader from '../components/PageHeader'
import { EmptyState, ErrorBox, Loading } from '../components/States'

export default function MyDocuments() {
  const { t, navigate, refreshDocuments } = useApp()
  const [items, setItems] = useState<AnalysisListItem[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)
  const [reloadTick, setReloadTick] = useState(0)

  const reload = useCallback(() => {
    setError(null)
    setActionError(null)
    setReloadTick((n) => n + 1)
  }, [])

  useEffect(() => {
    let active = true
    listMyAnalyses()
      .then((list) => {
        if (!active) return
        setItems(list)
        setError(null)
      })
      .catch(() => {
        if (active) setError(t('common.error.generic'))
      })
    return () => {
      active = false
    }
  }, [reloadTick, t])

  async function remove(id: string) {
    if (!window.confirm(t('myDocuments.deleteConfirm'))) return
    setActionError(null)
    try {
      await deleteAnalysis(id)
      refreshDocuments()
      reload()
    } catch {
      setActionError(t('myDocuments.actionError'))
    }
  }

  async function cancel(id: string) {
    if (!window.confirm(t('myDocuments.cancelConfirm'))) return
    setActionError(null)
    try {
      await cancelAnalysis(id)
      refreshDocuments()
      reload()
    } catch {
      setActionError(t('myDocuments.actionError'))
    }
  }

  return (
    <div>
      <PageHeader
        title={
          <>
            {t('myDocuments.title')} {items && <span style={{ color: 'var(--faint)' }}>{items.length}</span>}
          </>
        }
        actions={
          <button className="btn" onClick={() => navigate({ name: 'newDocument' })}>
            <Plus size={14} strokeWidth={2} aria-hidden /> {t('myDocuments.newDoc')}
          </button>
        }
      />

      {error && <ErrorBox message={error} onRetry={reload} />}
      {actionError && <ErrorBox message={actionError} />}
      {!items && !error && <Loading />}
      {items && items.length === 0 && (
        <EmptyState
          message={t('myDocuments.empty')}
          action={
            <button className="btn" onClick={() => navigate({ name: 'newDocument' })}>
              {t('myDocuments.newDoc')}
            </button>
          }
        />
      )}
      {items && items.length > 0 && (
        <AnalysisTable items={items} onCancel={(id) => void cancel(id)} onDelete={(id) => void remove(id)} />
      )}
    </div>
  )
}
