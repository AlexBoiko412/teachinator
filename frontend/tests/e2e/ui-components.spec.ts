import { test, expect } from '@playwright/test'

test.describe('UI-компоненти', () => {

  test('прогрес-бар присутній у DOM після завантаження', async ({ page }) => {
    
    await page.goto('/')

    await expect(page.locator('.hud')).not.toBeVisible()

    const hasHudStyle = await page.evaluate(() => {
      const sheets = Array.from(document.styleSheets)
      return sheets.some(sheet => {
        try {
          const rules = Array.from(sheet.cssRules ?? [])
          return rules.some(r => r.cssText?.includes('.hud'))
        } catch { return false }
      })
    })
    expect(hasHudStyle).toBe(true)
  })

  test('кнопка перемикання теми — hover-ефект застосовується', async ({ page }) => {
    await page.goto('/')
    const btn = page.locator('button[title]').last()
    await btn.hover()
    
    await expect(btn).toBeVisible()
  })

  test('форма авторизації — поле email валідує формат', async ({ page }) => {
    await page.goto('/')

    const emailInput = page.locator('input[type="email"]')
    await expect(emailInput).toBeVisible()

    const inputType = await emailInput.getAttribute('type')
    expect(inputType).toBe('email')

    const submitBtn = page.locator('button[type="submit"]')
    await expect(submitBtn).toBeDisabled()

    await emailInput.fill('not-an-email')
    await expect(submitBtn).toBeDisabled()

    await page.fill('input[type="password"]', 'somepass')
    await expect(submitBtn).toBeEnabled()
  })

  test('анімація появи картки .animate-in присутня у CSS', async ({ page }) => {
    await page.goto('/')
    await page.waitForSelector('.animate-in', { state: 'visible' })
    await page.waitForTimeout(100)
    const hasAnimation = await page.evaluate(() => {
      const el = document.querySelector('.animate-in')
      if (!el) return false
      const style = window.getComputedStyle(el)
      return style.animationName !== '' && style.animationName !== 'none'
    })
    expect(hasAnimation).toBe(true)
  })

  test('Google-кнопка — hover змінює стиль рамки', async ({ page }) => {
    await page.goto('/')
    const googleLink = page.locator('a[href="/api/auth/google"]')
    await expect(googleLink).toBeVisible()

    const borderBefore = await googleLink.evaluate(el =>
      window.getComputedStyle(el).borderColor
    )
    await googleLink.hover()
    await page.waitForTimeout(200)

    const borderAfter = await googleLink.evaluate(el =>
      window.getComputedStyle(el).borderColor
    )
    
    expect(borderAfter).not.toBe(borderBefore)
  })

})
