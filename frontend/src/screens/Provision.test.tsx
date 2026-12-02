import { render, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { AppProvider } from '../AppContext'
import { ApiError } from '../api/client'
import * as provisionsApi from '../api/provisions'
import type { ProvisionDetail } from '../api/types'
import { t } from '../i18n'
import Provision from './Provision'

vi.mock('../api/provisions', () => ({
  getProvision: vi.fn(),
  getRelatedProvisions: vi.fn(),
}))

function makeProvision(overrides: Partial<ProvisionDetail> = {}): ProvisionDetail {
  return {
    id: 'prov-1',
    document_id: 'doc-1',
    document_title: '출입국관리법',
    doc_type: 'law',
    level: 'article',
    number_label: '제25조',
    path: '출입국관리법 제25조',
    full_text_ko: '체류기간을 초과하여 체류하려면 미리 연장 허가를 받아야 한다.',
    summary_vi: 'Cần xin gia hạn trước khi hết hạn.',
    summary_ko: '만료 전에 연장 허가 필요',
    summary_translation_status: 'translated',
    effective: true,
    effective_from: '2024-01-01',
    effective_to: null,
    status: 'effective',
    source_url: 'https://www.law.go.kr/example',
    reviewed: true,
    reviewed_by: 'tester',
    reviewed_at: '2024-02-01',
    version_status: 'current',
    version_warning: null,
    ...overrides,
  }
}

function renderProvision(id = 'prov-1') {
  return render(
    <AppProvider>
      <Provision id={id} />
    </AppProvider>,
  )
}

describe('Provision screen', () => {
  beforeEach(() => {
    localStorage.setItem('ui_lang', 'ko')
    window.location.hash = '#/provision/prov-1'
    vi.clearAllMocks()
    vi.mocked(provisionsApi.getRelatedProvisions).mockResolvedValue([])
  })

  it('current 상태면 미확인 경고를 표시하지 않는다', async () => {
    vi.mocked(provisionsApi.getProvision).mockResolvedValue(makeProvision({ version_status: 'current' }))
    renderProvision()

    await waitFor(() => expect(screen.getByText(t('ko', 'provision.version.current'))).toBeInTheDocument())
    expect(screen.queryByText(t('ko', 'provision.version.uncheckedNote'))).not.toBeInTheDocument()
    expect(screen.queryByText(t('ko', 'provision.version.outdatedNote'))).not.toBeInTheDocument()
  })

  it('upcoming 상태면 시행 예정 안내를 보여주고 미확인 경고를 띄우지 않는다', async () => {
    vi.mocked(provisionsApi.getProvision).mockResolvedValue(
      makeProvision({
        version_status: 'upcoming',
        upcoming_effective_from: '2027-03-01',
      }),
    )
    renderProvision()

    await waitFor(() => expect(screen.getByText(t('ko', 'provision.version.upcoming'))).toBeInTheDocument())
    expect(screen.queryByText(t('ko', 'provision.version.uncheckedNote'))).not.toBeInTheDocument()
    expect(screen.getByText(/바뀐 내용이 시행됩니다/)).toBeInTheDocument()
  })

  it('outdated 상태면 구판 경고를 표시한다', async () => {
    vi.mocked(provisionsApi.getProvision).mockResolvedValue(makeProvision({ version_status: 'outdated' }))
    renderProvision()

    await waitFor(() => expect(screen.getByText(t('ko', 'provision.version.outdatedNote'))).toBeInTheDocument())
  })

  it('unknown 상태와 폐지일(effective_to)을 정확히 표시한다', async () => {
    vi.mocked(provisionsApi.getProvision).mockResolvedValue(
      makeProvision({
        effective: false,
        effective_to: '2025-01-15',
        version_status: 'unknown',
      }),
    )
    renderProvision()

    await waitFor(() => expect(screen.getByText(t('ko', 'provision.version.uncheckedNote'))).toBeInTheDocument())
    expect(screen.getByText(t('ko', 'provision.notCurrent'))).toBeInTheDocument()
    expect(screen.getByText(t('ko', 'provision.version.repealed'))).toBeInTheDocument()
    expect(screen.getByText(/폐지일:/)).toBeInTheDocument()
  })

  it('없는 조문 ID(404)면 "조문을 찾을 수 없음" 안내를 보여 준다 (US-02 실패)', async () => {
    vi.mocked(provisionsApi.getProvision).mockRejectedValue(new ApiError(404, 'Provision not found.'))
    renderProvision('missing-id')

    await waitFor(() => expect(screen.getByText(t('ko', 'provision.notFound'))).toBeInTheDocument())
    expect(screen.queryByText(t('ko', 'provision.error'))).not.toBeInTheDocument()
  })
})
