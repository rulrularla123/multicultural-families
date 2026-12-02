import { ArrowUpRight } from 'lucide-react'
import { useApp } from '../appState'
import type { Citation, SourceOut } from '../api/types'
import LegalTranslation from './LegalTranslation'

export default function CitationCard({
  citation,
  source,
  id,
}: {
  citation: Citation
  source?: SourceOut
  id?: string
}) {
  const { t, navigate } = useApp()
  return (
    <div id={id} className="citation-card">
      <div className="citation-card__head">
        <strong>[{citation.index}]</strong>
        {source && (
          <span className="citation-card__source">
            {source.title} · {source.path}
          </span>
        )}
        <span className={`badge ${citation.verified ? 'badge--general' : 'badge--caution'}`}>
          {citation.verified ? t('chat.citation.verified') : t('chat.citation.unverified')}
        </span>
        {citation.effective !== undefined && citation.effective !== null && (
          <span className={`badge ${citation.effective ? 'badge--general' : 'badge--caution'}`}>
            {citation.effective ? t('provision.current') : t('provision.notCurrent')}
          </span>
        )}
        {citation.version_warning && (
          <span className="badge badge--caution">{t(`version.${citation.version_warning}`)}</span>
        )}
      </div>
      <span className="citation-card__quote">{citation.quote_ko}</span>
      <LegalTranslation text={citation.quote_translation} status={citation.translation_status} />
      <div>
        <button
          className="citation-card__link"
          onClick={() => navigate({ name: 'provision', id: citation.provision_id })}
        >
          {t('chat.viewProvision')} <ArrowUpRight size={13} aria-hidden />
        </button>
      </div>
    </div>
  )
}
