const assert = require("node:assert/strict");
const fs = require("node:fs/promises");
const grpc = require("@grpc/grpc-js");
const protoLoader = require("@grpc/proto-loader");

const definition = protoLoader.loadSync("/app/proto/demo.proto", {
  keepCase: true,
  longs: String,
  enums: String,
  defaults: true,
  oneofs: true,
});
const hipstershop = grpc.loadPackageDefinition(definition).hipstershop;
const credentials = grpc.credentials.createInsecure();
const checkout = new hipstershop.CheckoutService(
  process.env.CHECKOUT_SERVICE_ADDR || "checkoutservice:5050",
  credentials,
);
const payment = new hipstershop.PaymentService(
  process.env.PAYMENT_SERVICE_ADDR || "paymentservice:50051",
  credentials,
);
const mutationPayment = new hipstershop.PaymentService(
  process.env.PAYMENT_MUTATION_ADDR || "payment-mutation-proxy:50054",
  credentials,
);
const results = [];
const mutationResults = [];

function invoke(client, method, request, deadlineMs = 5000) {
  return new Promise((resolve, reject) => {
    client[method](
      request,
      { deadline: new Date(Date.now() + deadlineMs) },
      (error, response) => {
        if (error) {
          reject(error);
          return;
        }
        resolve(response);
      },
    );
  });
}

async function controlRequest(baseUrl, route, method = "GET") {
  const response = await fetch(new URL(route, baseUrl), { method });
  if (!response.ok && response.status !== 204) {
    throw new Error(`${method} ${route} failed with HTTP ${response.status}`);
  }
  if (response.status === 204) {
    return null;
  }
  return response.json();
}

const proxyControlUrl =
  process.env.PAYMENT_PROXY_CONTROL_URL || "http://payment-proxy:8082";
const mutationControlUrl =
  process.env.PAYMENT_MUTATION_CONTROL_URL || "http://payment-mutation-proxy:8083";
const stubsControlUrl =
  process.env.STUBS_CONTROL_URL || "http://checkout-stubs:8081";
const auditPath = process.env.PAYMENT_AUDIT_PATH || "/integration-audit/payment.log";

function orderRequest(testId, cardNumber = "4111111111111111") {
  const now = new Date();
  const testKey = testId.toLowerCase().replace(/[^a-z0-9-]/g, "-");
  return {
    user_id: `it-${testKey}`,
    user_currency: "USD",
    address: {
      street_address: "1 Test Street",
      city: "Test City",
      state: "CA",
      country: "US",
      zip_code: 90001,
    },
    email: `integration-test+${testKey}@example.test`,
    credit_card: {
      credit_card_number: cardNumber,
      credit_card_cvv: 123,
      credit_card_expiration_year: now.getFullYear() + 1,
      credit_card_expiration_month: 12,
    },
  };
}

function directCharge(amount, testId) {
  const request = orderRequest(testId).credit_card;
  return {
    amount: { currency_code: "USD", units: "0", nanos: 0, ...amount },
    credit_card: request,
  };
}

async function paymentAuditRequests() {
  let contents;
  try {
    contents = await fs.readFile(auditPath, "utf8");
  } catch (error) {
    if (error.code === "ENOENT") {
      return [];
    }
    throw error;
  }

  const requests = [];
  for (const line of contents.split(/\r?\n/)) {
    if (!line.includes("PaymentService#Charge invoked with request")) {
      continue;
    }
    const record = JSON.parse(line);
    const marker = "PaymentService#Charge invoked with request ";
    const index = record.message.indexOf(marker);
    requests.push(JSON.parse(record.message.slice(index + marker.length)));
  }
  return requests;
}

async function waitForPaymentAuditCount(count) {
  const deadline = Date.now() + 5000;
  while (Date.now() < deadline) {
    const requests = await paymentAuditRequests();
    if (requests.length >= count) {
      return requests;
    }
    await new Promise((resolve) => setTimeout(resolve, 50));
  }
  throw new Error(`Payment audit did not record ${count} Charge request(s)`);
}

async function chargeAndAssertRecorded(amount, testId, client = payment) {
  const countBefore = (await paymentAuditRequests()).length;
  const response = await invoke(client, "charge", directCharge(amount, testId));
  assert.ok(response.transaction_id);
  const requests = await waitForPaymentAuditCount(countBefore + 1);
  assert.deepEqual(requests.at(-1).amount, {
    currency_code: "USD",
    units: String(amount.units ?? "0"),
    nanos: amount.nanos ?? 0,
  });
  return response;
}

