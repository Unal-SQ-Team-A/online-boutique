---
title: "Calidad de Software — Entrega No. 2"
subtitle: "Verificación a Nivel de Integración (Project Delivery 2 - team-A-p2)"
author: "Presenta Equipo A"
date: "Universidad Nacional de Colombia · Facultad de Ingeniería · Departamento de Ingeniería en Sistemas e Industrial · 2026"
lang: es
---

# 1. Equipo (Team)

## 1.1. Nombre del equipo

Equipo A (`Unal-SQ-Team-A`)

## 1.2. Integrantes del equipo

- **Nicolás Romero Niño** — `nromeron@unal.edu.co`
- **Juan Camilo Mora Pulido** — `jumorap@unal.edu.co`
- **Tania Gissell Quijano Gonzalez** — `tquijano@unal.edu.co`
- **Julián David Rivas Sánchez** — `juliandarivas@gmail.com`
- **Nelson Fernando Ferrucho** — `nferrucho@unal.edu.co`
- **Julián Cipamoncha Rincón** — `jrcr9015@gmail.com`
- **Alejandra Mendoza Aguilera** — `Jalejandra.mendoza@gmail.com`

---

# 2. Sistema de Software (Software System)

- **Nombre del sistema:** Online Boutique (`microservices-demo`)
- **Descripción:** Plataforma de comercio electrónico distribuida basada en una arquitectura de 11 microservicios desacoplados que cubren catálogo de productos, carrito de compras, recomendaciones, conversión de divisas, envíos, pagos, correo, publicidad, orquestación de checkout y frontend web.
- **Tecnologías base:**
  - **Go:** `frontend`, `checkoutservice`, `shippingservice`, `productcatalogservice`
  - **C# / .NET 10:** `cartservice`
  - **Python 3:** `recommendationservice`, `emailservice`, `loadgenerator`, `shoppingassistantservice`
  - **Node.js:** `currencyservice`, `paymentservice`
  - **Java:** `adservice`
  - **Conectores e infraestructura:** gRPC sobre HTTP/2 + Protocol Buffers (`protos/demo.proto`), HTTP/HTML (`frontend`), almacenamiento clave-valor distribuido (`Redis`).
- **Repositorio remoto y punto de control:**
  - Repo original: `https://github.com/googlecloudplatform/microservices-demo`
  - Fork Equipo A: `https://github.com/Unal-SQ-Team-A/online-boutique.git`
  - Rama activa de la Entrega 2: `test/project-delivery-2` (derivada de `main` en `daf5cd11`, posterior al tag `delivery-1`).

---

# 3. Estructura y Subestructuras (Structure and Sub-structures)

## 3.1. Diagrama Arquitectónico de Componentes y Conectores

![Diagrama de Componentes y Conectores del sistema Online Boutique (C0–C15)](architecture-connectors.png){ width=100% }

## 3.2. Tabla de Conectores del Sistema

| Conector ID | Componentes conectados | Tipo de conector | Protocolo / Interfaz | Estado en Entrega 2 |
| :--- | :--- | :--- | :--- | :--- |
| `C0` | Cliente ↔ `frontend` | HTTP síncrono (REST/Form) | HTTP/1.1 (`POST /cart`, cookie `shop_session-id`) | **Evaluado (S4)** |
| `C1` | `frontend` ↔ `cartservice` | RPC síncrono | gRPC / HTTP2 (`hipstershop.` `CartService`) | **Evaluado (S4)** |
| `C2` | `cartservice` ↔ `Redis` | Almacenamiento clave-valor | TCP Redis (`HashGet` / `HashSet`, clave `userId`, campo `"data"`) | **Evaluado (S1, S4)** |
| `C3` | `frontend` ↔ `recommendationservice` | RPC síncrono (contrato) | gRPC / HTTP2 (`hipstershop.` `RecommendationService`) | **Evaluado (S3)** |
| `C9` | `checkoutservice` ↔ `shippingservice` | RPC síncrono | gRPC / HTTP2 (`hipstershop.` `ShippingService`) | **Evaluado (S2)** |
| `C4`, `C11`, `C15` | `frontend` / `checkout` / `recommendation` ↔ `productcatalog` | RPC síncrono | gRPC / HTTP2 (`hipstershop.` `ProductCatalogService`) | Doble en S3 y S4 |
| `C5`, `C12` | `frontend` / `checkout` ↔ `currencyservice` | RPC síncrono | gRPC / HTTP2 (`hipstershop.` `CurrencyService`) | No evaluado |
| `C6`–`C8`, `C10`, `C13`, `C14` | Otros enlaces hacia `checkout`, `payment`, `email`, `ad` | RPC síncrono | gRPC / HTTP2 (`demo.proto`) | No evaluado |

