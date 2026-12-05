const assert = require("node:assert/strict");
const { after, before, test } = require("node:test");
const grpc = require("@grpc/grpc-js");
const { createServer, hipstershop } = require("./server");

const server = createServer();
const clients = [];
let address;

before(async () => {
  const port = await new Promise((resolve, reject) => {
    server.bindAsync("127.0.0.1:0", grpc.ServerCredentials.createInsecure(), (error, boundPort) => {
      if (error) {
        reject(error);
        return;
      }
      resolve(boundPort);
    });
  });
  address = `127.0.0.1:${port}`;
});

after(async () => {
  for (const client of clients) {
    client.close();
  }
  await new Promise((resolve) => server.tryShutdown(resolve));
});

function clientFor(Service) {
  const client = new Service(address, grpc.credentials.createInsecure());
  clients.push(client);
  return client;
}

function invoke(client, method, request = {}) {
  return new Promise((resolve, reject) => {
    client[method](request, (error, response) => {
      if (error) {
        reject(error);
        return;
      }
      resolve(response);
    });
  });
}

test("provides deterministic fixtures for Checkout collaborators", async () => {
  const cart = clientFor(hipstershop.CartService);
  const catalog = clientFor(hipstershop.ProductCatalogService);
  const currency = clientFor(hipstershop.CurrencyService);
  const shipping = clientFor(hipstershop.ShippingService);
  const email = clientFor(hipstershop.EmailService);

  const cartResult = await invoke(cart, "getCart", { user_id: "test-user" });
  assert.equal(cartResult.user_id, "test-user");
  assert.deepEqual(cartResult.items, [{ product_id: "delivery2-product", quantity: 2 }]);

  const product = await invoke(catalog, "getProduct", { id: "delivery2-product" });
  assert.equal(product.price_usd.currency_code, "USD");
  assert.equal(product.price_usd.units, "3");

  const converted = await invoke(currency, "convert", {
    from: { currency_code: "USD", units: "5", nanos: 0 },
    to_code: "USD",
  });
  assert.equal(converted.units, "5");

  const quote = await invoke(shipping, "getQuote");
  assert.equal(quote.cost_usd.units, "2");
  assert.equal((await invoke(shipping, "shipOrder")).tracking_id, "delivery2-tracking");
  assert.deepEqual(await invoke(email, "sendOrderConfirmation"), {});
});

test("does not register PaymentService as a stub", async () => {
  const payment = clientFor(hipstershop.PaymentService);

  await assert.rejects(
    invoke(payment, "charge"),
    (error) => error.code === grpc.status.UNIMPLEMENTED,
  );
});
