import { expect, test } from '@playwright/test'

// Requires backend running on :8000 with AUTH_MODE=dev and AI_PROVIDER=mock.
test.beforeEach(async ({ page }) => {
  await page.goto('/login')
  await page.getByPlaceholder('rep@company.com').fill('e2e@coldcall.dev')
  await page.getByRole('button', { name: 'Sign in' }).click()
  await expect(page).toHaveURL('/')
})

test('login → add prospect → appears in list', async ({ page }) => {
  await page.goto('/prospects')
  await page.getByRole('button', { name: '+ Add prospect' }).click()
  await page.getByRole('textbox', { name: 'Name', exact: true }).fill('E2E Prospect')
  await page.getByRole('textbox', { name: 'Company', exact: true }).fill('E2E Corp')
  await page.getByRole('button', { name: 'Create' }).click()
  await expect(page.getByText('E2E Prospect')).toBeVisible()
})

test('live call: manual transcript produces AI insight', async ({ page }) => {
  // ensure a prospect exists
  await page.goto('/prospects')
  await page.getByRole('button', { name: '+ Add prospect' }).click()
  await page.getByRole('textbox', { name: 'Name', exact: true }).fill('Call Target')
  await page.getByRole('textbox', { name: 'Company', exact: true }).fill('Target Inc')
  await page.getByRole('button', { name: 'Create' }).click()
  await expect(page.getByText('Call Target')).toBeVisible()

  await page.getByRole('link', { name: 'Call' }).first().click()
  await page.getByRole('button', { name: 'Start call' }).click()

  // manual transcript entry — prospect raises a price objection
  await page.getByLabel('Manual transcript entry')
    .fill('Your price is too high, we already have a competitor')
  await page.getByRole('button', { name: 'Add' }).click()

  // insight card should populate (debounced ~1.2s + mock latency)
  await expect(page.getByText('Live Insight')).toBeVisible({ timeout: 15_000 })
  await expect(page.getByText('competitor').first()).toBeVisible({ timeout: 15_000 })

  await page.getByRole('button', { name: 'End call' }).click()
  await expect(page).toHaveURL(/\/calls\//)
})