## 3.3. Subestructuras Seleccionadas

1. **S1 (Almacén de Datos): `cartservice` (.NET) ↔ `Redis` (`redis:alpine`)**
   - **Conectores:** `C2` (TCP Redis).
   - **Justificación de riesgo:** Riesgo alto de pérdida o corrupción de estado de sesión. `RedisCartStore` serializa objetos `Hipstershop.Cart` en arreglos de bytes protobuf mediante `IDistributedCache` (`AddStackExchangeRedisCache`), por lo que cualquier incompatibilidad de esquema de hash (`"data"`), fallo de serialización o caída del almacén impacta directamente la continuidad de compra.

2. **S2 (Red / RPC): `checkoutservice` (Go) ↔ `shippingservice` (Go)**
   - **Conectores:** `C9` (gRPC síncrono sobre socket TCP real en puerto efímero).
   - **Justificación de riesgo:** Criticidad financiera y logística. `checkoutservice` depende de `GetQuote` para calcular el costo de envío cobrado al usuario y de `ShipOrder` para emitir el `TrackingId` de despacho. Timeouts mal configurados o caídas de socket bloquean el cierre de órdenes.

3. **S3 (Contrato Consumidor-Proveedor): `frontend` (Go) ↔ `recommendationservice` (Python)**
   - **Conectores:** `C3` (gRPC multilenguaje Go ↔ Python).
   - **Justificación de riesgo:** Alto acoplamiento entre el algoritmo de recomendaciones en Python y la renderización de tarjetas en el UI de Go (`getRecommendations` en `src/frontend/rpc.go` recorta a 4 ítems e hidrata cada ID contra catálogo). Una deriva de interfaz o violación de cardinalidad rompe el renderizado de la página principal y de producto.

4. **S4 (Flujo de Negocio Multi-Componente ≥ 3 partes): `frontend` (Go) → `cartservice` (.NET) → `Redis`**
   - **Conectores:** `C0` (HTTP) → `C1` (gRPC) → `C2` (Redis).
   - **Justificación de riesgo:** Flujo transaccional crítico de tres capas heterogéneas (Go + .NET + Redis). Involucra propagación de identidad de sesión (`shop_session-id`), validación HTTP, transporte gRPC y persistencia binaria en Redis, así como traducción de fallos de infraestructura a respuestas HTTP 500 controladas.

## 3.4. Riesgo Residual

Los siguientes microservicios y conectores no fueron integrados en esta entrega y representan un riesgo residual controlado:

- **`adservice` (`C8`) y `emailservice` (`C14`):** Servicios periféricos con lógica acotada (selección de anuncios estáticos y envío simulado de confirmación). Fueron verificados en la Entrega 1 a nivel de componente o presentan bajo acoplamiento transaccional; su ausencia no compromete la consistencia del carrito ni del cálculo de envío.
- **`currencyservice` (`C5`, `C12`) y `paymentservice` (`C13`):** Cubiertos exhaustivamente en sus suites unitarias/componente durante la Entrega 1 (`conversion.test.js`, `handler.test.js`). Su protocolo gRPC comparte la misma definición `demo.proto` validada en S2 y S3.
- **`checkoutservice` orquestación completa (`C7`, `C10`, `C11`):** El enlace crítico de transporte hacia envío (`C9`) fue probado en S2, y el flujo de carrito (`C1`, `C2`) en S1 y S4. Queda como trabajo futuro de integración encadenar el flujo completo de `PlaceOrder`.

---

# 4. Estrategia y Contratos (Strategy and Contracts)

## 4.1. Estrategia de Integración: Bottom-Up Progresiva

Siguiendo la metodología de *Laboratory 2*, se aplicó una estrategia **Bottom-Up** sobre las subestructuras reales:

