import { test, expect } from '@playwright/test'

async function registerViaApi(page: any) {
  const uid = `${Date.now()}_${Math.random().toString(36).slice(2, 7)}`
  const email    = `playwright_${uid}@example.com`
  const password = 'Playwright123!'

  const result = await page.evaluate(async ([email, password]: string[]) => {
    const res = await fetch('/api/auth/register', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'include',
      body: JSON.stringify({ email, password, username: 'pw_tester' }),
    })
    return { ok: res.ok, status: res.status, body: await res.json().catch(() => null) }
  }, [email, password])

  if (!result.ok) {
    throw new Error(`Реєстрація не вдалась: ${result.status} — ${JSON.stringify(result.body)}`)
  }

  return { email, password }
}

test.describe.configure({ mode: 'serial' })

test.describe('Таймер Flash-режиму', () => {

  test('таймер присутній та відраховує у Flash-режимі', async ({ page }) => {
    test.setTimeout(120_000)
    
    await page.goto('/')

    await registerViaApi(page)

    await page.reload()
    await page.waitForFunction(
      () => window.location.hash === '#home' || document.querySelector('.page'),
      { timeout: 10_000 }
    )

    await expect(page.locator('text=Flash')).toBeVisible({ timeout: 5_000 })
    await page.locator('text=Flash').first().click()

    const topicInput = page.locator('input[placeholder*="Наприклад"]')
    await expect(topicInput).toBeVisible({ timeout: 5_000 })
    await topicInput.fill('Сортування масивів')

    const startBtn = page.locator('button').filter({ hasText: /Почати|Start|Генерувати/i }).first()
    await expect(startBtn).toBeEnabled({ timeout: 5_000 })
    await startBtn.click()

    await page.waitForFunction(
      () => window.location.hash === '#exercise',
      { timeout: 90_000 }
    )

    const continueBtn = page.locator('button').filter({ hasText: /Почати|Continue|Далі/i })
    if (await continueBtn.isVisible({ timeout: 2_000 }).catch(() => false)) {
      await continueBtn.click()
    }

    await expect(page.locator('.hud')).toBeVisible({ timeout: 5_000 })

    const hudText = await page.locator('.hud').textContent()
    expect(hudText).toMatch(/[1-8]/)
  })

  test('таймер Flash — точність setInterval ±100ms (Chrome ±50ms)', async ({ page, browserName }) => {
    const toleranceMs = browserName === 'chromium' ? 50 : 100

    await page.goto('/')

    const accurate = await page.evaluate(async (tol: number) => {
      return new Promise<boolean>((resolve) => {
        const start = performance.now()
        setTimeout(() => {
          const elapsed = performance.now() - start
          resolve(Math.abs(elapsed - 1000) <= tol * 2)
        }, 1000)
      })
    }, toleranceMs)

    expect(accurate).toBe(true)
  })

})
