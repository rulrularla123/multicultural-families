import { useEffect, useRef, useState } from 'react'
import { useApp } from '../appState'
import { useChatThread } from '../chatContext'
import type { DisplayMessage } from '../chatContext'
import { streamChat } from '../api/client'
import { addRecentQuestion } from '../recentQuestions'
import type { ChatMessage as ApiChatMessage, StageEvent } from '../api/types'
import CitationCard from '../components/CitationCard'
import MarkdownText from '../components/MarkdownText'
import { DevFakeBanner } from '../components/States'

const SUGGESTED_KEYS = ['chat.suggested.1', 'chat.suggested.2', 'chat.suggested.3', 'chat.suggested.4']
const MAX_CHAT_CHARS = 1000

function uid() {
  return Math.random().toString(36).slice(2)
}

export default function Chat({ analysisId, initialQuestion }: { analysisId?: string; initialQuestion?: string }) {
  const { lang, t } = useApp()
  const threadKey = analysisId ?? '_general'
  const { messages, setMessages, sessionId } = useChatThread(threadKey)
  const [input, setInput] = useState('')
  const [validationError, setValidationError] = useState<string | null>(null)
  const [stage, setStage] = useState<StageEvent | null>(null)
  const [busy, setBusy] = useState(false)
  const scrollRef = useRef<HTMLDivElement>(null)
  const abortRef = useRef<AbortController | null>(null)

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: 'smooth' })
  }, [messages, stage])

  useEffect(() => () => abortRef.current?.abort(), [])

  // 홈에서 넘어온 질문은 한 번만 보낸다.
  // 개발 모드(StrictMode)는 화면을 한 번 내렸다 다시 올리는데, 그때 위의 정리 함수가 요청을 끊는다.
  // 그래서 바로 보내지 않고 타이머로 미뤄, 첫 정리 때는 타이머만 취소되고 다시 올라온 화면이 보내게 한다.
  const sentInitialRef = useRef(false)
  useEffect(() => {
    if (!initialQuestion || sentInitialRef.current) return
    const timer = window.setTimeout(() => {
      sentInitialRef.current = true
      void send(initialQuestion)
    }, 0)
    return () => window.clearTimeout(timer)
  }, [initialQuestion]) // eslint-disable-line react-hooks/exhaustive-deps

  function validateMessage(raw: string): string | null {
    const trimmed = raw.trim()
    if (!trimmed) return t('chat.validation.empty')
    if (trimmed.length > MAX_CHAT_CHARS) {
      return t('chat.validation.tooLong').replace('{n}', String(trimmed.length))
    }
    return null
  }

  async function send(text: string) {
    if (busy) return
    const trimmed = text.trim()
    const invalid = validateMessage(text)
    if (invalid) {
      setValidationError(invalid)
      return
    }
    setValidationError(null)
    setInput('')
    addRecentQuestion(trimmed, analysisId)
    const userMsg: DisplayMessage = { id: uid(), role: 'user', content: trimmed }
    const assistantId = uid()
    const history: ApiChatMessage[] = messages
      .filter((m) => !m.error)
      .slice(-20)
      .map((m) => ({ role: m.role, content: m.content }))

    setMessages((prev) => [...prev, userMsg, { id: assistantId, role: 'assistant', content: '', pending: true }])
    setBusy(true)
    setStage(null)

    const controller = new AbortController()
    abortRef.current = controller

    const markError = () => {
      setStage(null)
      setInput((prev) => (prev ? prev : trimmed))
      setMessages((prev) =>
        prev.map((m) =>
          m.id === assistantId ? { ...m, pending: false, error: t('chat.error'), failedPrompt: trimmed } : m,
        ),
      )
    }

    await streamChat(
      {
        message: trimmed,
        lang,
        history,
        session_id: sessionId,
        analysis_id: analysisId ?? null,
      },
      {
        onStage: (ev) => setStage(ev),
        onDelta: (chunk) => {
          setMessages((prev) =>
            prev.map((m) => (m.id === assistantId ? { ...m, content: m.content + chunk } : m)),
          )
        },
        onReset: () => {
          setMessages((prev) => prev.map((m) => (m.id === assistantId ? { ...m, content: '' } : m)))
        },
        onAnswer: (answer) => {
          setStage(null)
          setMessages((prev) =>
            prev.map((m) =>
              m.id === assistantId ? { ...m, content: answer.answer, answer, pending: false, failedPrompt: undefined } : m,
            ),
          )
        },
        onError: () => {
          markError()
        },
      },
      controller.signal,
    )
    // 답이 오기 전에 연결이 끊기면(취소·네트워크) 말줄임표로 멈춰 있지 않게 오류로 바꾼다
    setMessages((prev) => {
      const stillPending = prev.some((m) => m.id === assistantId && m.pending)
      if (!stillPending) return prev
      if (!controller.signal.aborted) {
        setInput((cur) => (cur ? cur : trimmed))
      }
      return prev.map((m) =>
        m.id === assistantId && m.pending
          ? { ...m, pending: false, error: t('chat.error'), failedPrompt: trimmed }
          : m,
      )
    })
    setStage(null)
    setBusy(false)
  }

  function onSubmit(e: React.FormEvent) {
    e.preventDefault()
    void send(input)
  }

  const trimmedLen = input.trim().length
  const isOverLimit = trimmedLen > MAX_CHAT_CHARS

  return (
    <div className="chat-layout">
      {analysisId && <DevFakeBanner text={t('chat.fromDocument')} />}
      <div className="chat-messages" ref={scrollRef} aria-live="polite">
        {messages.length === 0 && (
          <div className="state state--empty">
            <p>
              <strong>{t('chat.empty.title')}</strong>
            </p>
            <div className="chat-suggested">
              {SUGGESTED_KEYS.map((k) => (
                <button key={k} onClick={() => void send(t(k))}>
                  {t(k)}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((m) => {
          const sourceByProvision = m.answer
            ? new Map(m.answer.sources.map((s) => [s.provision_id, s]))
            : null
          return (
            <div key={m.id} className={`chat-bubble chat-bubble--${m.role}`}>
              {m.content.includes('[DEV FAKE RESPONSE]') && <DevFakeBanner text={t('chat.devFake')} />}
              {m.role === 'assistant' ? (
                m.content ? (
                  <MarkdownText
                    text={m.content}
                    onCiteClick={(n) =>
                      document.getElementById(`citation-${m.id}-${n}`)?.scrollIntoView?.({
                        behavior: 'smooth',
                        block: 'nearest',
                      })
                    }
                  />
                ) : m.pending ? (
                  '…'
                ) : null
              ) : (
                m.content
              )}

              {m.error && (
                <div className="chat-retry-row">
                  <p style={{ color: 'var(--danger)', margin: 0 }}>{m.error}</p>
                  {m.failedPrompt && (
                    <button
                      type="button"
                      className="btn btn--secondary"
                      disabled={busy}
                      onClick={() => void send(m.failedPrompt!)}
                    >
                      {t('common.retry')}
                    </button>
                  )}
                </div>
              )}

              {m.answer && (
                <>
                  {(m.answer.kind ?? 'answer') === 'answer' && (
                    <div style={{ marginTop: 8 }}>
                      <span className={`badge badge--confidence-${m.answer.confidence}`}>
                        {t(`chat.confidence.${m.answer.confidence}`)}
                      </span>
                    </div>
                  )}

                  {m.answer.notice && (
                    <p style={{ color: 'var(--muted)', marginTop: 6, fontSize: 13 }}>{m.answer.notice}</p>
                  )}

                  {m.answer.needs_expert && (
                    <p style={{ color: 'var(--danger)', marginTop: 6, fontSize: 13 }}>{t('chat.needsExpert')}</p>
                  )}

                  {m.answer.citations.length > 0 && (
                    <div className="citation-list">
                      <strong style={{ fontSize: 13 }}>{t('chat.citations.title')}</strong>
                      {m.answer.citations.map((c) => (
                        <CitationCard
                          key={c.index}
                          id={`citation-${m.id}-${c.index}`}
                          citation={c}
                          source={sourceByProvision?.get(c.provision_id)}
                        />
                      ))}
                    </div>
                  )}

                  {m.answer.follow_up_questions.length > 0 && (
                    <div className="chat-suggested">
                      {m.answer.follow_up_questions.map((q, i) => (
                        <button key={i} onClick={() => void send(q)}>
                          {q}
                        </button>
                      ))}
                    </div>
                  )}
                </>
              )}
            </div>
          )
        })}

        {stage && <div className="chat-stage">{t(`chat.stage.${stage.stage}`) || stage.label}</div>}
      </div>

      <form className="chat-input-form" onSubmit={onSubmit}>
        <div className="chat-input-row">
          <textarea
            value={input}
            placeholder={t('chat.placeholder')}
            onChange={(e) => {
              const val = e.target.value
              setInput(val)
              const tLen = val.trim().length
              setValidationError(
                tLen > MAX_CHAT_CHARS ? t('chat.validation.tooLong').replace('{n}', String(tLen)) : null,
              )
            }}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault()
                void send(input)
              }
            }}
            aria-label={t('chat.placeholder')}
          />
          <button className="btn" type="submit" disabled={busy || isOverLimit}>
            {busy ? t('chat.sending') : t('chat.send')}
          </button>
        </div>
        <div className="chat-input-foot">
          {validationError ? (
            <span className="chat-validation-error" role="alert">
              {validationError}
            </span>
          ) : (
            <span />
          )}
          <span className={`chat-char-count${isOverLimit ? ' chat-char-count--over' : ''}`}>
            {t('chat.charCount').replace('{n}', String(input.length))}
          </span>
        </div>
      </form>
    </div>
  )
}
