import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { AppProvider } from '../AppContext'
import * as documentsApi from '../api/documents'
import type { Analysis } from '../api/types'
import { t } from '../i18n'
import Questions from './Questions'

vi.mock('../api/documents', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../api/documents')>()
  return {
    ...actual,
    submitAnswers: vi.fn(),
    cancelAnalysis: vi.fn(),
  }
})

function makeAnalysis(): Analysis {
  return {
    id: 'ana-1',
    created_at: '2026-01-01T00:00:00Z',
    updated_at: '2026-01-01T00:00:00Z',
    lang: 'ko',
    filename: 'contract.pdf',
    file_size: 1024,
    page_count: 2,
    masked_count: 1,
    status: 'questions',
    stage: null,
    error: null,
    title: '고용계약서',
    doc_type_label: '계약서',
    facts: [],
    answers: null,
    result: null,
    checklist: null,
    intake: {
      doc_kind: 'contract',
      doc_type_label: '계약서',
      title: '근로계약서 검토',
      summary: '주요 확인 질문을 입력해 주세요.',
      basic_info: [],
      questions: [
        {
          id: 'q1',
          text: '현재 체류자격이 무엇인가요?',
          why: '취업 허용 여부를 확인합니다.',
          options: [
            { id: 'f6', label: 'F-6 결혼이민' },
            { id: 'other', label: '기타' },
          ],
          allow_free_text: false,
        },
        {
          id: 'q2',
          text: '근무 시작 예정일을 알려주세요.',
          why: '신고 기한을 계산합니다.',
          options: [],
          allow_free_text: true,
        },
      ],
    },
  }
}

describe('Questions screen', () => {
  beforeEach(() => {
    localStorage.setItem('ui_lang', 'ko')
    window.location.hash = '#/documents/ana-1'
    vi.clearAllMocks()
  })

  it('미답변 제출 시 누락 카드 강조와 질문별 안내를 표시하고 선택하면 해제된다', async () => {
    const onSubmitted = vi.fn()
    render(
      <AppProvider>
        <Questions analysis={makeAnalysis()} onSubmitted={onSubmitted} />
      </AppProvider>,
    )

    fireEvent.click(screen.getByRole('button', { name: t('ko', 'questions.submit') }))

    expect(documentsApi.submitAnswers).not.toHaveBeenCalled()
    expect(document.getElementById('question-q1')).toHaveClass('question-card--missing')
    expect(document.getElementById('question-q2')).toHaveClass('question-card--missing')
    expect(screen.getAllByText(t('ko', 'questions.required'))).toHaveLength(2)

    fireEvent.click(screen.getByRole('button', { name: 'F-6 결혼이민' }))
    expect(document.getElementById('question-q1')).not.toHaveClass('question-card--missing')
    expect(document.getElementById('question-q2')).toHaveClass('question-card--missing')

    fireEvent.change(screen.getByPlaceholderText(t('ko', 'questions.freeTextPlaceholder')), {
      target: { value: '2026-05-01' },
    })
    expect(document.getElementById('question-q2')).not.toHaveClass('question-card--missing')

    vi.mocked(documentsApi.submitAnswers).mockResolvedValue(makeAnalysis())
    fireEvent.click(screen.getByRole('button', { name: t('ko', 'questions.submit') }))

    await waitFor(() => expect(onSubmitted).toHaveBeenCalledTimes(1))
    expect(documentsApi.submitAnswers).toHaveBeenCalledWith('ana-1', [
      { question_id: 'q1', option_id: 'f6', text: null },
      { question_id: 'q2', option_id: null, text: '2026-05-01' },
    ])
  })

  it('분석 취소 확인 시 cancelAnalysis를 호출한다', async () => {
    const confirmSpy = vi.spyOn(window, 'confirm').mockReturnValue(true)
    vi.mocked(documentsApi.cancelAnalysis).mockResolvedValue(undefined)

    render(
      <AppProvider>
        <Questions analysis={makeAnalysis()} onSubmitted={vi.fn()} />
      </AppProvider>,
    )

    fireEvent.click(screen.getByRole('button', { name: t('ko', 'questions.cancel') }))

    await waitFor(() => expect(documentsApi.cancelAnalysis).toHaveBeenCalledWith('ana-1'))
    expect(confirmSpy).toHaveBeenCalled()
    confirmSpy.mockRestore()
  })
})