1. **Nivel 1 — Infraestructura y Almacén de Datos (S1):** Se valida primero el conector inferior `cartservice ↔ Redis` levantando una instancia real de `redis:alpine` mediante Testcontainers, asegurando que la capa de persistencia serializa, recupera y maneja caídas antes de exponerla a capas superiores.
2. **Nivel 2 — Conectores RPC Servicio-a-Servicio (S2 y S3):** Se verifican los conectores de red gRPC sobre sockets TCP efímeros (`checkoutservice ↔ shippingservice` con binario real de `shippingservice`) y los contratos consumidor-proveedor multilenguaje (`frontend ↔ recommendationservice`).
3. **Nivel 3 — Flujo de Negocio Orquestado Multi-Componente (S4):** Una vez validados el almacén (`S1`) y el transporte gRPC, se ensambla la cadena completa `frontend (HTTP) → cartservice (gRPC) → Redis` para validar propagación de sesión, persistencia de extremo a extremo e inyección de fallas en caliente.

## 4.2. Contratos de Interacción Formales

> **Convención:** Las reglas extraídas directamente de `protos/demo.proto` se indican como **(Spec)**. Las reglas inferidas de la implementación real de los servicios se marcan explícitamente como **(A)** (*Supuesto de Interacción*).

| Subestructura | Operaciones / RPCs | Esquema y Datos | Comportamiento ante Fallos | Timeout |
| :--- | :--- | :--- | :--- | :--- |
| **S1 (`C2`)**<br>`cartservice` ↔ `Redis` | `AddItem`, `GetCart`, `EmptyCart` (`IDistributedCache`) | Clave `userId` (`string`). Valor: Redis Hash, campo `"data"`, bytes protobuf `Cart` **(A)** (`RedisCartStore.cs`). | Ante fallo Redis, `RedisCartStore` lanza `RpcException` (`FailedPrecondition`) **(A)**. | Defaults de `StackExchange.Redis` **(A)**. |
| **S2 (`C9`)**<br>`checkout` ↔ `shipping` | `GetQuote`, `ShipOrder` | `Address` (`street_address`, `city`, `state`, `country`, `zip_code`), `CartItem[]`, `Money` (`USD`), `tracking_id` **(Spec)**. | `GetQuote`: `$0.00` si `count == 0`, `$8.99` si `count > 0` **(A)**. Cierre TCP → `Unavailable`; timeout → `DeadlineExceeded` **(Spec)**. | Sin timeout fijo en `checkoutservice`; hereda `ctx` **(A)**. |
| **S3 (`C3`)**<br>`frontend` ↔ `recommendation` | `ListRecommendations` | Request: `user_id`, `product_ids[]`. Response: `product_ids[]` **(Spec)**. | Proveedor retorna ≤ 5 IDs excluyendo entrada **(A)**. Consumidor tolera `[]`, rechaza vacíos/inexistentes y recorta a ≤ 4 **(A)**. | `frontend/rpc.go` hereda `ctx` HTTP sin deadline fijo **(A)**. |
| **S4 (`C0→C1→C2`)**<br>`frontend` → `cart` → `Redis` | `POST /cart` → `AddItem` → `HSET` | Form: `product_id`, `quantity` (`[1, 10]`). Cookie `shop_session-id`. Payload `Cart` en Redis **(A)**. | Si `cartservice` retorna `FailedPrecondition`, `addToCartHandler` responde **HTTP 500** (`error.html`) **(A)**. | Controlado por cliente HTTP / contexto gRPC **(A)**. |

---

# 5. Diseño de Pruebas de Integración (Test Design)

## 5.1. Matriz Consolidada de Casos de Prueba

