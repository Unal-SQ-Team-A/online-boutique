const http = require("node:http");
const net = require("node:net");

const upstreamHost = process.env.PAYMENT_UPSTREAM_HOST || "paymentservice";
const upstreamPort = Number(process.env.PAYMENT_UPSTREAM_PORT || 50051);
const proxyPort = Number(process.env.PAYMENT_PROXY_PORT || 50053);
const controlPort = Number(process.env.CONTROL_PORT || 8082);
const connections = new Set();
let armedFault = null;
const stats = {
  bytesToProvider: 0,
  bytesFromProvider: 0,
  droppedConnections: 0,
  blackholedResponseBytes: 0,
};

function closeConnection(connection) {
  if (connection.closed) {
    return;
  }
  connection.closed = true;
  connection.client.destroy();
  connection.upstream.destroy();
}

const proxy = net.createServer((client) => {
  const connection = {
    client,
    upstream: net.connect(upstreamPort, upstreamHost),
    mode: null,
    closed: false,
  };
  connections.add(connection);

  client.on("data", (chunk) => {
    if (armedFault && connection.mode === null) {
      connection.mode = armedFault;
      armedFault = null;
    }

    stats.bytesToProvider += chunk.length;
    connection.upstream.write(chunk);
  });

  connection.upstream.on("data", (chunk) => {
    stats.bytesFromProvider += chunk.length;
    if (connection.mode === "no-response") {
      stats.blackholedResponseBytes += chunk.length;
      return;
    }
    if (connection.mode === "drop") {
      stats.droppedConnections += 1;
      closeConnection(connection);
      return;
    }
    client.write(chunk);
  });

  for (const socket of [client, connection.upstream]) {
    socket.on("error", () => closeConnection(connection));
    socket.on("close", () => {
      connections.delete(connection);
      if (!connection.closed) {
        connection.closed = true;
        client.destroy();
        connection.upstream.destroy();
      }
    });
  }
});

const control = http.createServer((request, response) => {
  if (request.method === "GET" && request.url === "/health") {
    response.writeHead(200).end("ok");
    return;
  }
  if (request.method === "GET" && request.url === "/stats") {
    response.writeHead(200, { "content-type": "application/json" });
    response.end(JSON.stringify(stats));
    return;
  }
  if (request.method === "POST" && request.url === "/reset") {
    for (const key of Object.keys(stats)) {
      stats[key] = 0;
    }
    armedFault = null;
    response.writeHead(204).end();
    return;
  }
  if (request.method === "POST" && request.url === "/release-no-response") {
    let released = 0;
    for (const connection of connections) {
      if (connection.mode === "no-response") {
        released += 1;
        closeConnection(connection);
      }
    }
    response.writeHead(200, { "content-type": "application/json" });
    response.end(JSON.stringify({ released }));
    return;
  }
  if (request.method === "POST" && request.url === "/arm/no-response") {
    armedFault = "no-response";
    response.writeHead(204).end();
    return;
  }
  if (request.method === "POST" && request.url === "/arm/drop") {
    armedFault = "drop";
    response.writeHead(204).end();
    return;
  }
  response.writeHead(404).end();
});

proxy.listen(proxyPort, "0.0.0.0", () => {
  console.log(`Payment TCP proxy listening on ${proxyPort}`);
});
control.listen(controlPort, "0.0.0.0", () => {
  console.log(`Payment fault control listening on ${controlPort}`);
});

function shutdown() {
  for (const connection of connections) {
    closeConnection(connection);
  }
  proxy.close();
  control.close();
}

process.on("SIGTERM", shutdown);
process.on("SIGINT", shutdown);
