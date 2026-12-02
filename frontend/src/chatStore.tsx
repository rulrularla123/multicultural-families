// 화면 전환(예: 근거 조문 보기 → 뒤로)으로 Chat 화면이 다시 마운트돼도 대화가 사라지지 않도록
// 메시지 상태를 AppProvider와 함께 계속 떠 있는 이 store에 둔다. 서류별 후속 질문은 analysisId로 구분한다.
import { useCallback, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { ChatStoreCtx } from './chatContext'
import type { DisplayMessage } from './chatContext'

function uid() {
  return Math.random().toString(36).slice(2)
}

export function ChatStoreProvider({ children }: { children: ReactNode }) {
  const [threads, setThreads] = useState<Record<string, DisplayMessage[]>>({})
  const sessionIds = useRef<Record<string, string>>({})

  const getMessages = useCallback((key: string) => threads[key] ?? [], [threads])

  const setMessages = useCallback((key: string, updater: (prev: DisplayMessage[]) => DisplayMessage[]) => {
    setThreads((prev) => ({ ...prev, [key]: updater(prev[key] ?? []) }))
  }, [])

  const getSessionId = useCallback((key: string) => {
    if (!sessionIds.current[key]) sessionIds.current[key] = uid()
    return sessionIds.current[key]
  }, [])

  return (
    <ChatStoreCtx.Provider value={{ getMessages, setMessages, getSessionId }}>{children}</ChatStoreCtx.Provider>
  )
}
