import { expect, type Page } from '@playwright/test';

export class BoutiquePage {
  constructor(private readonly page: Page) {}

  async openHome(): Promise<void> {
    await this.page.goto('/');
  }

  async openProduct(productId: string): Promise<string> {
    const productLink = this.page.locator(
      `.hot-product-card a[href$="/product/${productId}"]`,
    );
    await expect(productLink).toBeVisible();
    await productLink.click();

    const productHeading = this.page.getByRole('heading', { level: 2 });
    await expect(productHeading).toBeVisible();
    const productName = (await productHeading.innerText()).trim();

    return productName;
  }

  async addProductToCart(quantity: string): Promise<void> {
    await this.page.locator('#quantity').selectOption(quantity);
    await this.page.getByRole('button', { name: 'Add To Cart' }).click();
    await expect(this.page).toHaveURL(/\/cart\/?$/);
  }

  async placeOrder(): Promise<void> {
    await this.page.getByRole('button', { name: 'Place Order' }).click();
    await expect(
      this.page.getByRole('heading', { name: 'Your order is complete!' }),
    ).toBeVisible();
  }
}
