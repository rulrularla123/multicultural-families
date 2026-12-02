import { describe, expect, it } from 'vitest'
import { hashToView, sameView, viewToHash } from './nav'
import type { View } from './nav'

describe('nav hash routing', () => {
  it('주요 화면 View와 URL 해시를 왕복 변환한다', () => {
    const views: View[] = [
      { name: 'home' },
      { name: 'chat' },
      { name: 'chat', analysisId: 'a-123' },
      { name: 'provision', id: 'law-1/art-2' },
      { name: 'newDocument' },
      { name: 'document', id: 'doc-99' },
      { name: 'myDocuments' },
    ]
    for (const v of views) {
      expect(hashToView(viewToHash(v))).toEqual(v)
    }
  })

  it('잘못된 인코딩 해시는 홈으로 폴백한다', () => {
    expect(hashToView('#/provision/%E0%A4%A')).toEqual({ name: 'home' })
    expect(hashToView('#/unknown')).toEqual({ name: 'home' })
  })

  it('sameView는 chat의 analysisId와 q까지 비교한다', () => {
    expect(sameView({ name: 'chat', analysisId: '1', q: 'a' }, { name: 'chat', analysisId: '1', q: 'a' })).toBe(true)
    expect(sameView({ name: 'chat', analysisId: '1', q: 'a' }, { name: 'chat', analysisId: '1', q: 'b' })).toBe(false)
    expect(sameView({ name: 'chat', analysisId: '1' }, { name: 'chat', analysisId: '2' })).toBe(false)
  })
})
