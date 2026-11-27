export default function EmptyState({ title, body }: { title: string; body: string }) {
  return <div className="rounded-md border border-dashed border-line py-20 text-center">
    <p className="font-medium">{title}</p><p className="mt-1 text-sm text-muted">{body}</p></div>
}
