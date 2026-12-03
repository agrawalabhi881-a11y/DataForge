import { useState } from 'react'
import { ChevronDown, ChevronUp } from 'lucide-react'
import PageHeader from '../components/common/PageHeader'

type Field = { name: string; type: string; meaning: string; range: string }
type DomainInfo = { title: string; key: string; description: string; labels: { value: string; meaning: string }[]; fields: Field[] }

const domains: DomainInfo[] = [
  {
    title: 'Phishing URLs', key: 'phishing_urls', description: 'URL and domain characteristics used to distinguish benign browsing from suspicious or malicious links.',
    labels: [
      { value: 'benign', meaning: 'Ordinary, non-deceptive URL or navigation.' },
      { value: 'suspicious', meaning: 'URL has unusual or potentially deceptive characteristics that merit review.' },
      { value: 'malicious', meaning: 'URL represents a simulated phishing or credential-harvesting threat.' },
    ],
    fields: [
      { name: 'record_id', type: 'string', meaning: 'Unique identifier for the URL record.', range: 'Required; non-empty.' },
      { name: 'url', type: 'string', meaning: 'Full URL being classified.', range: 'Required; non-empty.' },
      { name: 'domain', type: 'string | null', meaning: 'Host/domain extracted from the URL.', range: 'Optional; valid host text when present.' },
      { name: 'url_length', type: 'integer | null', meaning: 'Number of characters in the URL.', range: '≥ 0.' },
      { name: 'domain_length', type: 'integer | null', meaning: 'Number of characters in the domain.', range: '≥ 0.' },
      { name: 'subdomain_count', type: 'integer | null', meaning: 'Number of subdomain levels.', range: '≥ 0.' },
      { name: 'path_depth', type: 'integer | null', meaning: 'Number of path segments.', range: '≥ 0.' },
      { name: 'https', type: 'boolean | null', meaning: 'Whether the URL uses HTTPS.', range: 'true / false.' },
      { name: 'has_ip_address', type: 'boolean | null', meaning: 'Whether the URL host is an IP address.', range: 'true / false.' },
      { name: 'dot_count', type: 'integer | null', meaning: 'Number of literal dot characters in the URL.', range: '≥ 0.' },
      { name: 'entropy', type: 'number | null', meaning: 'Entropy measure for URL character distribution.', range: '≥ 0.' },
    ],
  },
  {
    title: 'Attack Logs', key: 'attack_logs', description: 'Security event records used to analyze activity, attack progression, and network behavior.',
    labels: [
      { value: 'normal', meaning: 'Expected or routine system activity.' },
      { value: 'suspicious', meaning: 'Unusual activity that may indicate probing or policy violations.' },
      { value: 'malicious', meaning: 'Activity associated with an attack or harmful action.' },
    ],
    fields: [
      { name: 'event_id', type: 'string', meaning: 'Unique identifier for the event.', range: 'Required; non-empty.' },
      { name: 'timestamp', type: 'datetime | null', meaning: 'Time the event occurred.', range: 'Optional; ISO 8601-compatible datetime.' },
      { name: 'source_ip', type: 'string | null', meaning: 'Origin IP address.', range: 'Optional; IPv4 or IPv6 text.' },
      { name: 'destination_ip', type: 'string | null', meaning: 'Destination IP address.', range: 'Optional; IPv4 or IPv6 text.' },
      { name: 'source_port', type: 'integer | null', meaning: 'Origin network port.', range: '0–65535.' },
      { name: 'destination_port', type: 'integer | null', meaning: 'Destination network port.', range: '0–65535.' },
      { name: 'protocol', type: 'string | null', meaning: 'Network transport or application protocol.', range: 'Optional; e.g. TCP, UDP, HTTP.' },
      { name: 'event_type', type: 'string | null', meaning: 'Normalized event name.', range: 'Optional; source-specific vocabulary.' },
      { name: 'attack_stage', type: 'string | null', meaning: 'Stage of an attack lifecycle, when known.', range: 'Optional; source-specific vocabulary.' },
      { name: 'session_id / campaign_id', type: 'string | null', meaning: 'Identifiers linking related events.', range: 'Optional text identifiers.' },
    ],
  },
  {
    title: 'Vulnerable Code', key: 'vulnerable_code', description: 'Code samples used to study insecure implementation patterns and their safer counterparts.',
    labels: [
      { value: 'vulnerable', meaning: 'Code contains an identified security weakness or unsafe pattern.' },
      { value: 'secure', meaning: 'Code demonstrates a safer implementation or mitigation.' },
    ],
    fields: [
      { name: 'code_id', type: 'string', meaning: 'Unique identifier for the code sample.', range: 'Required; non-empty.' },
      { name: 'code_snippet', type: 'string', meaning: 'Source code sample.', range: 'Required; non-empty.' },
      { name: 'programming_language', type: 'string | null', meaning: 'Language used by the snippet.', range: 'Optional; e.g. Python, Java, JavaScript.' },
      { name: 'vulnerability_type', type: 'string | null', meaning: 'Weakness category demonstrated.', range: 'Optional; e.g. sql_injection, unsafe_input_handling.' },
      { name: 'cwe_id', type: 'string | null', meaning: 'Common Weakness Enumeration identifier.', range: 'Optional; commonly CWE-NNN format.' },
      { name: 'vulnerable_lines', type: 'integer[] | null', meaning: 'Line numbers associated with the weakness.', range: 'Optional list of integer line numbers.' },
    ],
  },
  {
    title: 'User Behavior', key: 'user_behavior', description: 'User activity events used to model normal workflows and detect anomalous or risky behavior.',
    labels: [
      { value: 'normal', meaning: 'Expected user activity consistent with ordinary workflows.' },
      { value: 'suspicious', meaning: 'Unusual activity that may warrant investigation.' },
      { value: 'malicious', meaning: 'Activity representing an unauthorized or harmful action.' },
    ],
    fields: [
      { name: 'event_id', type: 'string', meaning: 'Unique identifier for the activity event.', range: 'Required; non-empty.' },
      { name: 'user_id', type: 'string | null', meaning: 'Pseudonymous user identifier.', range: 'Optional text identifier.' },
      { name: 'timestamp', type: 'datetime | null', meaning: 'Time the activity occurred.', range: 'Optional; ISO 8601-compatible datetime.' },
      { name: 'session_id', type: 'string | null', meaning: 'Identifier for the user session.', range: 'Optional text identifier.' },
      { name: 'activity_type', type: 'string | null', meaning: 'Action performed by the user.', range: 'Optional; source-specific vocabulary.' },
      { name: 'device', type: 'string | null', meaning: 'Device or client context.', range: 'Optional text, e.g. desktop or mobile.' },
      { name: 'resource', type: 'string | null', meaning: 'Page, endpoint, or resource accessed.', range: 'Optional text or resource path.' },
      { name: 'duration', type: 'number | null', meaning: 'Duration of the activity or session.', range: '≥ 0; unit depends on source schema.' },
      { name: 'anomaly_score', type: 'number | null', meaning: 'Normalized anomaly score.', range: '0–1 inclusive.' },
    ],
  },
]

