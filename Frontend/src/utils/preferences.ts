export type DefaultStrategy = 'adaptive' | 'real_only' | 'synthetic_only' | 'real_plus_synthetic'
export type DefaultFormat = 'csv' | 'json' | 'jsonl' | 'parquet' | 'xlsx'

export interface WorkspacePreferences {
  defaultStrategy: DefaultStrategy
  defaultFormat: DefaultFormat
  confirmBeforeRun: boolean
}

const STORAGE_KEY = 'dataforge.workspace-preferences'
const DEFAULTS: WorkspacePreferences = {
  defaultStrategy: 'adaptive',
  defaultFormat: 'csv',
  confirmBeforeRun: true,
}

export function getWorkspacePreferences(): WorkspacePreferences {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) return DEFAULTS
    const value = JSON.parse(raw) as Partial<WorkspacePreferences>
    return {
      defaultStrategy: ['adaptive', 'real_only', 'synthetic_only', 'real_plus_synthetic'].includes(value.defaultStrategy ?? '') ? value.defaultStrategy! : DEFAULTS.defaultStrategy,
      defaultFormat: ['csv', 'json', 'jsonl', 'parquet', 'xlsx'].includes(value.defaultFormat ?? '') ? value.defaultFormat! : DEFAULTS.defaultFormat,
      confirmBeforeRun: typeof value.confirmBeforeRun === 'boolean' ? value.confirmBeforeRun : DEFAULTS.confirmBeforeRun,
    }
  } catch {
    return DEFAULTS
  }
}

export function saveWorkspacePreferences(preferences: WorkspacePreferences): void {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(preferences))
}
