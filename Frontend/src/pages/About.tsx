import { ArrowRight, Database, GitBranch, ShieldCheck, Sparkles } from 'lucide-react'
import { Link } from 'react-router-dom'
import PageHeader from '../components/common/PageHeader'

const capabilities = [
  { icon: Sparkles, title: 'Understand requirements', text: 'Turn a natural-language dataset request into a structured set of fields, labels, and constraints.' },
  { icon: Database, title: 'Discover and prepare data', text: 'Find candidate sources, acquire available records, and normalize data before it is combined.' },
  { icon: GitBranch, title: 'Fill data gaps', text: 'Choose real-only, synthetic-only, mixed, or adaptive generation strategies for a request.' },
  { icon: ShieldCheck, title: 'Validate and track lineage', text: 'Assess dataset quality and retain source information so real and synthetic records can be distinguished.' },
]

export default function About() {
  return <>
    <PageHeader title="About DataForge" description="An AI-assisted platform for collecting, preparing, and generating structured datasets." />
    <section className="rounded-md border border-line bg-surface p-6 sm:p-8">
      <div className="max-w-3xl"><div className="mb-3 inline-flex items-center gap-2 rounded bg-emerald/10 px-2.5 py-1 text-xs font-medium text-emerald"><Database className="size-3.5"/> DATA ENGINEERING WORKSPACE</div>
        <h2 className="text-2xl font-semibold tracking-tight">From a dataset idea to data you can inspect and use.</h2>
        <p className="mt-3 text-sm leading-6 text-muted">DataForge helps teams translate plain-language requirements into structured datasets. It combines requirement parsing, source discovery, data acquisition and processing, synthetic generation, quality validation, provenance tracking, and export workflows in one workspace.</p>
      </div>
      <div className="mt-8 grid gap-4 sm:grid-cols-2">{capabilities.map(({icon:Icon,title,text})=><article key={title} className="rounded-md border border-line bg-canvas p-4"><Icon className="size-5 text-emerald"/><h3 className="mt-3 font-medium">{title}</h3><p className="mt-1 text-sm leading-5 text-muted">{text}</p></article>)}</div>
    </section>
    <section className="mt-5 rounded-md border border-line bg-surface p-5">
      <h2 className="font-semibold">Supported data domains</h2>
      <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">{[
        ['Phishing URLs','URL and domain indicators for benign, suspicious, and malicious links.'],
        ['Attack Logs','Security events, network context, and attack activity.'],
        ['Vulnerable Code','Secure and vulnerable code examples with weakness metadata.'],
        ['User Behavior','User activity events and anomaly-related signals.'],
      ].map(([name,description])=><div key={name} className="rounded border border-line bg-canvas p-3"><h3 className="text-sm font-medium">{name}</h3><p className="mt-1 text-xs leading-5 text-muted">{description}</p></div>)}</div>
      <Link to="/data-dictionary" className="mt-4 inline-flex items-center gap-2 text-sm font-medium text-emerald hover:underline">Explore the data dictionary <ArrowRight className="size-4"/></Link>
    </section>
    <p className="mt-5 text-xs text-muted">DataForge is designed to make dataset construction more transparent: requirements are explicit, quality is inspectable, and record provenance remains visible. Actual source availability and generation outcomes depend on configured providers and data sources.</p>
  </>
}
