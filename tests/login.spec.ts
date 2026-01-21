import { test } from '../hooks';

test('login test', async ({ page }) => {
  await page.goto('https://sauce-demo.myshopify.com/account/login');
 await page.waitForSelector('#customer_email', { state: 'visible', timeout: 5000 });
  await page.fill('#customer_email', 'kavita.chonkar@aaseya.com');
  await page.fill('#customer_password', 'Raumir@0801');
  await page.click('input[value="Sign In"]');
})