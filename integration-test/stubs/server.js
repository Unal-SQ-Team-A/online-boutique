const path = require("node:path");
const http = require("node:http");
const grpc = require("@grpc/grpc-js");
const protoLoader = require("@grpc/proto-loader");

const protoPath = process.env.PROTO_PATH
  || path.resolve(__dirname, "../../src/paymentservice/proto/demo.proto");
const definition = protoLoader.loadSync(protoPath, {
  keepCase: true,
  longs: String,
  enums: String,
  defaults: true,
  oneofs: true,
});
const hipstershop = grpc.loadPackageDefinition(definition).hipstershop;

const fixtureProductId = "delivery2-product";
const fixtureProduct = {
  id: fixtureProductId,
  name: "Delivery 2 fixture product",
  description: "Synthetic product used by integration-test stubs",
  picture: "",
  price_usd: { currency_code: "USD", units: "3", nanos: 0 },
  categories: ["test"],
};

function createServer() {
  const server = new grpc.Server();
  const calls = Object.create(null);
  const recordCall = (name) => {
    calls[name] = (calls[name] || 0) + 1;
  };

  server.addService(hipstershop.CartService.service, {
    addItem(_call, callback) {
      recordCall("CartService.AddItem");
      callback(null, {});
    },
    getCart(call, callback) {
      recordCall("CartService.GetCart");
      callback(null, {
        user_id: call.request.user_id,
        items: [{ product_id: fixtureProductId, quantity: 2 }],
      });
    },
    emptyCart(_call, callback) {
      recordCall("CartService.EmptyCart");
      callback(null, {});
    },
  });

  server.addService(hipstershop.ProductCatalogService.service, {
    listProducts(_call, callback) {
      recordCall("ProductCatalogService.ListProducts");
      callback(null, { products: [fixtureProduct] });
    },
    getProduct(call, callback) {
      recordCall("ProductCatalogService.GetProduct");
      if (call.request.id !== fixtureProductId) {
        callback({
          code: grpc.status.NOT_FOUND,
          details: "Fixture product not found",
        });
        return;
      }
      callback(null, fixtureProduct);
    },
    searchProducts(_call, callback) {
      recordCall("ProductCatalogService.SearchProducts");
      callback(null, { results: [fixtureProduct] });
    },
  });

  server.addService(hipstershop.CurrencyService.service, {
    getSupportedCurrencies(_call, callback) {
      recordCall("CurrencyService.GetSupportedCurrencies");
      callback(null, { currency_codes: ["USD"] });
    },
    convert(call, callback) {
      recordCall("CurrencyService.Convert");
      const { from, to_code: toCode } = call.request;
      if (toCode !== "USD") {
        callback({
          code: grpc.status.INVALID_ARGUMENT,
          details: "The test stub only supports USD",
        });
        return;
      }
      callback(null, {
        currency_code: toCode,
        units: from.units,
        nanos: from.nanos,
      });
    },
  });

  server.addService(hipstershop.ShippingService.service, {
    getQuote(_call, callback) {
      recordCall("ShippingService.GetQuote");
      callback(null, {
        cost_usd: { currency_code: "USD", units: "2", nanos: 0 },
      });
    },
    shipOrder(_call, callback) {
      recordCall("ShippingService.ShipOrder");
      callback(null, { tracking_id: "delivery2-tracking" });
    },
  });

  server.addService(hipstershop.EmailService.service, {
    sendOrderConfirmation(_call, callback) {
      recordCall("EmailService.SendOrderConfirmation");
      callback(null, {});
    },
  });

  server.callCounts = calls;
  return server;
}

function start() {
  const server = createServer();
  const port = process.env.PORT || "50052";
  const controlPort = process.env.CONTROL_PORT || "8081";
  const controlServer = http.createServer((request, response) => {
    if (request.method === "GET" && request.url === "/health") {
      response.writeHead(200).end("ok");
      return;
    }
    if (request.method === "GET" && request.url === "/calls") {
      response.writeHead(200, { "content-type": "application/json" });
      response.end(JSON.stringify(server.callCounts));
      return;
    }
    if (request.method === "POST" && request.url === "/reset") {
      for (const name of Object.keys(server.callCounts)) {
        delete server.callCounts[name];
      }
      response.writeHead(204).end();
      return;
    }
    response.writeHead(404).end();
  });

  server.bindAsync(
    `0.0.0.0:${port}`,
    grpc.ServerCredentials.createInsecure(),
    (error) => {
      if (error) {
        console.error("Could not start Checkout dependency stubs:", error);
        process.exitCode = 1;
        return;
      }
      console.log(`Checkout dependency stubs listening on port ${port}`);
    },
  );
  controlServer.listen(Number(controlPort), "0.0.0.0");
  return server;
}

if (require.main === module) {
  start();
}

module.exports = { createServer, hipstershop };
