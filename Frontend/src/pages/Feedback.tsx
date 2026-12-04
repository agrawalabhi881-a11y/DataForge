import { ExternalLink, MessageSquare } from 'lucide-react'
import PageHeader from '../components/common/PageHeader'

const FEEDBACK_FORM_URL = 'https://docs.google.com/forms/d/e/1FAIpQLSf47GTVNt98zaB6_qD5PeWjIhopeOakhqQdAHK4Ljj2Eq25EA/viewform'

export default function Feedback() {
  return <>
    <PageHeader
      title="Give Feedback"
      description="Help us improve DataForge by sharing your experience, reporting issues, or suggesting new features."
    />
    <div className="max-w-2xl rounded-md border border-line bg-surface p-6">
      <div className="flex items-start gap-3">
        <div className="grid size-10 shrink-0 place-items-center rounded-md bg-canvas">
          <MessageSquare className="size-5 text-muted" />
        </div>
        <div>
          <h2 className="text-base font-semibold">Share your feedback</h2>
          <p className="mt-1 text-sm text-muted">
            Your feedback helps us improve dataset collection, processing, quality assessment,
            and synthetic data generation. The form is hosted securely by Google Forms.
          </p>
        </div>
      </div>
      <a
        href={FEEDBACK_FORM_URL}
        target="_blank"
        rel="noopener noreferrer"
        className="mt-6 inline-flex h-10 items-center gap-2 rounded bg-ink px-4 text-sm font-medium text-white transition-opacity hover:opacity-90"
      >
        Open feedback form
        <ExternalLink className="size-4" />
      </a>
      <p className="mt-3 text-xs text-muted">
        The form opens in a new tab. Do not include passwords, API keys, or other confidential information.
      </p>
    </div>
  </>
}
