import PageHeader from '../components/common/PageHeader'
import EmptyState from '../components/common/EmptyState'
export default function ComingSoon({ title, phase }: { title: string; phase: number }) {
  return <><PageHeader title={title} /><EmptyState title={`${title} is scheduled for Phase ${phase}`} body="Navigation is wired; this screen has not been built yet." /></>
}
