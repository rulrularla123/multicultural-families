import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { AppProvider } from '../AppContext'
import * as clientApi from '../api/client'
import type { AnswerPayload } from '../api/types'
import { ChatStoreProvider } from '../chatStore'
import { t } from '../i18n'
import Chat from './Chat'

vi.mock('../api/client', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../api/client')>()
  return {
    ...actual,
    streamChat: vi.fn(),
  }
})

function renderChat() {
  return render(
    <AppProvider>
      <ChatStoreProvider>
        <Chat />
      </ChatStoreProvider>
    </AppProvider>,
  )
}

function makeAnswer(): AnswerPayload {
  return {
    kind: 'answer',
    lang: 'ko',
    as_of: '2026-12-01',
    answer: '신고 기한 안내는 **[1]** 조문을 확인하세요.',
    citations: [
      {
        index: 1,
        provision_id: 'prov-36',
        quote_ko: '전입한 날부터 15일 이내에 전입신고를 하여야 한다.',
        quote_translation: '',
        verified: true,
        verify_error: null,
        effective: true,
        version_warning: null,
      },
    ],
    confidence: 'high',
    needs_expert: false,
    follow_up_questions: [],
    notice: null,
    disclaimer: '참고용 안내',
    sources: [
      {
        provision_id: 'prov-36',
        document_id: 'doc-immigration',
        title: '출입국관리법',
        path: '제36조(체류지 변경신고)',
        retrieved_by: 'hybrid',
      },
    ],
    number_checks: [],
  }
}

describe('Chat screen', () => {
  beforeEach(() => {
    localStorage.setItem('ui_lang', 'ko')
    window.location.hash = '#/chat'
    vi.clearAllMocks()
  })

  it('빈 입력 제출 및 1000자 초과 입력 시 사유를 안내한다', () => {
    renderChat()

    fireEvent.click(screen.getByRole('button', { name: t('ko', 'chat.send') }))
    expect(screen.getByText(t('ko', 'chat.validation.empty'))).toBeInTheDocument()
    expect(clientApi.streamChat).not.toHaveBeenCalled()

    const textarea = screen.getByLabelText(t('ko', 'chat.placeholder')) as HTMLTextAreaElement
    const longText = '가'.repeat(1005)
    fireEvent.change(textarea, { target: { value: longText } })
    expect(textarea.value).toHaveLength(1005)
    expect(screen.getByText(/1,000자까지만 보낼 수 있어요/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: t('ko', 'chat.send') })).toBeDisabled()
  })

  it('오류 발생 시 질문을 입력창에 복원하고 재시도 버튼을 제공한다', async () => {
    vi.mocked(clientApi.streamChat).mockImplementation(async (_body, handlers) => {
      handlers.onError('network_error')
    })

    renderChat()
    const textarea = screen.getByLabelText(t('ko', 'chat.placeholder')) as HTMLTextAreaElement
    fireEvent.change(textarea, { target: { value: '체류지 변경 신고 기간이 언제인가요?' } })
    fireEvent.click(screen.getByRole('button', { name: t('ko', 'chat.send') }))

    await waitFor(() => expect(screen.getByRole('button', { name: t('ko', 'common.retry') })).toBeInTheDocument())
    expect(textarea.value).toBe('체류지 변경 신고 기간이 언제인가요?')

    fireEvent.click(screen.getByRole('button', { name: t('ko', 'common.retry') }))
    await waitFor(() => expect(clientApi.streamChat).toHaveBeenCalledTimes(2))
  })

  it('답변 내 [1] 인용 마커를 클릭 가능한 버튼으로 렌더링하고 출처 카드에 제목·조문을 표시한다', async () => {
    vi.mocked(clientApi.streamChat).mockImplementation(async (_body, handlers) => {
      handlers.onAnswer(makeAnswer())
    })

    renderChat()
    const textarea = screen.getByLabelText(t('ko', 'chat.placeholder'))
    fireEvent.change(textarea, { target: { value: '체류지 신고 알려주세요' } })
    fireEvent.click(screen.getByRole('button', { name: t('ko', 'chat.send') }))

    await waitFor(() => expect(screen.getByText(/신고 기한 안내는/)).toBeInTheDocument())
    const markerBtn = screen.getByRole('button', { name: '[1]' })
    expect(markerBtn).toHaveClass('citation-ref')
    expect(screen.getByText(/출입국관리법 · 제36조\(체류지 변경신고\)/)).toBeInTheDocument()
    expect(screen.getByText(t('ko', 'provision.current'))).toBeInTheDocument()
  })
})