async function runCase(id, action) {
  try {
    await controlRequest(stubsControlUrl, "/reset", "POST");
    await controlRequest(proxyControlUrl, "/reset", "POST");
    await controlRequest(mutationControlUrl, "/reset", "POST");
    await action(id);
    results.push({ id, status: "PASS" });
    console.log(`PASS ${id}`);
  } catch (error) {
    results.push({ id, status: "FAIL", reason: error.message });
    console.error(`FAIL ${id}: ${error.message}`);
  }
}

async function waitForServices() {
  const deadline = Date.now() + 60000;
  let lastError;
  while (Date.now() < deadline) {
    try {
      const response = await invoke(
        checkout,
        "placeOrder",
        orderRequest("readiness-probe"),
        5000,
      );
      assert.ok(response.order.order_id);
      return;
    } catch (error) {
      lastError = error;
      await new Promise((resolve) => setTimeout(resolve, 1000));
    }
  }
  throw new Error(`Integration services did not become ready: ${lastError?.message}`);
}

function assertSuccessfulOrder(response) {
  const order = response.order;
  assert.ok(order.order_id);
  assert.equal(order.shipping_tracking_id, "delivery2-tracking");
  assert.equal(order.shipping_cost.units, "2");
  assert.equal(order.items.length, 1);
  assert.equal(order.items[0].item.quantity, 2);
  assert.equal(order.items[0].cost.units, "3");
}

async function assertNoPostPaymentEffects() {
  const calls = await controlRequest(stubsControlUrl, "/calls");
  assert.equal(calls["ShippingService.ShipOrder"] || 0, 0);
  assert.equal(calls["CartService.EmptyCart"] || 0, 0);
  assert.equal(calls["EmailService.SendOrderConfirmation"] || 0, 0);
}

async function verifyConsumerContract(testId) {
  const auditCount = (await paymentAuditRequests()).length;
  const response = await invoke(checkout, "placeOrder", orderRequest(testId));
  assertSuccessfulOrder(response);
  const requests = await waitForPaymentAuditCount(auditCount + 1);
  const charge = requests.at(-1);
  assert.deepEqual(charge.amount, {
    currency_code: "USD",
    units: "8",
    nanos: 0,
  });
  assert.ok(charge.credit_card.credit_card_number);
  assert.equal(charge.credit_card.credit_card_cvv, 123);
  assert.equal(
    charge.credit_card.credit_card_expiration_year,
    new Date().getFullYear() + 1,
  );
  assert.equal(charge.credit_card.credit_card_expiration_month, 12);
  const observation = await controlRequest(
    mutationControlUrl,
    "/observations",
  );
  assert.deepEqual(observation.lastObservation.amount, {
    currency_code: "USD",
    units: "8",
    nanos: 0,
  });
  assert.match(
    observation.lastObservation.response.transaction_id,
    /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i,
    "consumer contract expected a UUID transaction_id",
  );
}

async function verifyDataBoundary(testId, client = payment) {
  for (const nanos of [-999999999, 0, 999999999]) {
    await chargeAndAssertRecorded(
      { nanos },
      `${testId}-${nanos}`,
      client,
    );
  }
}

async function assessMutation({
  id,
  armRoute,
  hitKey,
  detectingCase,
  action,
  expectedFailure,
}) {
  await controlRequest(stubsControlUrl, "/reset", "POST");
  await controlRequest(proxyControlUrl, "/reset", "POST");
  await controlRequest(mutationControlUrl, "/reset", "POST");
  await controlRequest(mutationControlUrl, armRoute, "POST");

  let testError = null;
  try {
    await action(detectingCase);
  } catch (error) {
    testError = error;
  }

  const observation = await controlRequest(
    mutationControlUrl,
    "/observations",
  );
  const mutantWasApplied = observation.mutationHits[hitKey] > 0;
  const detected =
    mutantWasApplied && testError !== null && expectedFailure(testError);
  mutationResults.push({
    id,
    detectingCase,
    status: detected ? "KILLED" : "SURVIVED",
    ...(testError ? { reason: testError.message } : {}),
  });
  console.log(
    `${detected ? "KILLED" : "SURVIVED"} ${id} detected-by ${detectingCase}`,
  );
  if (!detected) {
    console.error(
      `${id}: mutantApplied=${mutantWasApplied}, testFailed=${testError !== null}`,
    );
  }
  await controlRequest(mutationControlUrl, "/reset", "POST");
}

