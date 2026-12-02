export type View =
  | { name: 'home' }
  | { name: 'chat'; analysisId?: string; q?: string }
  | { name: 'provision'; id: string }
  | { name: 'newDocument' }
  | { name: 'document'; id: string }
  | { name: 'myDocuments' }

export function sameView(a: View, b: View): boolean {
  if (a.name !== b.name) return false
  if (a.name === 'chat' && b.name === 'chat') return a.analysisId === b.analysisId && a.q === b.q
  if (a.name === 'provision' && b.name === 'provision') return a.id === b.id
  if (a.name === 'document' && b.name === 'document') return a.id === b.id
  return true
}

export function viewToHash(view: View): string {
  switch (view.name) {
    case 'home':
      return '#/'
    case 'chat':
      return view.analysisId ? `#/chat?analysisId=${encodeURIComponent(view.analysisId)}` : '#/chat'
    case 'provision':
      return `#/provision/${encodeURIComponent(view.id)}`
    case 'newDocument':
      return '#/documents/new'
    case 'document':
      return `#/documents/${encodeURIComponent(view.id)}`
    case 'myDocuments':
      return '#/documents'
  }
}

export function hashToView(raw: string): View {
  const cleaned = raw.replace(/^#/, '')
  const [pathPart, queryPart = ''] = cleaned.split('?', 2)
  const path = pathPart.startsWith('/') ? pathPart : `/${pathPart}`
  if (path === '/chat') {
    const params = new URLSearchParams(queryPart)
    const analysisId = params.get('analysisId') || undefined
    return analysisId ? { name: 'chat', analysisId } : { name: 'chat' }
  }
  if (path.startsWith('/provision/')) {
    try {
      const id = decodeURIComponent(path.slice('/provision/'.length))
      if (id) return { name: 'provision', id }
    } catch {
      return { name: 'home' }
    }
  }
  if (path === '/documents/new') return { name: 'newDocument' }
  if (path === '/documents') return { name: 'myDocuments' }
  if (path.startsWith('/documents/')) {
    try {
      const id = decodeURIComponent(path.slice('/documents/'.length))
      if (id) return { name: 'document', id }
    } catch {
      return { name: 'home' }
    }
  }
  return { name: 'home' }
}
