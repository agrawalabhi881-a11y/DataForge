import { useState, type FormEvent } from 'react'
import { CheckCircle2, MessageSquare, Send } from 'lucide-react'
import PageHeader from '../components/common/PageHeader'
import { api } from '../api/client'
import { useAuth } from '../context/AuthContext'

type Category = 'bug' | 'feature_request' | 'general' | 'other'

const categories: { value: Category; label: string }[] = [
  { value: 'bug', label: 'Report a bug' },
  { value: 'feature_request', label: 'Suggest a feature' },
  { value: 'general', label: 'General feedback' },
  { value: 'other', label: 'Other' },
]

export default function Feedback() {
  const { user } = useAuth()
  const [category, setCategory] = useState<Category>('general')
  const [message, setMessage] = useState('')
  const [sending, setSending] = useState(false)
  const [sent, setSent] = useState(false)
  const [error, setError] = useState('')

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSending(true)
    setSent(false)
    setError('')
    try {
      await api.post('/feedback', { category, message: message.trim() })
      setSent(true)
      setMessage('')
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail
      setError(detail || 'Feedback could not be delivered. Please try again.')
    } finally {
      setSending(false)
    }
  }

  return <>
    <PageHeader title="Feedback" description="Share a bug report, feature idea, or general feedback directly with the DataForge team." />
    <div className="max-w-2xl">
      <form onSubmit={submit} className="space-y-5 rounded-md border border-line bg-surface p-5">
        <div className="flex items-center gap-3 rounded-md bg-canvas p-3">
          <MessageSquare className="size-5 shrink-0 text-muted" />
          <div className="min-w-0">
            <p className="text-sm font-medium">Sending as {user?.name || 'your account'}</p>
            <p className="truncate text-xs text-muted">{user?.email || 'Signed-in account email'}</p>
          </div>
        </div>

        <div>
          <label htmlFor="feedback-category" className="mb-2 block text-sm font-medium">Feedback type</label>
          <select id="feedback-category" value={category} onChange={event => setCategory(event.target.value as Category)} className="h-10 w-full rounded border border-line bg-canvas px-3 text-sm">
            {categories.map(item => <option key={item.value} value={item.value}>{item.label}</option>)}
          </select>
        </div>

        <div>
          <label htmlFor="feedback-message" className="mb-2 block text-sm font-medium">Your feedback</label>
          <textarea id="feedback-message" value={message} onChange={event => setMessage(event.target.value)} minLength={10} maxLength={5000} required rows={7} placeholder="Describe the issue, idea, or feedback…" className="w-full resize-y rounded border border-line bg-canvas px-3 py-2.5 text-sm outline-none focus:border-emerald" />
          <p className="mt-1 text-right text-xs text-muted">{message.length}/5000 characters (minimum 10)</p>
        </div>

        {error && <p role="alert" className="rounded border border-red-500/30 bg-red-500/5 p-3 text-sm text-red-600">{error}</p>}
        {sent && <p role="status" className="flex items-center gap-2 rounded border border-emerald/30 bg-emerald/5 p-3 text-sm text-emerald"><CheckCircle2 className="size-4" />Your feedback was delivered to the DataForge team.</p>}

        <button type="submit" disabled={sending || message.trim().length < 10} className="inline-flex h-10 items-center gap-2 rounded bg-ink px-4 text-sm font-medium text-white disabled:cursor-not-allowed disabled:opacity-50">
          <Send className="size-4" />{sending ? 'Sending…' : 'Send feedback'}
        </button>
      </form>
      <p className="mt-3 text-xs text-muted">Your signed-in account email is included automatically so the team can reply. Please do not include passwords, API keys, or other secrets.</p>
    </div>
  </>
}
