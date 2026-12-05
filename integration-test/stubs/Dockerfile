FROM node:24.20.0-alpine

WORKDIR /app

COPY integration-test/stubs/package.json integration-test/stubs/package-lock.json ./
RUN npm ci --omit=dev

COPY integration-test/stubs/server.js ./
COPY src/paymentservice/proto/demo.proto ./proto/demo.proto

ENV PORT=50052
ENV PROTO_PATH=/app/proto/demo.proto

EXPOSE 50052

CMD ["node", "server.js"]