function FieldTable({ fields }: { fields: Field[] }) {
  return <div className="overflow-x-auto"><table className="w-full min-w-[680px] text-left text-sm">
    <thead className="border-b border-line bg-canvas text-xs uppercase tracking-wide text-muted"><tr><th className="px-3 py-3">Field</th><th className="px-3 py-3">Type</th><th className="px-3 py-3">Meaning</th><th className="px-3 py-3">Permissible range / format</th></tr></thead>
    <tbody className="divide-y divide-line">{fields.map(field=><tr key={field.name}><td className="px-3 py-3 font-mono text-xs">{field.name}</td><td className="px-3 py-3 text-xs">{field.type}</td><td className="px-3 py-3 text-muted">{field.meaning}</td><td className="px-3 py-3 text-muted">{field.range}</td></tr>)}</tbody>
  </table></div>
}

export default function DataDictionary() {
  const [open, setOpen] = useState('phishing_urls')
  return <>
    <PageHeader title="Data Dictionary" description="Understand the canonical fields, data types, permissible values, and labels used across DataForge's four domains." />
    <section className="mb-5 rounded-md border border-line bg-surface p-5">
      <h2 className="font-semibold">Fields shared across all domains</h2>
      <p className="mt-1 text-sm text-muted">These fields are part of every canonical record. Domain-specific identifiers and attributes are listed below.</p>
      <div className="mt-4 grid gap-3 md:grid-cols-3">
        <div className="rounded border border-line bg-canvas p-3"><div className="font-mono text-sm">source_type</div><div className="mt-1 text-xs text-muted">string enum · real, synthetic, unknown</div><p className="mt-2 text-sm">Indicates whether the record originated from a real source, was generated synthetically, or has unknown origin.</p></div>
        <div className="rounded border border-line bg-canvas p-3"><div className="font-mono text-sm">source_id</div><div className="mt-1 text-xs text-muted">string | null</div><p className="mt-2 text-sm">Optional identifier of the source dataset or source record.</p></div>
        <div className="rounded border border-line bg-canvas p-3"><div className="font-mono text-sm">label</div><div className="mt-1 text-xs text-muted">string | null</div><p className="mt-2 text-sm">Domain-specific class assigned to the record. Its permitted vocabulary depends on the selected domain and source.</p></div>
      </div>
      <p className="mt-3 text-xs text-muted">Every domain also has a required record identifier, but its field name differs: record_id (Phishing), event_id (Attack Logs and User Behavior), and code_id (Vulnerable Code).</p>
    </section>
    <div className="space-y-3">{domains.map(domain=><section key={domain.key} className="overflow-hidden rounded-md border border-line bg-surface">
      <button type="button" onClick={()=>setOpen(open===domain.key?'':domain.key)} aria-expanded={open===domain.key} className="flex w-full items-center justify-between gap-3 p-4 text-left">
        <div><h2 className="font-semibold">{domain.title}</h2><p className="mt-1 text-sm text-muted">{domain.description}</p></div>{open===domain.key?<ChevronUp className="size-4 shrink-0"/>:<ChevronDown className="size-4 shrink-0"/>}
      </button>
      {open===domain.key && <div className="border-t border-line p-4">
        <h3 className="text-sm font-semibold">Labels and what they represent</h3>
        <div className="mt-3 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">{domain.labels.map(label=><div key={label.value} className="rounded border border-line bg-canvas p-3"><div className="font-mono text-sm">{label.value}</div><p className="mt-1 text-sm text-muted">{label.meaning}</p></div>)}</div>
        <h3 className="mb-2 mt-5 text-sm font-semibold">Fields, types, and permissible ranges</h3><FieldTable fields={domain.fields}/>
      </div>}
    </section>)}</div>
    <p className="mt-4 text-xs text-muted">Schema note: nullable fields may be absent or null when a source does not provide them. The canonical models permit additional source-specific fields. Label descriptions document DataForge's built-in generator vocabulary; imported datasets may use other labels. Numeric bounds reflect the canonical Pydantic constraints, not guarantees about every external dataset.</p>
  </>
}
