FROM node:24.20.0-alpine

WORKDIR /app

COPY integration-test/stubs/package.json integration-test/stubs/package-lock.json ./
RUN npm ci --omit=dev

COPY src/paymentservice/proto/demo.proto ./proto/demo.proto
COPY integration-test/runner/run.js integration-test/runner/payment-proxy.js integration-test/runner/payment-mutation-proxy.js ./

CMD ["node", "run.js"]
