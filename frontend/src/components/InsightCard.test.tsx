import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import { InsightCard } from './InsightCard'
import type { Insight } from '../lib/types'

const base: Insight = {
  objection: 'price',
  suggested_responses: ['Try this response', 'And this one'],
  talking_point: 'What is your budget?',
  sentiment: 'negative',
  confidence: 0.8,
  latency_ms: 120,
  tokens: 100,
}

describe('InsightCard', () => {
  it('shows empty state without insight', () => {
    render(<InsightCard insight={null} loading={false} />)
    expect(screen.getByText(/insights will appear/i)).toBeInTheDocument()
  })

  it('renders objection, responses, talking point, sentiment', () => {
    render(<InsightCard insight={base} loading={false} />)
    expect(screen.getByText('price')).toBeInTheDocument()
    expect(screen.getByText('negative')).toBeInTheDocument()
    expect(screen.getByText(/Try this response/)).toBeInTheDocument()
    expect(screen.getByText(/What is your budget/)).toBeInTheDocument()
  })
})
