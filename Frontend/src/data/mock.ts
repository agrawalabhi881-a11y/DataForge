// DEMONSTRATION DATA ONLY. Not backend results. Replace via services/ when the API is connected.
import type { DashboardData } from '../types'
export const mockDashboard: DashboardData = {
  stats: { totalDatasets: 38, activeJobs: 3, processedDatasets: 27, syntheticRecords: 412000 },
  activity: [
    { id: '1', message: 'Quality assessment finished for "PhishTank URL Corpus"', time: '12 min ago', status: 'completed' },
    { id: '2', message: 'Synthetic generation running for "Kill-chain Auth Logs"', time: '34 min ago', status: 'running' },
    { id: '3', message: 'Acquisition failed: source returned HTTP 403', time: '1 h ago', status: 'failed' },
    { id: '4', message: 'Discovery queued for "CWE-79 Vulnerable Snippets"', time: '2 h ago', status: 'pending' },
  ],
  byDomain: [
    { domain: 'Phishing URLs', count: 12 }, { domain: 'Attack Logs', count: 9 },
    { domain: 'Vulnerable Code', count: 10 }, { domain: 'User Behavior', count: 7 },
  ],
  realVsSynthetic: [{ name: 'Real', value: 68 }, { name: 'Synthetic', value: 32 }],
  history: [
    { day: 'Mon', completed: 6, failed: 1 }, { day: 'Tue', completed: 8, failed: 0 },
    { day: 'Wed', completed: 5, failed: 2 }, { day: 'Thu', completed: 9, failed: 1 },
    { day: 'Fri', completed: 7, failed: 0 }, { day: 'Sat', completed: 3, failed: 0 }, { day: 'Sun', completed: 4, failed: 1 },
  ],
  projects: [
    { id: 'p1', name: 'Phishing Detector v2', domain: 'Phishing URLs', datasets: 5, status: 'running' },
    { id: 'p2', name: 'Lateral Movement Corpus', domain: 'Attack Logs', datasets: 4, status: 'completed' },
    { id: 'p3', name: 'SAST Training Set', domain: 'Vulnerable Code', datasets: 6, status: 'pending' },
  ],
}
