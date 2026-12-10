import { expect, test } from '@playwright/test';
import { BoutiquePage } from '../pages/boutique-page';

test('TC-SYS-01 completes the continuous shopping flow [FR-01..FR-05]', async ({ page }) => {
  const boutique = new BoutiquePage(page);

  await boutique.openHome();
  await expect(page.getByRole('heading', { name: 'Hot Products' })).toBeVisible();

  const productName = await boutique.openProduct('OLJCESPC7Z');
  expect(productName).toBe('Sunglasses');
  await boutique.addProductToCart('1');

  const cartItem = page.locator('.cart-summary-item-row');
  await expect(cartItem).toHaveCount(1);
  await expect(cartItem.first()).toContainText(productName);
  await expect(cartItem.first()).toContainText('SKU #OLJCESPC7Z');
  await expect(cartItem.first()).toContainText('Quantity: 1');
  await expect(page.locator('.cart-summary-shipping-row')).toBeVisible();
  await expect(page.locator('.cart-summary-total-row')).toBeVisible();
  const cartTotal = (await page.locator('.cart-summary-total-row .text-right').innerText()).trim();

  await boutique.placeOrder();
  const orderSummary = page.locator('.order-complete-section');
  for (const label of ['Confirmation #', 'Tracking #', 'Total Paid']) {
    const row = orderSummary.locator('.row').filter({ hasText: label });
    await expect(row.locator('.text-right')).not.toHaveText('');
  }

  const totalPaid = orderSummary.locator('.row').filter({ hasText: 'Total Paid' }).locator('.text-right');
  await expect(totalPaid).toHaveText(cartTotal);
});
