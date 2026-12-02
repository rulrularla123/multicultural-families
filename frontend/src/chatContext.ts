import { createContext, useCallback, useContext } from 'react'
import type { AnswerPayload } from './api/types'

export interface DisplayMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  answer?: AnswerPayload
  pending?: boolean
  error?: string
  failedPrompt?: string
}

export interface ChatStoreValue {
  getMessages: (key: string) => DisplayMessage[]
  setMessages: (key: string, updater: (prev: DisplayMessage[]) => DisplayMessage[]) => void
  getSessionId: (key: string) => string
}

export const ChatStoreCtx = createContext<ChatStoreValue | null>(null)

export function useChatThread(key: string) {
  const ctx = useContext(ChatStoreCtx)
  if (!ctx) throw new Error('useChatThread must be used within ChatStoreProvider')
  const messages = ctx.getMessages(key)
  const setMessages = useCallback(
    (updater: (prev: DisplayMessage[]) => DisplayMessage[]) => ctx.setMessages(key, updater),
    [ctx, key],
  )
  const sessionId = ctx.getSessionId(key)
  return { messages, setMessages, sessionId }
}
