import { describe, expect, it } from 'vitest'
import { ApiError } from '../api/client'
import { maskIdentifiers, prepareUpload } from './prepareUpload'

describe('maskIdentifiers', () => {
  it('외국인등록번호·주민등록번호를 가린다', () => {
    expect(maskIdentifiers('번호는 900101-5123456 입니다')).toBe('번호는 [등록번호 가림] 입니다')
    expect(maskIdentifiers('공백 900101 2123456 끝')).toBe('공백 [등록번호 가림] 끝')
  })

  it('여권번호와 휴대전화 번호를 가린다', () => {
    expect(maskIdentifiers('여권 M12345678 / AB1234567')).toBe('여권 [여권번호 가림] / [여권번호 가림]')
    expect(maskIdentifiers('연락처 010-1234-5678 및 010 9876 5432')).toBe(
      '연락처 [전화번호 가림] 및 [전화번호 가림]',
    )
  })

  it('체류자격 코드 등 일반 문자열은 바꾸지 않는다', () => {
    expect(maskIdentifiers('F-6 결혼이민 체류기간 연장')).toBe('F-6 결혼이민 체류기간 연장')
  })
})

describe('prepareUpload', () => {
  it('10MB를 넘는 파일은 413 ApiError를 던진다', async () => {
    const big = new File(['x'], 'big.pdf', { type: 'application/pdf' })
    Object.defineProperty(big, 'size', { value: 10 * 1024 * 1024 + 1 })
    await expect(prepareUpload(big)).rejects.toMatchObject({ status: 413 })
    await expect(prepareUpload(big)).rejects.toBeInstanceOf(ApiError)
  })

  it('지원하지 않는 확장자는 415 ApiError를 던진다', async () => {
    const bad = new File(['hello'], 'notes.txt', { type: 'text/plain' })
    await expect(prepareUpload(bad)).rejects.toMatchObject({ status: 415 })
  })
})
