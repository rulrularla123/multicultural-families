import { useCallback, useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import type { Lang } from './api/types'
import { AppCtx } from './appState'
import type { AppContextValue } from './appState'
import { t as translate } from './i18n'
import type { View } from './nav'
import { hashToView, sameView, viewToHash } from './nav'

function loadLang(): Lang {
  try {
    const saved = localStorage.getItem('ui_lang')
    if (saved === 'vi' || saved === 'ko') return saved
  } catch {
    /* ignore */
  }
  return 'vi'
}

function initialView(): View {
  if (typeof window === 'undefined') return { name: 'home' }
  return hashToView(window.location.hash)
}

function syncHash(v: View) {
  if (typeof window === 'undefined') return
  const next = viewToHash(v)
  if (window.location.hash !== next) window.location.hash = next
}

export function AppProvider({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<Lang>(loadLang)
  const [stack, setStack] = useState<View[]>(() => [initialView()])
  const [docsVersion, setDocsVersion] = useState(0)

  useEffect(() => {
    document.documentElement.lang = lang
  }, [lang])

  useEffect(() => {
    function onHashChange() {
      const target = hashToView(window.location.hash)
      setStack((prev) => {
        const current = prev[prev.length - 1]
        if (current && sameView(current, target)) return prev
        if (target.name === 'home' || target.name === 'myDocuments' || target.name === 'chat') return [target]
        return [...prev, target]
      })
    }
    window.addEventListener('hashchange', onHashChange)
    return () => window.removeEventListener('hashchange', onHashChange)
  }, [])

  const setLang = useCallback((l: Lang) => {
    setLangState(l)
    try {
      localStorage.setItem('ui_lang', l)
    } catch {
      /* ignore */
    }
  }, [])

  const navigate = useCallback((v: View) => {
    syncHash(v)
    setStack((prev) => {
      if (prev.length > 0 && sameView(prev[prev.length - 1], v)) return prev
      if (v.name === 'home' || v.name === 'myDocuments' || v.name === 'chat') return [v]
      return [...prev, v]
    })
  }, [])

  const back = useCallback(() => {
    setStack((prev) => {
      if (prev.length <= 1) return prev
      const next = prev.slice(0, -1)
      syncHash(next[next.length - 1])
      return next
    })
  }, [])

  const refreshDocuments = useCallback(() => {
    setDocsVersion((n) => n + 1)
  }, [])

  const value = useMemo<AppContextValue>(
    () => ({
      lang,
      setLang,
      t: (key: string) => translate(lang, key),
      view: stack[stack.length - 1],
      navigate,
      back,
      canGoBack: stack.length > 1,
      docsVersion,
      refreshDocuments,
    }),
    [lang, setLang, stack, navigate, back, docsVersion, refreshDocuments],
  )

  return <AppCtx.Provider value={value}>{children}</AppCtx.Provider>
}