| ID | Sub. | Aspecto y Técnica | Entradas Exactas | Resultado Esperado y Método |
| :--------- | :----- | :------------ | :--------------------- | :---------------------------------- |
| `TC-INT-01` | S1 `C2` | Conectividad · Smoke Test | `redis:alpine` puerto dinámico; `UserId="smoke-user"` | Puerto `> 0`, `Ping` OK, carrito vacío.<br>`TC_INT_01_SmokeConnectivity` `OnEphemeralPort` |
| `TC-INT-02` | S1 `C2` | Persistencia · Oráculo Redis | `UserId="user-s1-persistence"`, `OLJCESPC7Z` (`Qty=2+3`) | Oráculo `StackExchange.Redis` lee hash `"data"` y valida `Qty=5`.<br>`TC_INT_02_PersistenceAnd` `ProtobufDeserialization...` |
| `TC-INT-03` | S1 `C2` | Inyección Fallas · `StopAsync` | `AddItem` válido seguido de `redis.StopAsync()` | `RpcException` (`FailedPrecondition`).<br>`TC_INT_03_FaultInjection_` `RedisStopReturnsControlled...` |
| `TC-INT-04` | S2 `C9` | Interfaz/Datos · Socket TCP real | `Address(Bogota, 111321)`, 2 ítems y `Items=nil` | `GetQuote` retorna `USD 8.99` / `0.00`; `ShipOrder` retorna `TrackingId`.<br>`TestTC_INT_04_QuoteAnd` `ShipOrderOverEphemeralTCP` |
| `TC-INT-05` | S2 `C9` | Inyección Fallas · Timeout + Kill | Delay `250ms` vs deadline `50ms`; luego `Process.Kill()` | `DeadlineExceeded` y `Unavailable`.<br>`TestTC_INT_05_NetworkTimeout` `AndForcedSocketDisconnect` |
| `TC-INT-06` | S3 `C3` | Contrato Consumidor · CDC | Catálogo 7 IDs, carrito `["OLJCESPC7Z"]`, 5 resp. | Hidrata y recorta a `<= 4` ítems sin el del carrito.<br>`TestTC_INT_06_FrontendConsumer` `HonorsRecommendationContract` |
| `TC-INT-07` | S3 `C3` | Contrato Consumidor · Vacío | Proveedor retorna `ProductIds=[]` | Tolera lista vacía y retorna `0` productos.<br>`TestTC_INT_07_FrontendConsumer` `ToleratesEmptyRecommendations` |
| `TC-INT-08` | S3 `C3` | Contrato Proveedor · gRPC real | Catálogo 7 IDs, `product_ids=` `["OLJCESPC7Z"]` | `RecommendationService` retorna 5 IDs únicos sin el excluido.<br>`test_tc_int_08_provider_honors_` `filtering_and_cardinality...` |
| `TC-INT-09` | S3 `C3` | Contrato Proveedor · Vacío | Catálogo = carrito (`2` IDs) | Proveedor retorna `product_ids == []`.<br>`test_tc_int_09_provider_returns_` `empty_when_all_products...` |
| `TC-INT-10` | S4 `C0-C2` | Flujo Principal · Oráculo Redis | `POST /cart` (`OLJCESPC7Z`, `quantity=3`) | HTTP `302`, cookie `shop_session-id`, `go-redis` valida `Qty=3`.<br>`TestTC_INT_10_FrontendToCart` `ServiceToRedisPersistenceFlow` |
| `TC-INT-11` | S4 `C0-C2` | Flujo Error · Redis caído | `redisContainer.Stop()` + `POST /cart` (`quantity=1`) | Frontend retorna **HTTP 500** (`failed to add to cart`).<br>`TestTC_INT_11_FaultInjection_` `RedisStopReturnsControlledHTTP500` |

## 5.2. Detalle de la Prueba de Contrato (S3)

El contrato formal se define en `tests/integration/s3_contract/contract_recommendation.json` (`frontend-recommendationservice-v1`):
- **Lado Consumidor (Go):** Levanta un servidor gRPC efímero en `127.0.0.1:0` que responde según el contrato y verifica que la lógica consumidora de `frontend` (`consumeRecommendations`, equivalente a `getRecommendations`) valide cardinalidad máxima del proveedor (`<= 5`), rechace IDs vacíos o inexistentes, recorte el resultado final a `4` ítems y tolere listas vacías (`TC-INT-06`, `TC-INT-07`).
- **Lado Proveedor (Python):** Instancia el servicer real `RecommendationService` de `src/recommendationservice/recommendation_server.py` dentro de un `grpc.server` efímero en `127.0.0.1:0`, verificando por red gRPC real que excluya los `product_ids` ya presentes en el carrito, no devuelva duplicados y respete el tope de 5 recomendaciones (`TC-INT-08`, `TC-INT-09`).

## 5.3. Detalle de Inyección de Fallas

1. **Contenedor de Redis detenido forzosamente (`TC-INT-03` y `TC-INT-11`):** Se ejecuta `redis.StopAsync()` (.NET) o `redisContainer.Stop()` (Go) mientras `cartservice` mantiene la referencia de conexión. Se comprueba que no hay bloqueos indefinidos ni corrupción silenciosa: `cartservice` emite `RpcException(FailedPrecondition)` y `frontend` lo traduce a HTTP 500.
2. **Latencia extrema / Timeout superado (`TC-INT-05` Parte A):** Un servidor gRPC en `127.0.0.1:0` introduce `250ms` de latencia mientras el cliente fija un `context.WithTimeout` de `50ms`, verificando la propagación de `codes.DeadlineExceeded`.
3. **Desconexión forzada del socket TCP (`TC-INT-05` Parte B):** Tras confirmar conectividad saludable con el binario real de `shippingservice`, se termina abruptamente su proceso (`cmd.Process.Kill()`), verificando que la siguiente invocación gRPC retorne `codes.Unavailable`.

