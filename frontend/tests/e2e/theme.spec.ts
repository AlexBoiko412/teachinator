import { test, expect } from '@playwright/test'

test.describe('Тема інтерфейсу (темна/світла)', () => {

  test('збереження теми через localStorage між сесіями', async ({ page }) => {
    await page.goto('/')

    const toggleBtn = page.locator('button[title]').last()
    await toggleBtn.click()
    await page.waitForTimeout(200)

    const themeAfterToggle = await page.locator('html').getAttribute('data-theme')
    const storedAfterToggle = await page.evaluate(() => localStorage.getItem('teachinator-theme'))
    expect(storedAfterToggle).toBe(themeAfterToggle)

    await page.reload()
    await page.waitForTimeout(300)

    const themeAfterReload = await page.locator('html').getAttribute('data-theme')
    expect(themeAfterReload).toBe(themeAfterToggle)

    await toggleBtn.click()
    await page.waitForTimeout(200)
    const themeAfterSecondToggle = await page.locator('html').getAttribute('data-theme')
    expect(themeAfterSecondToggle).not.toBe(themeAfterToggle)

    await page.reload()
    await page.waitForTimeout(300)
    expect(await page.locator('html').getAttribute('data-theme')).toBe(themeAfterSecondToggle)
  })

  test('кнопка перемикання теми присутня та працює', async ({ page }) => {
    await page.goto('/')

    await page.evaluate(() => {
      localStorage.setItem('teachinator-theme', 'dark')
      document.documentElement.setAttribute('data-theme', 'dark')
    })
    await page.reload()

    const toggleBtn = page.locator('button[title]').last()
    await expect(toggleBtn).toBeVisible()

    const themeBefore = await page.locator('html').getAttribute('data-theme')

    await toggleBtn.click()
    await page.waitForTimeout(200)

    const themeAfter = await page.locator('html').getAttribute('data-theme')
    expect(themeAfter).not.toBe(themeBefore)

    const stored = await page.evaluate(() => localStorage.getItem('teachinator-theme'))
    expect(stored).toBe(themeAfter)
  })

  test('тема зберігається в localStorage одразу після перемикання', async ({ page }) => {
    await page.goto('/')
    const toggleBtn = page.locator('button[title]').last()
    await toggleBtn.click()
    await page.waitForTimeout(100)

    const stored = await page.evaluate(() => localStorage.getItem('teachinator-theme'))
    expect(['dark', 'light']).toContain(stored)
  })

})
