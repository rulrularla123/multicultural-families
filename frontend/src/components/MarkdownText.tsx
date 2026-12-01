import type { ReactNode } from 'react'

type InlineToken =
  | { type: 'text'; value: string }
  | { type: 'bold'; value: string }
  | { type: 'cite'; index: number }

const INLINE_RE = /(\*\*[^*]+?\*\*|\[([1-9][0-9]*)\])/g

function parseInline(line: string): InlineToken[] {
  const tokens: InlineToken[] = []
  let last = 0
  let match: RegExpExecArray | null
  INLINE_RE.lastIndex = 0
  while ((match = INLINE_RE.exec(line)) !== null) {
    if (match.index > last) {
      tokens.push({ type: 'text', value: line.slice(last, match.index) })
    }
    const raw = match[0]
    if (raw.startsWith('**') && raw.endsWith('**')) {
      tokens.push({ type: 'bold', value: raw.slice(2, -2) })
    } else if (match[2]) {
      tokens.push({ type: 'cite', index: Number(match[2]) })
    }
    last = match.index + raw.length
  }
  if (last < line.length) {
    tokens.push({ type: 'text', value: line.slice(last) })
  }
  return tokens
}

function renderTextWithCites(
  text: string,
  keyPrefix: string,
  onCiteClick?: (n: number) => void,
): ReactNode[] {
  const nodes: ReactNode[] = []
  const re = /\[([1-9][0-9]*)\]/g
  let last = 0
  let m: RegExpExecArray | null
  while ((m = re.exec(text)) !== null) {
    if (m.index > last) nodes.push(text.slice(last, m.index))
    const idx = Number(m[1])
    nodes.push(
      onCiteClick ? (
        <button
          key={`${keyPrefix}-c-${m.index}`}
          type="button"
          className="citation-ref"
          onClick={() => onCiteClick(idx)}
        >
          [{idx}]
        </button>
      ) : (
        `[${idx}]`
      ),
    )
    last = m.index + m[0].length
  }
  if (last < text.length) nodes.push(text.slice(last))
  return nodes
}

function renderInline(line: string, onCiteClick?: (n: number) => void): ReactNode[] {
  return parseInline(line).map((tok, i) => {
    switch (tok.type) {
      case 'bold':
        return <strong key={i}>{renderTextWithCites(tok.value, `b${i}`, onCiteClick)}</strong>
      case 'cite':
        return renderTextWithCites(`[${tok.index}]`, `c${i}`, onCiteClick)
      default:
        return tok.value
    }
  })
}

function isBulletLine(line: string): boolean {
  return /^\s*[-*]\s+/.test(line)
}

function isOrderedLine(line: string): boolean {
  return /^\s*\d+\.\s+/.test(line)
}

/** XSS 방지를 위해 dangerouslySetInnerHTML 없이 React 요소로만 안전하게 마크다운을 렌더링한다. */
export default function MarkdownText({
  text,
  onCiteClick,
}: {
  text: string
  onCiteClick?: (index: number) => void
}) {
  const blocks = text.replace(/\r\n/g, '\n').split(/\n{2,}/)
  return (
    <div className="markdown-text">
      {blocks.map((block, bIdx) => {
        const lines = block.split('\n').filter((l) => l.trim().length > 0)
        if (lines.length === 0) return null

        if (lines.every(isBulletLine)) {
          return (
            <ul key={bIdx} className="markdown-list">
              {lines.map((line, lIdx) => (
                <li key={lIdx}>{renderInline(line.replace(/^\s*[-*]\s+/, ''), onCiteClick)}</li>
              ))}
            </ul>
          )
        }

        if (lines.every(isOrderedLine)) {
          return (
            <ol key={bIdx} className="markdown-list">
              {lines.map((line, lIdx) => (
                <li key={lIdx}>{renderInline(line.replace(/^\s*\d+\.\s+/, ''), onCiteClick)}</li>
              ))}
            </ol>
          )
        }

        return (
          <p key={bIdx} className="markdown-p">
            {lines.map((line, lIdx) => (
              <span key={lIdx}>
                {lIdx > 0 && <br />}
                {renderInline(line, onCiteClick)}
              </span>
            ))}
          </p>
        )
      })}
    </div>
  )
}
