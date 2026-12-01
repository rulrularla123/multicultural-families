import { createContext, useContext } from 'react'
import type { Lang } from './api/types'
import type { View } from './nav'

export interface AppContextValue {
  lang: Lang
  setLang: (l: Lang) => void
  t: (key: string) => string
  view: View
  navigate: (v: View) => void
  back: () => void
  canGoBack: boolean
  docsVersion: number
  refreshDocuments: () => void
}

export const AppCtx = createContext<AppContextValue | null>(null)

export function useApp(): AppContextValue {
  const ctx = useContext(AppCtx)
  if (!ctx) throw new Error('useApp must be used within AppProvider')
  return ctx
}
