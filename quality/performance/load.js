// QS-1 / QS-2: modelo de carga cerrado (población fija de usuarios con tiempo de espera).
// Mezcla (supuesto A): 50 % inicio, 25 % producto, 15 % agregar al carrito, 10 % ver carrito.
// Uso:  k6 run -e BASE_URL=http://frontend:8080 [-e VUS=20] [-e DURATION=60s] load.js
import http from "k6/http";
import { check, sleep } from "k6";

const BASE = __ENV.BASE_URL;
// Los 9 productos del catálogo (IDs del catálogo de Online Boutique).
const PRODUCTS = ["OLJCESPC7Z", "66VCHSJNUP", "1YMWWN1N4O", "L9ECAV7KIM", "2ZYFJ3GM2N",
                  "0PUK6V6EV0", "LS4PSXUNUM", "9SIQT8TOJO", "6E92ZMYYFZ"];

export const options = {
  scenarios: {
    warm_up: { executor: "constant-vus", vus: 5, duration: "10s" },          // no se mide
    load: { executor: "constant-vus", vus: Number(__ENV.VUS || 20),
            duration: __ENV.DURATION || "60s", startTime: "10s" },
  },
  thresholds: {                                                              // medida de respuesta, fijada antes de correr
    "http_req_duration{scenario:load}": ["p(95)<300"],
    "http_req_failed{scenario:load}": ["rate<0.01"],
    "http_reqs{scenario:load}": ["count>0"],                                 // solo para obtener el throughput en el resumen
  },
};

const pick = () => PRODUCTS[Math.floor(Math.random() * PRODUCTS.length)];

export default function () {                       // cada VU conserva su propia cookie de sesión
  const r = Math.random();
  let res;
  if (r < 0.50) {
    res = http.get(`${BASE}/`, { tags: { op: "home" } });
  } else if (r < 0.75) {
    res = http.get(`${BASE}/product/${pick()}`, { tags: { op: "product" } });
  } else if (r < 0.90) {
    res = http.post(`${BASE}/cart`, { product_id: pick(), quantity: "1" }, { tags: { op: "add" } });
  } else {
    res = http.get(`${BASE}/cart`, { tags: { op: "cart" } });
  }
  check(res, { "200": (x) => x.status === 200 });
  sleep(1);                                        // tiempo de espera del usuario
}
