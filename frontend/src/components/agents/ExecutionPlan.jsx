import { useTranslations } from 'next-intl'
import { Badge } from '@/components/common'
import { ToolExecution } from './ToolExecution'

const readable = {
  analyze_website: 'stepWebsite',
  generate_article: 'stepWriting',
  generate_page_content: 'stepWriting',
  generate_content_outline: 'stepOutline',
  generate_internal_link_suggestions: 'stepReading',
  generate_seo_metadata: 'stepSeo',
  prepare_wordpress_edit: 'stepPreview',
  create_wordpress_post: 'stepDraft',
  create_wordpress_page: 'stepDraft',
  update_wordpress_post: 'stepEditing',
  update_wordpress_page: 'stepEditing',
  publish_content: 'stepPublishing',
  schedule_content: 'stepScheduling',
  upload_wordpress_media: 'stepUploading',
  trash_content: 'stepArchive',
}

export function executionLabel(tool, t) {
  return t(
    readable[tool] ||
      (tool?.startsWith('list_') || tool?.startsWith('get_') ? 'stepReading' : 'stepWorking'),
  )
}

export function ExecutionPlan({ plan, steps }) {
  const t = useTranslations('product')
  if (!plan.length) return null
  return (
    <details className="card">
      <summary>{t('executionSteps')}</summary>
      <ol className="steps">
        {plan.map((item, index) => {
          const step = steps.find((row) => row.position === index)
          const status = step?.state || 'pending'
          return (
            <li key={index}>
              <div className="split">
                <div className="actions">
                  <span className="step-marker" data-state={status} aria-hidden />
                  <strong>{executionLabel(item.tool, t)}</strong>
                </div>
                <Badge>{status}</Badge>
              </div>
              <details>
                <summary>{t('technicalDetails')}</summary>
                <p className="machine-text" dir="ltr">
                  {item.tool}
                </p>
                <ToolExecution step={step} plan={item} />
              </details>
            </li>
          )
        })}
      </ol>
    </details>
  )
}
