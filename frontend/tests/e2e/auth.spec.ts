import { test, expect } from '@playwright/test'

const TEST_EMAIL    = 'playwright_test@example.com'
const TEST_PASSWORD = 'testpass123'

test.describe('Авторизація', () => {

  test('відображення сторінки авторизації', async ({ page }) => {
    await page.goto('/')
    await expect(page.locator('text=Teachinator')).toBeVisible()
    await expect(page.locator('text=Вхід')).toBeVisible()
    await expect(page.locator('text=Реєстрація')).toBeVisible()
  })

  test('перемикання між вкладками Вхід / Реєстрація', async ({ page }) => {
    await page.goto('/')
    
    await expect(page.locator('input[autocomplete="username"]')).not.toBeVisible()

    await page.click('button:has-text("Реєстрація")')
    await expect(page.locator('input[autocomplete="username"]')).toBeVisible()

    await page.click('button:has-text("Вхід")')
    await expect(page.locator('input[autocomplete="username"]')).not.toBeVisible()
  })

  test('кнопка "Увійти" заблокована при порожніх полях', async ({ page }) => {
    await page.goto('/')
    const btn = page.locator('button[type="submit"]')
    await expect(btn).toBeDisabled()
  })

  test('відображення помилки при невірних даних', async ({ page }) => {
    await page.goto('/')
    await page.fill('input[type="email"]', 'wrong@example.com')
    await page.fill('input[type="password"]', 'wrongpassword')
    await page.click('button[type="submit"]')
    
    await expect(page.locator('.error-msg')).toBeVisible({ timeout: 10_000 })
  })

  test('перемикач видимості пароля', async ({ page }) => {
    await page.goto('/')
    const passInput = page.locator('input[type="password"]')
    await expect(passInput).toBeVisible()

    await page.click('button[title], button:has-text("👁️")')
    await expect(page.locator('input[type="text"][autocomplete="current-password"]')).toBeVisible()
  })

  test('наявність кнопки Google OAuth', async ({ page }) => {
    await page.goto('/')
    await expect(page.locator('a[href="/api/auth/google"]')).toBeVisible()
    await expect(page.locator('text=Продовжити через Google')).toBeVisible()
  })

})
