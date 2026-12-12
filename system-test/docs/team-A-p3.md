---
title: "Calidad de Software — Entrega No. 3"
subtitle: "Verificación funcional a nivel de sistema (Equipo A)"
author: "Universidad Nacional de Colombia · Facultad de Ingeniería · Departamento de Ingeniería de Sistemas e Industrial · 2026"
lang: es
---

# 1. Información del equipo

**Equipo A.** Integrantes:

- Juan Camilo Mora Pulido
- Julián Cipamoncha Rincón
- Alejandra Mendoza Aguilera
- Tania Gissell Quijano González
- Julián David Rivas Sánchez
- Nelson Fernando Ferrucho
- Nicolás Romero Niño

# 2. Sistema de software

**Nombre.** Online Boutique (Google Cloud Platform: microservices-demo).

**Descripción.** Tienda en línea de referencia compuesta por once microservicios y un almacén Redis (Go, C#, Node.js, Python y Java), comunicados por gRPC. Para esta entrega el sistema se trata como una **caja negra desplegada**: el estímulo entra por el frontend (HTTP, `http://localhost:8080`) y los resultados se observan en su frontera (páginas, códigos HTTP y mensajes al sistema externo de correo).

**Repositorio y versión bajo prueba.** Repositorio original: <https://github.com/googlecloudplatform/microservices-demo>. Fork del Equipo A: <https://github.com/Unal-SQ-Team-A/online-boutique>, rama `test/project-delivery-3-v1` (parte de `test/project-delivery-2`, commit base `27fac83`). El código de los servicios no se modifica respecto del original; el manifiesto de release del fork referencia la versión v0.10.7.

**Alcance del despliegue.** Se despliegan los diez servicios necesarios para el flujo de compra y Redis. Se omiten `loadgenerator` (introduciría datos no controlados) y `shoppingassistantservice` (requiere GCP/AlloyDB; el asistente está deshabilitado por defecto). Esta diferencia con producción es un riesgo registrado en la sección 5.3.

# 3. Funcionalidades y requisitos

## 3.1. Descomposición y selección por riesgo

El sistema no publica una especificación formal de requisitos. Los requisitos de esta sección se **reconstruyeron** a partir de la documentación del repositorio, de los atributos de los formularios HTML y del comportamiento observable, por lo que todos se marcan **(A)** (supuesto), como en la Entrega 2. La columna *Fuente* indica de dónde se dedujo cada uno.

| Módulo | Funcionalidad | Requisitos |
|---|---|---|
| Catálogo | F1 Consultar catálogo y producto | FR-01 a FR-03 |
| Carrito | F2 Agregar al carrito | FR-04 a FR-08 |
| Carrito | F3 Ver carrito | FR-09 a FR-12 |
| Carrito | F4 Vaciar carrito | FR-13 |
| Moneda | F5 Cambiar moneda | FR-14 a FR-16 |
| Compra | F6 Realizar pedido | FR-17 a FR-23 |

La selección se justifica por riesgo con los mismos tres criterios de la Entrega 2: impacto (qué pierde el usuario o el negocio), probabilidad de defecto (cálculo, validación o estado compartido entre servicios) y detectabilidad por los niveles inferiores.

| Func. | Impacto | Prob. de defecto | Detectabilidad en niveles inferiores | Justificación |
|---|---|---|---|---|
| F6 Realizar pedido | Alto | Alta | Baja | Mueve dinero; cruza frontend, carrito, catálogo, moneda, envío, pago y correo. En la Entrega 2, C7 y C13 quedaron como riesgo residual sin verificación con componentes reales. |
| F2 Agregar al carrito | Alto | Media | Baja | Primera escritura de estado; la validación de cantidad (1–10) y la sesión cruzan HTTP, gRPC y Redis (S4 de la Entrega 2). |
| F3 Ver carrito | Alto | Media | Baja | Calcula subtotales, envío y total; es el último control del usuario antes de pagar. |
| F5 Cambiar moneda | Medio | Alta | Baja | Conversión numérica sobre todas las páginas; el valor y el redondeo solo se ven integrados (C5, C12 sin verificar en la Entrega 2). |
| F4 Vaciar carrito | Medio | Baja | Media | Transición de estado simple pero necesaria para el modelo de estados del carrito. |
| F1 Consultar catálogo | Medio | Baja | Media | Punto de entrada de toda compra; datos estáticos, pero un fallo afecta todo el recorrido. |

## 3.2. Requisitos funcionales

**F1 — Consultar catálogo y producto**

| ID | Requisito (forma comprobable) | Fuente | Clase |
|---|---|---|---|
| FR-01 | La página principal lista los 9 productos del catálogo, cada uno con su nombre y su precio en la moneda de la sesión (USD por defecto). | README del repositorio («browse products»); `productcatalogservice/products.json`; `templates/home.html` | (A) |
| FR-02 | La página de un producto muestra su nombre, descripción y precio, un selector de cantidad y el botón «Add To Cart». | `templates/product.html` | (A) |
| FR-03 | Si el producto solicitado no existe, el sistema muestra una página de error (código ≥ 400) y no muestra producto ni selector de cantidad. | Comportamiento esperado de una tienda; `handlers.go` (productHandler) | (A) |

**F2 — Agregar al carrito**

| ID | Requisito | Fuente | Clase |
|---|---|---|---|
| FR-04 | Con una cantidad entera entre 1 y 10 (incluidos), el sistema agrega el producto, redirige a `/cart` y el carrito contiene el producto con esa cantidad. | `validator/validator.go` (`gte=1,lte=10`); `templates/product.html` | (A) |
| FR-05 | Con cantidad fuera de 1–10, no entera, vacía, o sin identificador de producto, el sistema responde 422 con una página de error y el carrito no cambia. | `validator/validator.go`; `handlers.go` (addToCartHandler) | (A) |
| FR-06 | Agregar un producto que ya está en el carrito suma las cantidades; productos distintos ocupan líneas distintas. | Comportamiento observado de `cartservice` | (A) |
| FR-07 | El indicador del encabezado muestra el total de unidades del carrito y desaparece cuando está vacío. | `templates/header.html` | (A) |
| FR-08 | Cada sesión (cookie `shop_session-id`) tiene un carrito propio; otra sesión no lo ve. | `middleware.go` | (A) |

**F3 — Ver carrito**

| ID | Requisito | Fuente | Clase |
|---|---|---|---|
| FR-09 | Cada línea muestra nombre, SKU, cantidad y subtotal = precio unitario × cantidad, en la moneda de la sesión. | `templates/cart.html` | (A) |
| FR-10 | Con productos en el carrito, el envío es de 8.99 USD (convertido a la moneda de la sesión) y el total es la suma de subtotales más el envío. | `shippingservice/quote.go`; `templates/cart.html` | (A) |
| FR-11 | Con el carrito vacío se muestra «Your shopping cart is empty!»; no hay formulario de pago, total ni indicador. | `templates/cart.html` | (A) |
| FR-12 | El carrito persiste entre visitas de la misma sesión. | Cookie con vigencia de 48 h (`main.go`) | (A) |

**F4 — Vaciar carrito**

| ID | Requisito | Fuente | Clase |
|---|---|---|---|
| FR-13 | «Empty Cart» elimina todas las líneas y redirige a la página principal; hacerlo con el carrito vacío no produce error. | `handlers.go` (emptyCartHandler) | (A) |

**F5 — Cambiar moneda**

| ID | Requisito | Fuente | Clase |
|---|---|---|---|
| FR-14 | El usuario puede elegir USD, EUR, JPY, GBP, TRY o CAD; la elección se aplica a todos los precios (catálogo, producto, carrito, envío y total) y persiste en la sesión. | `main.go` (`whitelistedCurrencies`); `templates/header.html` | (A) |
| FR-15 | Un precio en la moneda M es el precio en USD convertido con las tasas publicadas (USD→EUR→M), con dos decimales y tolerancia de ±0.01 por operación. | `currencyservice/data/currency_conversion.json` | (A) |
| FR-16 | Un código que no está entre los ofrecidos (inválido, vacío, en minúscula o ISO válido pero no ofrecido) se rechaza con 422 y la moneda no cambia. | `validator/validator.go`; lista ofrecida en la interfaz | (A) |

**F6 — Realizar pedido**

| ID | Requisito | Fuente | Clase |
|---|---|---|---|
| FR-17 | Con carrito no vacío y datos válidos, el sistema muestra «Your order is complete!» con número de confirmación, número de seguimiento y total pagado = subtotales + envío, en la moneda de la sesión. | `templates/order.html` | (A) |
| FR-18 | Tras un pedido exitoso el carrito queda vacío. | `checkoutservice/main.go` | (A) |
| FR-19 | Los campos del formulario deben cumplir las restricciones que el propio formulario declara (correo con formato válido; calle, ciudad, estado y país no vacíos; código postal de 4–5 dígitos; tarjeta de 16 dígitos con dígito verificador válido; mes 1–12; año; CVV de 3 dígitos). Si no las cumplen, el servidor responde 422, no hay pedido y el carrito no cambia. | Atributos `required`/`pattern` de `templates/cart.html`; `validator/validator.go` | (A) |
| FR-20 | Solo se aceptan tarjetas Visa y MasterCard no vencidas (vence al final del mes indicado). Otra marca o una tarjeta vencida se rechaza con un mensaje que lo indica; no hay pedido y el carrito no cambia. | `paymentservice/charge.js` | (A) |
| FR-21 | Un pedido exitoso envía exactamente una confirmación al correo indicado; un pedido rechazado no envía ninguna. | `templates/order.html`; `checkoutservice/main.go` | (A) |
| FR-22 | Un pedido con el carrito vacío se rechaza y no genera confirmación. | Regla de negocio razonable; `templates/cart.html` oculta el formulario | (A) |
| FR-23 | El selector de mes de vencimiento muestra los doce meses con el nombre que corresponde a su valor. | `templates/cart.html` | (A) |

**Nota sobre los supuestos.** FR-03, FR-16, FR-19 (CVV y código postal), FR-22 y FR-23 formulan expectativas que la documentación no fija. Se incluyen a propósito: son requisitos *razonables* que el sistema podría incumplir, y lo que resulte se reporta en la sección 7 como defecto o como problema de los requisitos, según el caso.

# 4. Diseño de pruebas

## 4.1. Derivación

Cada requisito se reformuló como propiedad observable (columna *Resultado esperado*) y se eligió la técnica según sus condiciones. Siguiendo la práctica recomendada, la amplitud se verifica por la interfaz HTTP del sistema (la misma que usa el navegador: rápida y estable) y la interfaz de usuario se reserva para tres escenarios representativos.

| Técnica | Dónde se aplica |
|---|---|
| Partición de equivalencia | Cantidad (válida / no numérica), código de moneda (ofrecido / ISO no ofrecido / inválido), campos del formulario de pago, producto existente / inexistente |
| Análisis de valores límite | Cantidad 0, 1, 10, 11; mes 12 y 13; código postal de 3 dígitos; CVV de 2 dígitos y «000»; vencimiento: mes anterior y mes actual |
| Transición de estados | Carrito: *Vacío → Con productos → Pedido → Vacío*, con las transiciones inválidas (pago con carrito vacío) y las no cambiantes (vaciar un carrito vacío; fallo de pago) |
| Tabla de decisión | Aceptación del pago: marca (Visa, MasterCard, AmEx) × vigencia (vencida, mes actual) |
| Escenarios encadenados | TC-SYS-42 (HTTP), TC-SYS-44 y TC-SYS-45 (UI): encadenan catálogo, carrito, moneda, vaciado y pedido, con curso principal, excepción y recuperación |
| Adivinanza de errores | TC-SYS-10 (acumulación sin tope), TC-SYS-36 y 37 (límites válidos del formulario) |

| Estado del carrito | Evento | Estado siguiente | Caso |
|---|---|---|---|
| Vacío | agregar | Con productos | TC-SYS-04, 05 |
| Con productos | agregar | Con productos (acumula) | TC-SYS-09, 10 |
| Con productos | vaciar | Vacío | TC-SYS-17 |
| Vacío | vaciar | Vacío | TC-SYS-18 |
| Con productos | pedido exitoso | Vacío | TC-SYS-25 |
| Con productos | pedido rechazado | Con productos (sin cambios) | TC-SYS-29 a 35, 38, 39, 42 |
| Vacío | pedido | **Transición inválida** | TC-SYS-41 |

## 4.2. Casos de prueba

Cada caso se identifica por `TC-SYS-nn`; el identificador aparece en el comentario y en el `id` de parametrización de su prueba automatizada, y cada prueba lleva la marca `@pytest.mark.fr(...)` con los requisitos que verifica. Las cantidades de los carritos y los datos de pago son sintéticos.

| ID | Func. | Requisitos | Técnica | Entradas | Resultado esperado |
|------------|----|--------|----------|----------------------|----------------------|
| TC-SYS-01 | F1 | FR-01 | Partición (válida) | Abrir la página principal con una sesión nueva | Se muestran los 9 productos, cada uno con su nombre y su precio en USD |
| TC-SYS-02 | F1 | FR-02 | Partición (válida) | Abrir la página de cada uno de los 9 productos | Nombre, descripción, precio en USD, selector de cantidad y botón «Add To Cart» |
| TC-SYS-03 | F1 | FR-03 | Partición (inválida) | Abrir un producto inexistente (UNKNOWN000) | Página de error, sin selector de cantidad |
| TC-SYS-04/05 | F2 | FR-04, FR-07 | Valores límite (1 y 10) | Agregar Sunglasses (OLJCESPC7Z) en cantidad 1 y en cantidad 10 | El carrito contiene esa cantidad y el indicador del carrito coincide |
| TC-SYS-06/07/08 | F2 | FR-05 | Valores límite e inválidas | Cantidad 0, 11 y «abc» | Se rechaza con mensaje de error; el carrito sigue vacío |
| TC-SYS-09 | F2 | FR-06, FR-07 | Transición de estados | Agregar 2 y luego 3 del mismo producto | Una sola línea con cantidad 5; indicador 5 |
| TC-SYS-10 | F2 | FR-06 | Adivinanza de errores | Mug ×10 y luego Mug ×10 | Una línea con 20 unidades (la acumulación no tiene tope especificado) |
| TC-SYS-11 | F2 | FR-08 | Partición (válida) | Dos sesiones distintas; solo una agrega Watch | La otra sesión ve su carrito vacío |
| TC-SYS-12 | F3 | FR-09 | Partición (válida) | Tank Top ×3 y abrir el carrito | Nombre, referencia, cantidad 3 y subtotal = 3 × 18.99 USD (±0.01) |
| TC-SYS-13 | F3 | FR-10 | Regla de negocio | Sunglasses ×2 y Watch ×1 | Envío de 8.99 USD; total = suma de subtotales + envío |
| TC-SYS-14 | F3 | FR-11 | Transición de estados | Abrir el carrito con una sesión nueva | Mensaje «Your shopping cart is empty!», sin formulario, total ni indicador |
| TC-SYS-15 | F3 | FR-12 | Transición de estados | Agregar Mug ×4 y volver a entrar con la misma sesión | El carrito conserva Mug ×4 |
| TC-SYS-16 | F3 | FR-09, FR-10, FR-14 | Escenario encadenado (carrito → moneda) | Mug ×2 y Sunglasses ×1; luego cambiar la moneda a JPY | Subtotales, envío y total en JPY según las tasas publicadas |
| TC-SYS-17 | F4 | FR-13, FR-07 | Transición de estados | Vaciar un carrito con 2 productos | Vuelve a la página principal; carrito vacío; indicador 0 |
| TC-SYS-18 | F4 | FR-13 | Transición (vacío → vacío) | Vaciar un carrito que ya está vacío | Sin error; el carrito sigue vacío |
| TC-SYS-19/20/21 | F5 | FR-14, FR-15 | Partición (monedas ofrecidas) | Elegir USD, EUR y JPY; revisar catálogo, producto y carrito | Todos los precios en la moneda elegida (símbolo y valor según la tasa publicada, ±0.01); la elección se mantiene |
| TC-SYS-22/23/24 | F5 | FR-16 | Partición (inválidas) | Código «XYZ», vacío y «AUD» (código ISO válido pero no ofrecido) | Se rechaza con mensaje de error; la moneda no cambia (sigue en USD) |
| TC-SYS-25 | F6 | FR-17, FR-18 | Escenario (curso principal) | Sunglasses ×2 y Mug ×1; pedido con datos válidos y tarjeta Visa | «Your order is complete!»; números de confirmación y seguimiento; total pagado = suma + envío; carrito vacío |
| TC-SYS-26 | F6 | FR-17, FR-20 | Tabla de decisión | Pedido con MasterCard 5555555555554444 | Pedido completo |
| TC-SYS-27 | F6 | FR-17, FR-14, FR-15 | Escenario encadenado (moneda → carrito → pedido) | Moneda EUR, mismo carrito y pedido | Total pagado en EUR = suma convertida + envío convertido |
| TC-SYS-28 | F6 | FR-21 | Interacción externa | Pedido válido con un correo único | El servicio de correo registra exactamente una solicitud de confirmación para ese correo |
| TC-SYS-29 a 35 | F6 | FR-19 | Partición y valores límite | Un campo inválido por caso y el resto válido: correo «plainaddress»; calle vacía; código postal «123»; mes 13; tarjeta sin dígito verificador válido; CVV «12»; año vacío | Se rechaza con mensaje de error; no se crea el pedido; el carrito queda intacto |
| TC-SYS-36/37 | F6 | FR-19 | Valores límite (válidos) | Mes 12; CVV «000» | Pedido completo |
| TC-SYS-38 | F6 | FR-20 | Tabla de decisión (marca) | Tarjeta American Express 378282246310005 (número válido) | Error que indica «VISA or MasterCard»; sin pedido; carrito intacto |
| TC-SYS-39/40 | F6 | FR-20 | Tabla de decisión (vigencia) y límite | Vencimiento en el mes anterior y en el mes actual | Rechazada con «expired» (sin pedido y con carrito intacto) y aceptada, respectivamente |
| TC-SYS-41 | F6 | FR-22 | Transición inválida | Intentar hacer el pedido con el carrito vacío y datos válidos | Se rechaza y no se crea ningún pedido |
| TC-SYS-42 | F2–F6 | FR-04, FR-10, FR-14, FR-17, FR-18, FR-20 | Escenario encadenado 1 (solicitudes HTTP) | Moneda GBP; Watch ×1 y Mug ×3; pago con American Express (falla); revisar el carrito; pago con Visa | El primer pago falla con el carrito intacto y el total en GBP; el segundo completa el pedido con el total en GBP y deja el carrito vacío |
| TC-SYS-43 | F6 | FR-23 | Partición (presentación) | Revisar las opciones del selector de mes de vencimiento | Los valores 1 a 12 se muestran como January a December |
| TC-SYS-44 | F1–F3, F6 | FR-01, FR-02, FR-04, FR-07, FR-09, FR-10, FR-17, FR-18, FR-21 | Escenario U1 (principal, navegador) | Página principal → producto Sunglasses → cantidad 2 → carrito → «Place Order» → nueva visita | Catálogo completo; carrito y total correctos; pedido completo; indicador en 0 en la nueva visita |
| TC-SYS-45 | F4–F6 | FR-04, FR-13, FR-14, FR-15, FR-17, FR-18, FR-20 | Escenario U2 encadenado (navegador, error y recuperación) | EUR → Mug y Watch → vaciar → Tank Top ×3 → tarjeta vencida (error) → carrito intacto → tarjeta vigente | Error «expired»; carrito intacto en EUR; pedido final con el total en EUR |
| TC-SYS-46 | F6 | FR-20 | Escenario U3 (excepción, navegador) | Mug ×1 con tarjeta Discover y «Place Order» | Página de error con «VISA or MasterCard»; sin pedido |
| TC-SYS-47 | F6 | FR-23 | Partición (presentación, navegador) | Abrir el carrito con un producto y revisar la opción de valor 12 del mes de vencimiento | La opción muestra «December» |


# 5. Implementación y ejecución

## 5.1. Herramientas

| Herramienta | Uso |
|---|---|
| Docker Compose (`system-test/docker-compose.yml`) | Despliegue del sistema completo desde el código del fork, con un solo comando |
| Python 3.12+, pytest 8.3.4 | Ejecutor de pruebas, marcas `fr` y veredictos |
| requests 2.32.3, beautifulsoup4 4.12.3 | Capa HTTP de las pruebas y lectura de las páginas observadas |
| Selenium 4.27.1 + Google Chrome (headless) | Escenarios por la interfaz de usuario (Selenium Manager obtiene el driver) |

Estructura (`system-test/`): `conftest.py` (entorno, criterio de entrada, oráculos independientes, trazabilidad), `pages.py` (Page Object), `test_catalog_and_cart.py`, `test_currency.py`, `test_checkout.py` (capa HTTP) y `test_ui_scenarios.py` (Selenium).

## 5.2. Comando de ejecución

Desde la raíz del repositorio (despliega, ejecuta, guarda evidencia en `system-test/reports/` y elimina el entorno):

```bash
./system-test/run_system_tests.sh
```

Equivale a: `docker compose -f system-test/docker-compose.yml up -d --build`, `pytest -v --junitxml=reports/junit.xml` y `docker compose ... down -v`.

## 5.3. Entorno y control de los datos de prueba

- **Criterio de entrada.** Antes de cualquier prueba se espera, por condición observable y con tope de 120 s, a que el frontend responda 200. Si no responde, todas las pruebas se reportan **INCONCLUSAS** (no como fallos del sistema). La corrida en seco sin el sistema desplegado produjo todas las pruebas inconclusas (47 en la suite actual, tras esperar los 120 s) y la matriz de trazabilidad completa.
- **Aislamiento.** Cada prueba usa una sesión nueva (cookie `shop_session-id` propia) y por tanto un carrito propio en Redis; ninguna prueba depende de los datos de otra y pueden ejecutarse en cualquier orden.
- **Datos fijos.** Catálogo (9 productos) y tasas de cambio vienen empaquetados en las imágenes; los oráculos de precio los calculan de forma independiente (`conftest.py`), no los leen del sistema. El redondeo no está especificado: se tolera ±0.01 por operación.
- **Datos variables.** Las vigencias de tarjeta se calculan respecto de la fecha UTC actual (zona del contenedor de pago); los correos de pedido son únicos por prueba (UUID), de modo que el registro del servicio de correo se consulta por dirección.
- **Restauración.** El script ejecuta `down -v` al inicio y al final: Redis no conserva estado entre corridas.
- **Sistema externo (correo).** El servicio de correo del despliegue es el sustituto original (modo *dummy*) y registra cada solicitud recibida; ese registro es el punto de observación de FR-21. Si el registro no es legible, esas pruebas quedan inconclusas.
- **Diferencias con producción (riesgos).** Sin `loadgenerator` ni asistente de compras; un solo nodo (Docker Compose en lugar de Kubernetes); servicio de correo simulado y pago simulado (siempre «cobra»); sin balanceo ni TLS; navegador headless con estrategia de carga *eager* (no espera fuentes/CSS de CDN).
- **Esperas.** El Page Object espera por condición observable (URL, elemento, símbolo de moneda tras recargar); no hay esperas de tiempo fijo.

## 5.4. Evidencia de ejecución

Comando: `FRONTEND_PORT=18080 BASE_URL=http://localhost:18080 ./system-test/run_system_tests.sh --deploy --install-deps`. Entorno: Docker 29.10.1 (Compose v5.1.3), Python 3.14.4, Google Chrome 158.0.8127.107, Linux 7.0. Resultado final de pytest:

```
======================== 7 failed, 40 passed in 29.09s =========================
```

Evidencia cruda en `system-test/reports/`: `run.log` (despliegue y pruebas), `junit.xml`, `traceability.csv`, `system-logs.txt`. `run.log`, `junit.xml` y `system-logs.txt` son de esa última ejecución (47 pruebas recolectadas, sin cambios de código entre ella y el commit que la contiene; `system-logs.txt` se verificó contra el `run.log`: mismo intervalo de tiempo y mismos números de confirmación). `traceability.csv` fue sobrescrito después por una corrida en seco sin sistema (todo INCONCLUSIVE) y se **reconstruyó desde `junit.xml`** y los marcadores `fr` del código; coincide con la sección `traceability` del `run.log` en los 23 requisitos (72 PASS, 7 FAIL); las corridas 1 a 3 descritas abajo son previas y su log no se conserva, solo su descripción.

**Corridas realizadas (todas con el mismo código de `src/`).**

1. *Corrida inválida (descartada): 1 PASS, 46 FAIL.* El puerto 8080 del equipo anfitrión estaba ocupado por otra aplicación ajena (nginx, «RentaCol»). Compose no pudo publicar el frontend (`bind: address already in use`) y las pruebas golpearon esa aplicación (405 en todos los POST). El criterio de entrada la dio por disponible porque respondía 200. Es un problema del **entorno y del criterio de entrada**, no del sistema.
2. *Correcciones de entorno:* el puerto publicado es ahora configurable (`FRONTEND_PORT`, por defecto 8080) y la sonda de entrada exige además que la página contenga «Online Boutique», de modo que una aplicación ajena produce INCONCLUSO y no fallos.
3. *Corrida 2: 39 PASS, 8 FAIL.* Un fallo adicional (TC-SYS-45/U2) era un defecto de la prueba: `HomePage.price_of` subía dos niveles en el DOM (`../..`), llegaba a la fila de productos y devolvía el precio del primero (Sunglasses) en vez del del producto pedido. Se corrigió con `ancestor::div[contains(@class,'hot-product-card')]`. TC-SYS-44 pasaba antes solo porque consulta el primer producto.
4. *Corrida 3: 40 PASS, 7 FAIL* (33.65 s), los siete por defectos del sistema (sección 7).
5. *Corrida 4 (final, la que documenta `reports/`): 40 PASS, 7 FAIL* (29.09 s), idéntica a la corrida 3 en veredictos y en las pruebas que fallan.

**Cambios de las pruebas en esta entrega.** `conftest.py`: espera hasta `READY_TIMEOUT` (120 s) sondeando `GET /` y marca INCONCLUSO solo si nunca responde (la espera ya existía con tope de 180 s; se redujo a 120 s y se endureció la sonda). `test_currency.py` (EUR, TC-SYS-20): el precio no puede ser igual al de USD. Nueva prueba Selenium TC-SYS-47 (mes 12 = «December»). `run_system_tests.sh`: acepta `--deploy` y `--install-deps` (ya eran el comportamiento por omisión) y registra todo en `reports/run.log`.

**Traza (sección `traceability` de pytest):**

```
FR-01 2 PASS | FR-02 2 PASS | FR-03 1 PASS | FR-04 5 PASS | FR-05 3 PASS | FR-06 2 PASS
FR-07 5 PASS | FR-08 1 PASS | FR-09 3 PASS | FR-10 4 PASS | FR-11 1 PASS | FR-12 1 PASS
FR-13 3 PASS | FR-14 7 PASS | FR-15 5 PASS | FR-16 3: 2 PASS, 1 FAIL | FR-17 6 PASS
FR-18 4 PASS | FR-19 9: 6 PASS, 3 FAIL | FR-20 7 PASS | FR-21 2 PASS | FR-22 1 FAIL
FR-23 2 FAIL
```

> **Pendiente:** la captura de pantalla de un escenario de UI no se generó en esta corrida.

# 6. Adecuación

## 6.1. Matriz de trazabilidad (requisito → pruebas → veredictos)

Fuente: `reports/traceability.csv` de la corrida descrita en 5.4 (47 pruebas: 40 PASS, 7 FAIL, 0 INCONCLUSIVE).

| Requisito | Pruebas | Veredictos | Casos que fallan |
|---|---|---|---|
| FR-01 | 2 | 2 PASS | — |
| FR-02 | 2 | 2 PASS | — |
| FR-03 | 1 | 1 PASS | — |
| FR-04 | 5 | 5 PASS | — |
| FR-05 | 3 | 3 PASS | — |
| FR-06 | 2 | 2 PASS | — |
| FR-07 | 5 | 5 PASS | — |
| FR-08 | 1 | 1 PASS | — |
| FR-09 | 3 | 3 PASS | — |
| FR-10 | 4 | 4 PASS | — |
| FR-11 | 1 | 1 PASS | — |
| FR-12 | 1 | 1 PASS | — |
| FR-13 | 3 | 3 PASS | — |
| FR-14 | 7 | 7 PASS | — |
| FR-15 | 5 | 5 PASS | — |
| FR-16 | 3 | 2 PASS, 1 FAIL | TC-SYS-24 |
| FR-17 | 6 | 6 PASS | — |
| FR-18 | 4 | 4 PASS | — |
| FR-19 | 9 | 6 PASS, 3 FAIL | TC-SYS-31, 34, 37 |
| FR-20 | 7 | 7 PASS | — |
| FR-21 | 2 | 2 PASS | — |
| FR-22 | 1 | 1 FAIL | TC-SYS-41 |
| FR-23 | 2 | 2 FAIL | TC-SYS-43, 47 (UI) |

La fila FR-23 cuenta TC-SYS-43 (HTTP) y TC-SYS-47 (Selenium); ambas fallan por el mismo defecto (H-01). TC-SYS-47 se agregó en esta corrida.

## 6.2. Requisitos sin verificar y límites

Se analizará, a partir de la matriz: (a) los requisitos con una sola prueba o solo con pruebas de UI; (b) lo que los requisitos no dicen y por tanto no se verifica (orden de listas, productos recomendados, anuncios, topes de acumulación, formato de los mensajes de error); (c) lo que queda fuera del alcance (rendimiento, seguridad, concurrencia entre sesiones, `loadgenerator`, asistente de compras); (d) la diferencia entre cobertura de extensión y solidez de las comprobaciones, con la tolerancia de ±0.01 como límite explícito del oráculo de precios.

# 7. Hallazgos

Resultado de la corrida final (5.4). Los cinco defectos siguientes (siete pruebas en FAIL) están **confirmados** y se dejaron fallando a propósito; no se modificó `src/`.

| Ref. | Defecto | Requisito | Casos | Esperado | Observado |
|---|---|---|---|---|---|
| D-01 (H-01) | El selector de mes de vencimiento rotula el mes 12 como «January» | FR-23 | TC-SYS-43, TC-SYS-47 | `value="12"` → «December» | `{'12': 'January'}` (los otros 11 meses son correctos) |
| D-02 (H-03) | La moneda `AUD` (ISO válida, no ofrecida) se acepta | FR-16 | TC-SYS-24 | 422 y moneda sin cambio | `POST /setCurrency` con `AUD` responde 302 |
| D-03 (H-04) | El servidor no impone el patrón del código postal ni del CVV | FR-19 | TC-SYS-31, TC-SYS-34 | 422 con código postal «123» y CVV «12» | Ambos se aceptan (la restricción solo existe en el formulario HTML) |
| D-04 (H-05) | Un CVV «000» se rechaza | FR-19 | TC-SYS-37 | Pedido completo | 422 (el validador trata 0 como ausente) |
| D-05 (H-06) | Un pedido con el carrito vacío se completa | FR-22 | TC-SYS-41 | Rechazo y sin pedido | «Your order is complete!» con confirmación, seguimiento y total 0.00 |

D-03 agrupa dos casos con el mismo origen (falta de validación en el servidor). Las pruebas que cubrían D-01 a D-05 fallan por el sistema, no por selectores ni entorno.

**Hipótesis descartadas o no demostradas por esta corrida.**

| Ref. | Sospecha | Resultado |
|---|---|---|
| H-02 | Un producto inexistente responde 500 en lugar de 404 | TC-SYS-03 **pasa** (error con código ≥ 400). La prueba no distingue 404 de 500; el código exacto no se verificó. |
| H-07 | La acumulación no tiene tope | TC-SYS-10 **pasa**: 20 unidades en una línea. El comportamiento existe, pero ningún requisito lo prohíbe: es un problema de los requisitos, no un defecto. |
| H-08 | Compensación si falla el envío tras el cobro | Los fallos de pago dejan el carrito intacto y sin correo (TC-SYS-38, 39, 42 pasan). Un fallo del envío después del cobro no se provocó: sigue sin verificar. |

Los problemas de los requisitos se derivan de los supuestos marcados (A): requisitos que la documentación no fija y que el sistema satisface, incumple o cumple de forma ambigua (p. ej. el tope de acumulación, el código HTTP exacto de FR-03).