## 5.4. Detalle de los 2 Flujos de Negocio (S4)

- **Flujo 1 — Camino principal exitoso (`TC-INT-10`):** El test arranca `redis:alpine` (Testcontainers), `cartservice` (.NET sobre `ASPNETCORE_URLS=http://127.0.0.1:0`), un stub efímero de `ProductCatalogService` y el binario real de `frontend` en un puerto libre efímero. Un cliente HTTP envía `POST /cart` (`OLJCESPC7Z`, cantidad `3`), captura la cookie `shop_session-id` y el `302 Found`, y un cliente independiente `go-redis` consulta directamente el contenedor Redis (`HGet(sessionID, "data")`) para deserializar el protobuf `pb.Cart` y verificar que los datos persistieron intactos.
- **Flujo 2 — Flujo de error (`TC-INT-11`):** Con toda la subestructura S4 activa, se detiene el contenedor `redis:alpine` y se envía `POST /cart`. `cartservice` falla al acceder a Redis, retorna `FailedPrecondition` por gRPC a `frontend`, y `addToCartHandler` responde **HTTP 500 Internal Server Error** renderizando la plantilla HTML de error sin estado parcial inconsistente.

---

# 6. Entorno, Implementación y Ejecución (Environment, Implementation, and Execution)

## 6.1. Aislamiento y Entorno Efímero

- **Cero puertos o IPs fijas:**
  - En **S1** y **S4**, `Testcontainers` (`Testcontainers.Redis` en .NET y `testcontainers-go/modules/redis` en Go) asigna puertos efímeros dinámicos en `127.0.0.1` consultados en tiempo de ejecución mediante `GetConnectionString()` y `Endpoint(ctx, "")`.
  - En **S2**, **S3** y **S4**, los listeners TCP/gRPC usan `127.0.0.1:0` y `cartservice` usa `ASPNETCORE_URLS=http://127.0.0.1:0` (leyendo el puerto asignado desde el log `Now listening on: http://127.0.0.1:<port>`).
- **Ciclo de vida automático sin huérfanos:** Cada prueba crea su propio contenedor e instancia de proceso y registra limpieza determinista (`await using`, `t.Cleanup`, `testcontainers.TerminateContainer`, `testcontainers/ryuk`), verificando con `docker ps -a` que no queden contenedores activos al finalizar.

## 6.2. Diseño de Oráculos

