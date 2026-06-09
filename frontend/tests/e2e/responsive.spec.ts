import { test, expect } from '@playwright/test'

test.describe('Адаптивність (responsive layout)', () => {

  test('мінімальна ширина 360px — сторінка авторизації не ламається', async ({ page }) => {
    await page.setViewportSize({ width: 360, height: 800 })
    await page.goto('/')

    await expect(page.locator('text=Teachinator')).toBeVisible()
    await expect(page.locator('input[type="email"]')).toBeVisible()
    await expect(page.locator('input[type="password"]')).toBeVisible()
    await expect(page.locator('button[type="submit"]')).toBeVisible()

    const hasHorizontalScroll = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth
    )
    expect(hasHorizontalScroll).toBe(false)
  })

  test('ширина 768px (планшет) — відображення коректне', async ({ page }) => {
    await page.setViewportSize({ width: 768, height: 1024 })
    await page.goto('/')
    await expect(page.locator('text=Teachinator')).toBeVisible()

    const hasHorizontalScroll = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth
    )
    expect(hasHorizontalScroll).toBe(false)
  })

  test('ширина 1440px (десктоп) — відображення коректне', async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 })
    await page.goto('/')
    await expect(page.locator('text=Teachinator')).toBeVisible()

    const hasHorizontalScroll = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth
    )
    expect(hasHorizontalScroll).toBe(false)
  })

})
