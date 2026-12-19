export interface Prospect {
  id: string
  name: string
  company: string
  role: string
  phone: string
  email: string
  notes: string
  status: 'new' | 'contacted' | 'follow-up' | 'closed'
  created_at: string
  updated_at: string
}

export interface Call {
  id: string
  prospect_id: string
  prospect?: Prospect
  status: 'active' | 'ended'
  started_at: string
  ended_at: string | null
  outcome: string | null
  duration_seconds: number
}

export interface TranscriptSegment {
  id: string
  call_id: string
  seq: number
  speaker: 'rep' | 'prospect'
  text: string
  created_at: string
}

export interface Insight {
  id?: string | null
  objection: string | null
  suggested_responses: string[]
  talking_point: string
  sentiment: 'positive' | 'neutral' | 'negative'
  confidence: number
  latency_ms: number
  tokens: number
}

export interface CallSummary {
  id?: string | null
  call_id: string
  summary: string
  key_objections: string[]
  outcome: string
  next_steps: string[]
  follow_up_email: string
  editable: boolean
  created_at?: string | null
  updated_at?: string | null
}

export interface Playbook {
  id: string
  name: string
  kind: 'pitch' | 'objection'
  content: string
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface Page<T> {
  items: T[]
  total: number
  page: number
  page_size: number
}

export interface Overview {
  total_calls: number
  total_prospects: number
  calls_this_week: number
  avg_sentiment: number
  sentiment_distribution: Record<string, number>
  objections_by_type: Record<string, number>
  calls_per_day: { date: string; count: number }[]
  conversion_rate: number
}