- **Oráculo en el almacén de datos (S1 y S4):** En lugar de confiar únicamente en `GetCart` del mismo servicio bajo prueba, las pruebas conectan un cliente independiente (`StackExchange.Redis` en C# y `go-redis/v9` en Go) al contenedor Redis real, leen el campo hash `"data"` de la clave `userId`/`sessionID` y deserializan los bytes protobuf con `Cart.Parser.ParseFrom` / `proto.Unmarshal`.
- **Oráculo en el protocolo y extremo receptor (S2 y S3):** Las aserciones validan códigos de estado gRPC reales en el cable (`codes.DeadlineExceeded`, `codes.Unavailable`, `StatusCode.FailedPrecondition`), códigos HTTP reales (`302 Found`, `500 Internal Server Error`) y la respuesta directa del servicer Python sobre canal gRPC inseguro efímero.

## 6.3. Comando de Ejecución Unificado

- **Windows (PowerShell):**
  ```powershell
  powershell -ExecutionPolicy Bypass -File .\tests\integration\run_integration_tests.ps1 -RunMutationExperiments
  ```
- **Linux / macOS (Bash):**
  ```bash
  ./tests/integration/run_integration_tests.sh --run-mutation-experiments
  ```

## 6.4. Evidencias de Ejecución Real

Salida real capturada en consola tras ejecutar el script unificado sobre Windows con Docker Desktop `29.9.3`:

```text
==========================================================
 Online Boutique - Integration Test Suite (Delivery 2)
==========================================================

[1/4] S1: cartservice (.NET) <-> Redis (Testcontainers)
  Correctas IntegrationTests.S1CartRedis.CartRedisIntegrationTests.TC_INT_03_FaultInjection_RedisStopReturnsControlledRpcException [13 s]
  Correctas IntegrationTests.S1CartRedis.CartRedisIntegrationTests.TC_INT_01_SmokeConnectivityOnEphemeralPort [592 ms]
  Correctas IntegrationTests.S1CartRedis.CartRedisIntegrationTests.TC_INT_02_PersistenceAndProtobufDeserializationVerifiedByRedisOracle [624 ms]
Pruebas totales: 3
     Correcto: 3

[2/4] S2: checkoutservice (Go) <-> shippingservice (Go)
=== RUN   TestTC_INT_04_QuoteAndShipOrderOverEphemeralTCP
--- PASS: TestTC_INT_04_QuoteAndShipOrderOverEphemeralTCP (3.37s)
=== RUN   TestTC_INT_05_NetworkTimeoutAndForcedSocketDisconnect
--- PASS: TestTC_INT_05_NetworkTimeoutAndForcedSocketDisconnect (0.12s)
=== RUN   TestEXP_MUT_03_TimeoutMismatchExperiment
--- PASS: TestEXP_MUT_03_TimeoutMismatchExperiment (0.12s)
PASS

[3/4] S3: Consumer-Driven Contract (frontend <-> recommendationservice)
=== RUN   TestTC_INT_06_FrontendConsumerHonorsRecommendationContract
--- PASS: TestTC_INT_06_FrontendConsumerHonorsRecommendationContract (0.00s)
=== RUN   TestTC_INT_07_FrontendConsumerToleratesEmptyRecommendations
--- PASS: TestTC_INT_07_FrontendConsumerToleratesEmptyRecommendations (0.00s)
=== RUN   TestEXP_MUT_01_InterfaceDriftExperiment
--- PASS: TestEXP_MUT_01_InterfaceDriftExperiment (0.00s)
=== RUN   TestEXP_MUT_02_DataBoundaryExperiment
--- PASS: TestEXP_MUT_02_DataBoundaryExperiment (0.00s)
PASS

tests/integration/s3_contract/provider/test_recommendation_provider_contract.py
  ::test_tc_int_08_provider_honors_filtering_and_cardinality_contract PASSED [ 50%]
tests/integration/s3_contract/provider/test_recommendation_provider_contract.py
  ::test_tc_int_09_provider_returns_empty_when_all_products_filtered PASSED [100%]
======================== 2 passed, 1 warning in 0.21s =========================

[4/4] S4: Business Flow (frontend -> cartservice -> Redis)
=== RUN   TestTC_INT_10_FrontendToCartServiceToRedisPersistenceFlow
--- PASS: TestTC_INT_10_FrontendToCartServiceToRedisPersistenceFlow (4.18s)
=== RUN   TestTC_INT_11_FaultInjection_RedisStopReturnsControlledHTTP500
--- PASS: TestTC_INT_11_FaultInjection_RedisStopReturnsControlledHTTP500 (7.12s)
PASS
ok  	github.com/GoogleCloudPlatform/microservices-demo/tests/integration/s4_flow	15.074s
```

---

# 7. Adecuación de la Verificación (Adequacy)

## 7.1. Cobertura de Interacción (Interaction Coverage)

| Dimensión | Cubierto en Entrega 2 | Total en el Sistema | Alcance |
| :--- | :--- | :--- | :--- |
| **Conectores principales** | 5 (`C0`, `C1`, `C2`, `C3`, `C9`) | 16 (`C0`–`C15`) | **31.25%** (4 subestructuras críticas) |
| **Operaciones gRPC** | 5 (`AddItem`, `GetCart`, `GetQuote`, `ShipOrder`, `ListRecommendations`) | 12 RPCs en `demo.proto` | **41.67%** |
| **Flujos multi-componente** | 2 flujos (`TC-INT-10` éxito, `TC-INT-11` error) | Flujo carrito y checkout | **100%** flujo carrito (`frontend→cart→Redis`) |
| **Pruebas de integración** | 11 casos (`TC-INT-01`..`11`) + 3 experimentos | 14 ejecuciones automatizadas | **100% PASS** nominal |

## 7.2. Experimentos de Detección de Defectos (Fault Detection — Sección 3.5)

| Exp. | Tipo de Defecto | Mutación Introducida | Prueba que Falla (`FAILED`) | Error Obtenido y Reversión |
| :--- | :--- | :--- | :--- | :--- |
| `EXP-MUT-01` | **Interface Drift** | Variable `MUTATE_INTERFACE_` `DRIFT=1`: proveedor retorna `["DRIFT-UNKNOWN-999", ""]`. | `TestEXP_MUT_01_` `InterfaceDriftExperiment` | `rpc error: code = NotFound desc = product "DRIFT-UNKNOWN-999" not in catalog`. Al revertir: **`PASS`**. |
| `EXP-MUT-02` | **Data Boundary** | Variable `MUTATE_DATA_` `BOUNDARY=1`: consumidor estrecha límite a `3` mientras proveedor envía `5`. | `TestEXP_MUT_02_` `DataBoundaryExperiment` | `rpc error: code = InvalidArgument desc = data boundary violated: received 5 > max 3`. Al revertir: **`PASS`**. |
| `EXP-MUT-03` | **Timeout Mismatch** | Variable `MUTATE_TIMEOUT_` `MISMATCH=1`: timeout del cliente reducido a `30ms` (< `120ms` del servidor). | `TestEXP_MUT_03_` `TimeoutMismatchExperiment` | `rpc error: code = DeadlineExceeded desc = context deadline exceeded`. Al revertir: **`PASS`**. |

Resultado consolidado del script con `-RunMutationExperiments`: **3/3 mutantes detectados (`[KILLED]`)**.

---

# 8. Hallazgos y Conclusiones (Findings)

## 8.1. Defectos y Comportamientos de Integración Observados

1. **Formato interno de almacenamiento en Redis (`StackExchange.Redis`):** `RedisCartStore` usa `IDistributedCache`, el cual no almacena un string plano en Redis sino una estructura **Redis Hash** cuya clave es el `userId` y cuyo campo `"data"` contiene los bytes protobuf. Cualquier herramienta externa u oráculo que consulte `GET <userId>` falla con `WRONGTYPE`; es obligatorio usar `HGET <userId> data`.
2. **Propagación de fallos Redis → gRPC → HTTP:** Ante la caída de Redis, `cartservice` no entra en pánico ni deja datos corruptos; convierte cualquier `Exception` de Redis en `StatusCode.FailedPrecondition`, y `frontend` lo traduce correctamente en una página estructurada HTTP 500 (`failed to add to cart`).

## 8.2. Ambigüedades en Contratos Originales

1. **Ausencia de políticas explícitas de timeout:** En el código original de Google (`checkoutservice/main.go` y `frontend/rpc.go`), las llamadas gRPC salientes (`quoteShipping`, `shipOrder`, `getRecommendations`, `insertCart`) no establecen un `context.WithTimeout` propio, delegando el tiempo máximo al contexto HTTP entrante. Una latencia anómala aguas abajo puede retener conexiones indefinidamente si no se configura un deadline explícito.
2. **Falta de validación de límites en `demo.proto`:** El contrato protobuf no especifica el límite de `5` recomendaciones del proveedor ni el recorte a `4` del consumidor, ni la tolerancia a listas vacías; estas reglas residen únicamente en el código fuente y debieron formalizarse como supuestos `(A)` en `contract_recommendation.json`.

## 8.3. Dificultades Técnicas Superadas

1. **Colisión de registro global de `demo.proto` en Go:** Al importar simultáneamente `src/checkoutservice/genproto` y `src/shippingservice/genproto` en un mismo binario de pruebas Go, `protoregistry` falla con `panic: proto: file "demo.proto" is already registered`. Se resolvió ejecutando el binario real compilado de `shippingservice` en un proceso OS separado sobre un socket TCP efímero (`127.0.0.1:<port>`), logrando una integración de red real sin colisión de símbolos.
2. **Orquestación de Testcontainers en Windows:** Se verificó la resolución automática del socket de Docker Desktop (`npipe:////./pipe/docker_engine`) y del contenedor `testcontainers/ryuk` tanto en .NET 10 (`Testcontainers.Redis`) como en Go (`testcontainers-go`), garantizando puertos dinámicos en `127.0.0.1` y limpieza automática sin contenedores huérfanos.
3. **Política de ejecución PowerShell en Windows:** En entornos Windows con `ExecutionPolicy` restringida, la invocación directa `./run_integration_tests.ps1` es bloqueada; se documentó la ejecución estandarizada mediante `powershell -ExecutionPolicy Bypass -File` y su equivalente multiplataforma `run_integration_tests.sh`.