async function main() {
  await waitForServices();
  await runCase("D2-33-FLOW-01", async (id) => {
    const auditCount = (await paymentAuditRequests()).length;
    const response = await invoke(checkout, "placeOrder", orderRequest(id));
    assertSuccessfulOrder(response);

    const calls = await controlRequest(stubsControlUrl, "/calls");
    assert.ok(calls["CartService.GetCart"] > 0);
    assert.ok(calls["ProductCatalogService.GetProduct"] > 0);
    assert.ok(calls["CurrencyService.Convert"] >= 2);
    assert.ok(calls["ShippingService.GetQuote"] > 0);
    assert.ok(calls["ShippingService.ShipOrder"] > 0);
    assert.ok(calls["CartService.EmptyCart"] > 0);
    assert.ok(calls["EmailService.SendOrderConfirmation"] > 0);
    const proxyStats = await controlRequest(proxyControlUrl, "/stats");
    assert.ok(proxyStats.bytesToProvider > 0);
    assert.ok(proxyStats.bytesFromProvider > 0);
    const requests = await waitForPaymentAuditCount(auditCount + 1);
    assert.deepEqual(requests.at(-1).amount, {
      currency_code: "USD",
      units: "8",
      nanos: 0,
    });
  });

  const connectivityChecks = [
    {
      id: "D2-33-CON-01",
      verify: (calls) =>
        assert.ok(
          calls["CartService.GetCart"] > 0 &&
            calls["CartService.EmptyCart"] > 0,
        ),
    },
    {
      id: "D2-33-CON-02",
      verify: (calls) => assert.ok(calls["ProductCatalogService.GetProduct"] > 0),
    },
    {
      id: "D2-33-CON-03",
      verify: (calls) => assert.ok(calls["CurrencyService.Convert"] >= 2),
    },
    {
      id: "D2-33-CON-04",
      verify: (calls) =>
        assert.ok(
          calls["ShippingService.GetQuote"] > 0 &&
            calls["ShippingService.ShipOrder"] > 0,
        ),
    },
    {
      id: "D2-33-CON-05",
      verify: (_calls, proxyStats) =>
        assert.ok(
          proxyStats.bytesToProvider > 0 &&
            proxyStats.bytesFromProvider > 0,
        ),
    },
    {
      id: "D2-33-CON-06",
      verify: (calls) =>
        assert.ok(calls["EmailService.SendOrderConfirmation"] > 0),
    },
  ];
  for (const check of connectivityChecks) {
    await runCase(check.id, async (id) => {
      await invoke(checkout, "placeOrder", orderRequest(id));
      const calls = await controlRequest(stubsControlUrl, "/calls");
      const proxyStats = await controlRequest(proxyControlUrl, "/stats");
      check.verify(calls, proxyStats);
    });
  }

  await runCase("D2-33-IF-01", async (id) => {
    await verifyConsumerContract(id);
  });

  await runCase("D2-33-IF-02", async (id) => {
    const response = await chargeAndAssertRecorded({ units: "8" }, id);
    assert.match(response.transaction_id, /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i);
  });

  await runCase("D2-33-DAT-01", async (id) => {
    await verifyDataBoundary(id);
  });

  await runCase("D2-33-DAT-02", async (id) => {
    const accepted = [];
    for (const nanos of [-1000000000, 1000000000]) {
      try {
        await invoke(payment, "charge", directCharge({ nanos }, `${id}-${nanos}`));
        accepted.push(nanos);
      } catch (error) {
        if (
          error.code === grpc.status.UNAVAILABLE ||
          error.code === grpc.status.DEADLINE_EXCEEDED
        ) {
          throw error;
        }
        continue;
      }
    }
    assert.deepEqual(accepted, [], `Provider accepted invalid nanos values: ${accepted.join(", ")}`);
  });

  await runCase("D2-33-DAT-03", async (id) => {
    for (const amount of [
      { units: "1", nanos: 999999999 },
      { units: "-1", nanos: -999999999 },
    ]) {
      await chargeAndAssertRecorded(amount, `${id}-${amount.units}`);
    }
    const accepted = [];
    for (const amount of [
      { units: "1", nanos: -1 },
      { units: "-1", nanos: 1 },
    ]) {
      try {
        await invoke(payment, "charge", directCharge(amount, `${id}-${amount.units}`));
        accepted.push(`${amount.units}/${amount.nanos}`);
      } catch (error) {
        if (
          error.code === grpc.status.UNAVAILABLE ||
          error.code === grpc.status.DEADLINE_EXCEEDED
        ) {
          throw error;
        }
        continue;
      }
    }
    assert.deepEqual(
      accepted,
      [],
      `Provider accepted invalid Money sign combinations: ${accepted.join(", ")}`,
    );
  });

  await runCase("D2-33-CTR-01", async (id) => {
    const response = await chargeAndAssertRecorded({ units: "8" }, id);
    assert.match(response.transaction_id, /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i);
  });

  await runCase("D2-33-CTR-02", async (id) => {
    await verifyConsumerContract(id);
  });

  await runCase("D2-33-FI-01", async (id) => {
    await assert.rejects(
      invoke(checkout, "placeOrder", orderRequest(id, "0000000000000000")),
      (error) => error.code === grpc.status.INTERNAL,
    );
    await assertNoPostPaymentEffects();
  });

  await runCase("D2-33-FI-02", async (id) => {
    await controlRequest(proxyControlUrl, "/arm/no-response", "POST");
    try {
      await assert.rejects(
        invoke(checkout, "placeOrder", orderRequest(id), 2500),
        (error) => error.code === grpc.status.DEADLINE_EXCEEDED,
      );
      await assertNoPostPaymentEffects();
      const stats = await controlRequest(proxyControlUrl, "/stats");
      assert.ok(stats.blackholedResponseBytes > 0);
    } finally {
      await controlRequest(proxyControlUrl, "/release-no-response", "POST");
    }
  });

  await runCase("D2-33-FI-03", async (id) => {
    await invoke(checkout, "placeOrder", orderRequest(`${id}-warmup`));
    await controlRequest(stubsControlUrl, "/reset", "POST");
    await controlRequest(proxyControlUrl, "/reset", "POST");
    await controlRequest(proxyControlUrl, "/arm/drop", "POST");
    await assert.rejects(
      invoke(checkout, "placeOrder", orderRequest(id)),
      (error) => error.code === grpc.status.INTERNAL,
    );
    await assertNoPostPaymentEffects();
    const stats = await controlRequest(proxyControlUrl, "/stats");
    assert.ok(stats.droppedConnections > 0);
  });

  await runCase("D2-33-FLOW-02", async (id) => {
    await assert.rejects(
      invoke(checkout, "placeOrder", orderRequest(id, "0000000000000000")),
      (error) => error.code === grpc.status.INTERNAL,
    );
    await assertNoPostPaymentEffects();
  });

  await assessMutation({
    id: "D2-34-MUT-01",
    armRoute: "/arm/rename-field",
    hitKey: "renameAmountField",
    detectingCase: "D2-33-CTR-02",
    action: verifyConsumerContract,
    expectedFailure: (error) => error.code === grpc.status.INTERNAL,
  });
  await assessMutation({
    id: "D2-34-MUT-02",
    armRoute: "/arm/change-format",
    hitKey: "changeTransactionFormat",
    detectingCase: "D2-33-CTR-02",
    action: verifyConsumerContract,
    expectedFailure: (error) =>
      error.message.includes("consumer contract expected a UUID transaction_id"),
  });
  await assessMutation({
    id: "D2-34-MUT-03",
    armRoute: "/arm/narrow-limit",
    hitKey: "narrowNanosLimit",
    detectingCase: "D2-33-DAT-01",
    action: (id) => verifyDataBoundary(id, mutationPayment),
    expectedFailure: (error) => error.code === grpc.status.INVALID_ARGUMENT,
  });

  const failed = results.filter((result) => result.status === "FAIL");
  const survivingMutations = mutationResults.filter(
    (result) => result.status !== "KILLED",
  );
  console.log(
    JSON.stringify(
      {
        cases: {
          total: results.length,
          passed: results.length - failed.length,
          failed: failed.length,
          failures: failed.map(({ id, reason }) => ({ id, reason })),
        },
        mutations: {
          total: mutationResults.length,
          killed: mutationResults.length - survivingMutations.length,
          survived: survivingMutations.length,
          results: mutationResults,
        },
      },
      null,
      2,
    ),
  );
  if (failed.length > 0 || survivingMutations.length > 0) {
    process.exitCode = 1;
  }
}

main()
  .catch((error) => {
    console.error(`Integration runner failed to initialize: ${error.message}`);
    process.exitCode = 1;
  })
  .finally(() => {
    checkout.close();
    payment.close();
    mutationPayment.close();
  });
