const http = require("node:http");
const grpc = require("@grpc/grpc-js");
const path = require("node:path");
const protoLoader = require("@grpc/proto-loader");

const definition = protoLoader.loadSync(
  path.join(__dirname, "proto/demo.proto"),
  {
    keepCase: true,
    longs: String,
    enums: String,
    defaults: true,
    oneofs: true,
  },
);
const hipstershop = grpc.loadPackageDefinition(definition).hipstershop;
const upstreamAddress =
  process.env.PAYMENT_UPSTREAM_ADDR || "payment-proxy:50053";
const grpcPort = Number(process.env.GRPC_PORT || 50054);
const controlPort = Number(process.env.CONTROL_PORT || 8083);
const upstream = new hipstershop.PaymentService(
  upstreamAddress,
  grpc.credentials.createInsecure(),
);
const server = new grpc.Server();
const mutationHits = {
  renameAmountField: 0,
  changeTransactionFormat: 0,
  narrowNanosLimit: 0,
};
let activeMutation = null;
let lastObservation = null;
let grpcReady = false;

function reset() {
  activeMutation = null;
  lastObservation = null;
  for (const key of Object.keys(mutationHits)) {
    mutationHits[key] = 0;
  }
}

server.addService(hipstershop.PaymentService.service, {
  charge(call, callback) {
    const request = call.request;
    const mutation = activeMutation;
    const nanos = Number(request.amount?.nanos || 0);

    if (mutation === "narrow-limit" && nanos > 999999998) {
      mutationHits.narrowNanosLimit += 1;
      lastObservation = {
        mutation,
        amount: request.amount,
        response: null,
      };
      callback({
        code: grpc.status.INVALID_ARGUMENT,
        details: "Synthetic narrowed Money.nanos limit",
      });
      return;
    }

    let forwardedRequest = request;
    if (mutation === "rename-field") {
      mutationHits.renameAmountField += 1;
      forwardedRequest = {
        total: request.amount,
        credit_card: request.credit_card,
      };
    }

    const upstreamCall = upstream.charge(forwardedRequest, (error, response) => {
      if (error) {
        lastObservation = {
          mutation,
          amount: request.amount,
          response: null,
          errorCode: error.code,
        };
        callback(error);
        return;
      }

      let outgoing = response;
      if (mutation === "change-format") {
        mutationHits.changeTransactionFormat += 1;
        outgoing = { transaction_id: "not-a-uuid" };
      }
      lastObservation = {
        mutation,
        amount: request.amount,
        response: outgoing,
      };
      callback(null, outgoing);
    });

    call.on("cancelled", () => upstreamCall.cancel());
  },
});

const control = http.createServer((request, response) => {
  if (request.method === "GET" && request.url === "/health") {
    response.writeHead(grpcReady ? 200 : 503).end(grpcReady ? "ok" : "starting");
    return;
  }
  if (request.method === "GET" && request.url === "/observations") {
    response.writeHead(200, { "content-type": "application/json" });
    response.end(JSON.stringify({ mutationHits, lastObservation }));
    return;
  }
  if (request.method === "POST" && request.url === "/reset") {
    reset();
    response.writeHead(204).end();
    return;
  }
  if (request.method === "POST" && request.url === "/arm/rename-field") {
    activeMutation = "rename-field";
    response.writeHead(204).end();
    return;
  }
  if (request.method === "POST" && request.url === "/arm/change-format") {
    activeMutation = "change-format";
    response.writeHead(204).end();
    return;
  }
  if (request.method === "POST" && request.url === "/arm/narrow-limit") {
    activeMutation = "narrow-limit";
    response.writeHead(204).end();
    return;
  }
  response.writeHead(404).end();
});

server.bindAsync(
  `0.0.0.0:${grpcPort}`,
  grpc.ServerCredentials.createInsecure(),
  (error) => {
    if (error) {
      console.error(`Could not bind mutation proxy: ${error.message}`);
      process.exitCode = 1;
      return;
    }
    grpcReady = true;
    console.log(`Payment mutation proxy listening on ${grpcPort}`);
  },
);
control.listen(controlPort, "0.0.0.0");

function shutdown() {
  grpcReady = false;
  control.close();
  server.tryShutdown(() => upstream.close());
}

process.on("SIGTERM", shutdown);
process.on("SIGINT", shutdown);
