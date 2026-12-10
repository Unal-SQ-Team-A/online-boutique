---
title: "Calidad de Software — Entrega No. 3"
subtitle: "Verificación Funcional a Nivel de Sistema (Project Delivery 3 - team-A-p3)"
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
- **Descripción:** Plataforma de comercio electrónico distribuida que ofrece exploración de catálogo de productos, selección y conversión de divisas, gestión de carrito de compras, recomendaciones de productos y procesamiento de órdenes y pagos a través de una interfaz web unificada.
- **Repositorio remoto y trazabilidad de versión:**
  - Repositorio base: `https://github.com/googlecloudplatform/microservices-demo`
  - Fork Equipo A: `https://github.com/Unal-SQ-Team-A/online-boutique.git`
  - Rama bajo prueba: `test/project-delivery-3`
- **Frontera del sistema bajo prueba (caja negra):**
  - **Punto de entrada único:** `http://localhost:8080` (interfaz web HTML y endpoints HTTP de formulario).
  - **Puntos de observación:** Códigos de estado HTTP, encabezados de redirección, respuestas HTML y efectos visibles en el DOM del navegador.
  - **Restricción de caja negra:** Los componentes internos del despliegue no son inspeccionados ni consultados para decidir ningún veredicto.

![Frontera del sistema desplegado Online Boutique (caja negra)](black-box-boundary.png){ width=100% }

---

# 3. Funcionalidades y Requisitos (Functionalities and Requirements)

## 3.1. Selección de Funcionalidades Justificada por Riesgo

Se seleccionaron cinco funcionalidades críticas de negocio (`F1`–`F5`) que cubren el recorrido completo de compra de un usuario final. Al igual que en las entregas anteriores, la priorización se fundamenta en tres criterios explícitos:

- **Impacto:** Qué pierde el usuario o la tienda si la funcionalidad falla.
- **Probabilidad de falla:** Complejidad por cálculos aritméticos, validaciones de entrada o coordinación de flujo completo.
- **Facilidad de detección en entregas anteriores:** Si las pruebas de componente (Entrega 1) o de integración (Entrega 2) cubrieron o dejaron pendiente el flujo de extremo a extremo.

| ID | Funcionalidad | Justificación por riesgo (Impacto / Probabilidad / Entregas previas) | Nivel de riesgo | Requisitos |
| :--- | :--- | :--- | :--- | :--- |
| `F4` | Procesamiento de pedido y pago | Impacto financiero directo; involucra validaciones de formulario, vigencia y marca de tarjeta. En la Entrega 2 el flujo completo de cobro quedó pendiente de verificación integral de extremo a extremo. | **Muy alto** | `FR-06`, `FR-07` |
| `F3` | Gestión del carrito de compras | Alta frecuencia de uso; concentra reglas de cantidades límite, acumulación de unidades, aislamiento de sesión y cálculo de totales. | **Alto** | `FR-04`, `FR-05` |
| `F2` | Selección y conversión de divisa | Todos los precios del catálogo, carrito y cobro dependen de la divisa activa y de su persistencia en sesión. | **Medio-alto** | `FR-03` |
| `F1` | Exploración del catálogo | Puerta de entrada obligatoria de cualquier compra; aunque los datos base son estables, errores ante rutas inválidas afectan la experiencia. | **Medio** | `FR-01`, `FR-02` |
| `F5` | Recomendaciones de productos | Complementa el descubrimiento de productos; debe sugerir artículos sin interrumpir la vista principal ni mostrarse ante recursos inexistentes. | **Medio-bajo** | `FR-08` |

## 3.2. Requisitos Funcionales Verificables — Supuestos (A)

Dado que el repositorio original no incluye una especificación formal SRS con requisitos numerados de sistema, los siguientes requisitos se reconstruyen a partir del comportamiento esperado en la frontera HTTP/UI del sistema y se marcan explícitamente como **Supuestos (A)**:

| ID | Clasificación / Fuente | Requisito funcional verificable |
| :--- | :--- | :--- |
| `FR-01` | **Supuesto (A)** — Comportamiento observado en la frontera (`/`, `/product/<id>`) | El sistema debe mostrar el listado de productos del catálogo en `/` (HTTP 200) y el detalle completo (título, precio, descripción y formulario de adición al carrito) al consultar un identificador válido en `/product/<id>` (HTTP 200). |
| `FR-02` | **Supuesto (A)** — Manejo esperado de recursos inexistentes en la frontera HTTP | Al solicitar un identificador de producto inexistente en `/product/<id>`, el sistema debe responder con un error controlado de cliente (`404` / `4xx`) sin provocar caída ni error `5xx`. |
| `FR-03` | **Supuesto (A)** — Selector de divisa y endpoint `POST /setCurrency` | Al enviar una divisa soportada en el selector (`USD`, `EUR`, `JPY`, `GBP`, `TRY`, `CAD`) mediante `POST /setCurrency`, el sistema debe persistirla en la sesión y reflejar los símbolos y montos convertidos en `/` y `/cart`. Ante un código inválido, vacío o no ofrecido por el selector (`XYZ`, `""`, `AUD`), debe rechazarlo (`4xx`) sin romper la sesión vigente ni retornar `500`. |
| `FR-04` | **Supuesto (A)** — Formulario de producto, sesiones y aritmética de `/cart` | El sistema debe permitir agregar un producto válido con cantidades enteras en `{1..10}` mediante `POST /cart`, acumulando la cantidad en una sola línea al repetir el mismo producto, manteniendo el carrito aislado por sesión, y mostrando en `/cart` el subtotal (`precio × cantidad`), el envío (`$8.99 USD` o su conversión) y el total (`subtotales + envío`) con tolerancia `±0.01`. |
| `FR-05` | **Supuesto (A)** — Validación de cantidades y transición `POST /cart/empty` | El sistema debe rechazar cantidades fuera del rango permitido (`0`, `-1`, `11`) en `POST /cart` (`4xx`) sin alterar el carrito; al ejecutar `POST /cart/empty` (`Empty Cart`) debe transicionar el carrito de `Con Ítems` a `Vacío`, y hacerlo sobre un carrito ya `Vacío` no debe producir error. |
| `FR-06` | **Supuesto (A)** — Flujo de checkout válido en `POST /cart/checkout` | Con carrito `Con Ítems`, dirección completa y tarjeta **Visa** o **MasterCard** vigente (mes actual o futuro), `POST /cart/checkout` debe aceptar los límites válidos del formulario (`mes="12"`, `CVV="000"`), confirmar la orden (`Your order is complete!`, `Confirmation #`, `Tracking #`, `Total Paid`) y vaciar el carrito. |
| `FR-07` | **Supuesto (A)** — Cursos de excepción en `POST /cart/checkout` | El sistema debe rechazar `POST /cart/checkout` cuando el carrito está `Vacío` (sin generar orden), cuando se envía una marca no aceptada (**American Express**, **Discover**), una tarjeta vencida (mes anterior o año pasado) o campos fuera de formato (`zip_code="123"`, `CVV="12"`, `mes="13"`, `email=""`), mostrando error en la frontera y conservando los ítems del carrito. |
| `FR-08` | **Supuesto (A)** — Sección de recomendaciones en la vista de producto | En la vista de un producto válido (`/product/<id>`), el sistema debe presentar la sección `You May Also Like` con productos sugeridos sin interrumpir la vista; ante un producto inexistente no debe renderizar recomendaciones. |

---

# 4. Diseño de Pruebas (Test Design)

La verificación de amplitud se realiza sobre el punto de entrada HTTP (`test_catalog_currency.py` y `test_cart_checkout.py`), mientras que los flujos representativos End-to-End se automatizan sobre la interfaz de usuario con Selenium (`test_ui_scenarios.py`).

## 4.1. Matriz de Casos de Prueba (HTTP y UI)

| ID | Func. | Req. | Técnica | Entradas exactas | Resultado esperado |
| :--- | :--- | :--- | :--- | :------------------ | :------------------ |
| `TC-SYS-01` | `F1` | `FR-01` | Partición (válida) | `GET /` en sesión limpia | HTTP `200`; exactamente `9` tarjetas `.hot-product-card` con nombre, precio y enlace `/product/<id>`. |
| `TC-SYS-02` | `F1` | `FR-01` | Partición (válida) | `GET /product/<id>` (`valid_product_id` descubierto en `/`) | HTTP `200`; título, precio, descripción y formulario `POST /cart`. |
| `TC-SYS-03` | `F1` | `FR-02` | Partición (inválida) | `GET /product/` + `ID_INEXISTENTE_999` | Error controlado `404` / `4xx` sin respuesta `5xx` ni caída. |
| `TC-SYS-04` | `F2` | `FR-03` | Partición (válida) | `POST /setCurrency` con `currency_code` $\in$ `{EUR, JPY, GBP, CAD, USD}` | Respuesta `200`/`302`/`303`; en `GET /` persiste la selección y los precios inician con `€`, `¥`, `£` o `$`. |
| `TC-SYS-05` | `F2` | `FR-03` | Partición (inválida) | `POST /setCurrency` con `currency_code="XYZ"` | Rechazo `4xx` sin `500`; `GET /` posterior retorna `200` manteniendo `USD`. |
| `TC-SYS-16` | `F2` | `FR-03` | Partición (válida `TRY` e inválidas `""`, `AUD`) | (1) `POST /setCurrency` con `TRY` y revisar `/` y `/cart`; (2) `POST /setCurrency` con `""` y `"AUD"` | (1) Precios en `/` y total en `/cart` con símbolo de lira turca (`TRY`); (2) rechazo `4xx` para `""` y `"AUD"`. |
| `TC-SYS-06` | `F3` | `FR-04` | BVA (límite inferior válido) + persistencia | `POST /cart` con `product_id` válido y `quantity="1"`, luego `GET /` y `GET /cart` | Respuesta `200`/`302`/`303`; el badge `1` persiste en `GET /` y en `GET /cart` aparece `Quantity: 1`. |
| `TC-SYS-07` | `F3` | `FR-04` | BVA (límite superior UI válido) | `POST /cart` con `product_id` válido y `quantity="10"` | Respuesta `200`/`302`/`303`; en `GET /cart` el contador marca `10` y aparece `Quantity: 10`. |
| `TC-SYS-08` | `F3` | `FR-05` | BVA / EP (entradas inválidas) | `POST /cart` con `quantity="0"`, `"-1"` y `"abc"` | Rechazo `4xx`; `GET /cart` permanece vacío (`Your shopping cart is empty!`). |
| `TC-SYS-14` | `F3` | `FR-04`, `FR-05` | BVA (límite superior inválido) | `POST /cart` con `product_id` válido y `quantity="11"` | Rechazo `4xx` por encima del máximo `10`; `GET /cart` permanece vacío. |
| `TC-SYS-17` | `F3` | `FR-04` | Transición de estados (acumulación) | Agregar mismo producto: `2` + `3`, y `10` + `10` | Una sola fila `.cart-summary-item-row` con `Quantity: 5` y `Quantity: 20` respectivamente. |
| `TC-SYS-18` | `F3` | `FR-04` | Partición (aislamiento de sesión) | Dos sesiones `session_a` y `session_b`; solo `session_a` agrega 1 ítem | `session_a` ve el producto en `/cart`; `session_b` ve carrito vacío. |
| `TC-SYS-09` | `F3` | `FR-05` | Transición (`Con Ítems -> Vacío`) | Agregar `quantity="2"`, luego `POST /cart/empty` | `GET /cart` muestra `Your shopping cart is empty!` y desaparece el badge. |
| `TC-SYS-19` | `F3` | `FR-05` | Transición (`Vacío -> Vacío`) | `POST /cart/empty` sobre carrito ya vacío | Respuesta `200`/`302`/`303` sin error; `/cart` sigue vacío y no renderiza `form[action$='/cart/checkout']`. |
| `TC-SYS-20` | `F3` | `FR-04`, `FR-06` | Regla aritmética (envío y total) | Agregar `quantity="2"` y consultar `/cart` en `USD` | `subtotal = unit_price × 2`, `shipping = 8.99` y `total = subtotal + shipping` (`±0.01`). |
| `TC-SYS-10` | `F4` | `FR-06` | Transición (`Con Ítems -> Orden Confirmada`) | `quantity="1"`; `POST /cart/checkout` con `qa.tester@example.com`, `1600 Amphitheatre Parkway`, `94043`, `Mountain View`, `CA`, `United States`, Visa `4432801561520454`, mes `12`, año `año_actual + 1`, CVV `672` | HTTP `200` con `Your order is complete!`, `Confirmation #`, `Tracking #`, `Total Paid`; `/cart` posterior vacío. |
| `TC-SYS-11` | `F4` | `FR-07` | Transición inválida (`Vacío -> Orden`) | `POST /cart/checkout` en sesión vacía con el payload válido de `TC-SYS-10` | Rechazo (`status >= 400`) y ausencia de `Your order is complete!`. |
| `TC-SYS-12` | `F4` | `FR-07` | Excepción + BVA (tarjeta expirada, email vacío) | Carrito con `quantity="1"` + payload de `TC-SYS-10` variando: (1) año `año_actual - 1`; (2) `email=""` | Error (`status >= 400`) sin confirmación; `/cart` conserva el ítem. |
| `TC-SYS-21` | `F4` | `FR-06` | Tabla de decisión (marca válida) | Carrito con `quantity="1"` + MasterCard `5500000000000004` vigente | HTTP `200` con `Your order is complete!`. |
| `TC-SYS-22` | `F4` | `FR-07` | Tabla de decisión (marcas rechazadas) | Carrito con `quantity="1"` + AmEx `378282246310005` y Discover `6011111111111117` | Error (`status >= 400`) sin confirmación; `/cart` conserva el ítem. |
| `TC-SYS-23` | `F4` | `FR-06`, `FR-07` | Tabla de decisión + BVA (vigencia mensual) | Checkout con mes/año actual vs. mes anterior | Mes actual: HTTP `200` (`Your order is complete!`); mes anterior: error `>= 400`. |
| `TC-SYS-24` | `F4` | `FR-06`, `FR-07` | BVA / Partición por campo de formulario | Inválidos: `zip_code="123"`, `CVV="12"`, `mes="13"`, `street_address=""`, `exp_year=""`. Válidos: `mes="12"`, `CVV="000"` | Inválidos rechazados (`>= 400`) conservando carrito; válidos aceptados (`200`). |
| `TC-SYS-13` | `F5` | `FR-08` | Partición (válida) | `GET /product/<id>` (`valid_product_id`) | HTTP `200`; `section.recommendations` visible con al menos un enlace `/product/...`. |
| `TC-SYS-15` | `F5` | `FR-08` | Partición (curso de excepción) | `GET /product/` + `ID_INEXISTENTE_999` | Respuesta HTML sin `section.recommendations` renderizada. |
| `U1` | `F1–F5` | `FR-01, FR-03, FR-04, FR-06, FR-08` | Escenario E2E (curso principal multi-moneda) | UI: `EUR` -> abrir producto -> `You May Also Like` -> `quantity=2` -> checkout válido (`u1.buyer@example.com`, Visa, `año_actual + 1`) | Confirmación `Your order is complete!` + `Confirmation #` y contador en `0`. |
| `U2` | `F1, F3, F4` | `FR-01, FR-04, FR-05, FR-07` | Escenario E2E (excepción y vaciado) | UI: abrir producto -> `quantity=1` -> checkout con tarjeta vencida -> volver a `/cart` -> `Empty Cart` | Error visible (`Uh, oh!`), ítem preservado (`cart_count == 1`), y carrito vacío tras `Empty Cart`. |
| `U3` | `F1, F3, F4` | `FR-01, FR-04, FR-07` | Escenario E2E (marca no aceptada) | UI: abrir producto -> `quantity=1` -> checkout con Discover `6011111111111117` | Página de error visible (`Uh, oh!`) y ausencia de confirmación de orden. |

## 4.2. Modelo de Transición de Estados del Carrito y Orden

El comportamiento observable del carrito y la orden en la frontera HTTP/UI sigue un modelo de tres estados: **`Vacío`**, **`Con Ítems`** y **`Orden Confirmada`** (estado terminal de la transacción de compra, tras el cual la sesión retorna a carrito `Vacío`).

| Estado origen | Evento / Acción en la frontera | Estado destino esperado | Respuesta esperada | Casos que la cubren |
| :--- | :--- | :--- | :--- | :--- |
| `Vacío` | `POST /cart` con `quantity` válida (`1`–`10`) y `product_id` válido | `Con Ítems` | Redirección/200; `/cart` muestra el ítem y el contador actualizado | `TC-SYS-06`, `TC-SYS-07`, `U1`, `U2`, `U3` |
| `Vacío` | `POST /cart` con `quantity` inválida (`0`, `-1`, `11`) | `Vacío` (sin cambio) | Rechazo `4xx`; `/cart` muestra `Your shopping cart is empty!` | `TC-SYS-08`, `TC-SYS-14` |
| `Vacío` | `POST /cart/empty` (`Empty Cart`) | `Vacío` (sin cambio) | Redirección/200 sin error; `/cart` permanece vacío | `TC-SYS-19` |
| `Vacío` | `POST /cart/checkout` con datos de pago válidos | `Vacío` (rechazado) | Rechazo (`status >= 400`), sin orden confirmada | `TC-SYS-11` |
| `Con Ítems` | `POST /cart` con el mismo `product_id` y `quantity` válida | `Con Ítems` (acumulado) | Una sola fila con la suma de cantidades y contador actualizado | `TC-SYS-17` |
| `Con Ítems` | `POST /cart/empty` (`Empty Cart`) | `Vacío` | Redirección a `/`; `/cart` muestra `Your shopping cart is empty!` y contador `0` | `TC-SYS-09`, `U2` |
| `Con Ítems` | `POST /cart/checkout` con datos válidos y Visa/MasterCard vigente | `Orden Confirmada` (y carrito `Vacío`) | HTTP `200` con `Your order is complete!`; `/cart` posterior vacío | `TC-SYS-10`, `TC-SYS-21`, `TC-SYS-23`, `U1` |
| `Con Ítems` | `POST /cart/checkout` con tarjeta vencida, marca no aceptada o campo inválido | `Con Ítems` (sin cambio) | Error (`status >= 400`) en la frontera; `/cart` conserva los ítems | `TC-SYS-12`, `TC-SYS-22`, `TC-SYS-23`, `TC-SYS-24`, `U2`, `U3` |

## 4.3. Tabla de Decisión de Pagos (`F4`)

| Regla | Estado del carrito | Marca de tarjeta | Vigencia (`mes/año`) | Acción esperada en la frontera | Casos |
| :---: | :--- | :--- | :--- | :--- | :--- |
| `R1` | `Con Ítems` | Visa o MasterCard | Mes actual o futuro | Aceptar pago, confirmar orden y vaciar carrito (`200`) | `TC-SYS-10`, `TC-SYS-21`, `TC-SYS-23`, `U1` |
| `R2` | `Con Ítems` | Visa o MasterCard | Mes anterior o año pasado | Rechazar pago (`>= 400`), mostrar error y conservar carrito | `TC-SYS-12`, `TC-SYS-23`, `U2` |
| `R3` | `Con Ítems` | AmEx o Discover | Mes actual o futuro | Rechazar marca no aceptada (`>= 400`) y conservar carrito | `TC-SYS-22`, `U3` |
| `R4` | `Vacío` | Cualquiera | Cualquiera | Rechazar checkout (`>= 400`) sin generar orden | `TC-SYS-11` |

---

# 5. Implementación y Ejecución (Implementation and Execution)

## 5.1. Herramientas, Page Object y Condiciones Observables

- **Despliegue de sistema completo:** `docker-compose.yml` en la raíz del repositorio (orquesta los 11 contenedores de Online Boutique exponiendo el punto de entrada en `http://localhost:8080`).
- **Framework y librerías (`system-tests/requirements.txt`):** `pytest==8.3.4`, `requests==2.32.3`, `selenium==4.27.1`, `beautifulsoup4==4.12.3`.
- **Scripts unificados de ejecución:** `run_system_tests.ps1` y `run_system_tests.sh`.
- **Sincronización sin esperas fijas (`system-tests/pages.py`):** Cero llamadas a `time.sleep()`. Toda sincronización utiliza `WebDriverWait(..., timeout=10)` sobre condiciones observables reales del DOM:
  - **`BasePage`**: `select_currency` captura `<html>` antes del cambio y espera `EC.staleness_of(old_html)` seguido de que `#currency_form select[name='currency_code']` tenga seleccionado `currency_code`; `open_cart` espera `EC.element_to_be_clickable(CART_LINK)` y luego `EC.presence_of_element_located((By.CSS_SELECTOR, "main.cart-sections"))`; `error_message` espera `EC.visibility_of_element_located` sobre `main h1` y `main pre`.
  - **`HomePage`**: `open` espera `EC.presence_of_element_located((By.CSS_SELECTOR, ".hot-product-card"))`; `open_first_product` espera clicabilidad del enlace `.hot-product-card a[href*='/product/']` y la presencia de `select#quantity` en destino.
  - **`ProductPage`**: `has_recommendations` y `recommendations_heading` esperan `EC.visibility_of_element_located` sobre `section.recommendations` y `section.recommendations h2`; `add_to_cart` selecciona la cantidad en `select#quantity`, hace clic en `form[action$='/cart'] button[type='submit']` y espera `EC.presence_of_element_located((By.CSS_SELECTOR, "main.cart-sections"))`.
  - **`CartPage`**: `open` espera `main.cart-sections`; `empty_cart` hace clic en `button.cart-summary-empty-cart-button` y espera `EC.presence_of_element_located` sobre `main.home`; `submit_order_expecting_success` espera `EC.visibility_of_element_located` sobre `section.order-complete-section`; `submit_order_expecting_error` espera la visibilidad del encabezado y detalles de error (`main h1` y `main pre`).
  - **`OrderConfirmationPage`**: `heading_text` y `confirmation_text` esperan `EC.visibility_of_element_located` sobre `section.order-complete-section h3` y `section.order-complete-section`.

## 5.2. Control de Datos de Prueba

Cada caso de prueba opera con aislamiento estricto de sesión:

- En pruebas HTTP, el fixture `http_session` (`system-tests/conftest.py`) crea una instancia nueva de `requests.Session()` por prueba y la cierra al finalizar, garantizando cookies y carritos independientes por sesión. En `TC-SYS-18` se instancian explícitamente dos sesiones paralelas (`session_a` y `session_b`) para validar dicho aislamiento.
- En pruebas UI, el fixture `browser` instancia un navegador Chrome headless (`--headless=new`, `1440x900`) limpio por escenario mediante Selenium Manager.
- Los identificadores de producto válidos (`catalog_product_ids` / `valid_product_id`) se descubren dinámicamente desde `GET /` en la frontera pública.

## 5.3. Comandos de Despliegue y Ejecución

```powershell
# 1. Desplegar el sistema completo en un único comando
docker compose up -d --build

# 2. Ejecutar la suite funcional a nivel de sistema
cd system-tests
py -m pytest -v

# Alternativa unificada desde la raíz del repositorio:
.\run_system_tests.ps1 -Deploy
```

## 5.4. Evidencias Reales de Ejecución

### Evidencia A — Verificación de indisponibilidad (`INCONCLUSIVE`)

Al ejecutar `py -m pytest -v -rs` con el punto de entrada `http://localhost:8080` apagado (corrida previa de verificación del criterio de entrada sobre la suite inicial de 21 ítems), `system_available` evitó falsos negativos reportando todos los casos como `SKIPPED` con el prefijo `INCONCLUSIVE:`:

```text
============================= test session starts =============================
platform win32 -- Python 3.14.7, pytest-8.3.4, pluggy-1.6.0
collecting ... collected 21 items
...
SKIPPED [1] test_cart_checkout.py:38: INCONCLUSIVE: the system is not available at http://localhost:8080 (ConnectionError)
...
============================= 21 skipped in 4.19s =============================
```

### Evidencia B — Sistema desplegado (`docker compose up -d --build`, suite completa actual)

Los 11 contenedores se compilaron y levantaron en **3m 04s**. Al ejecutar la suite completa actual (**43 ítems recolectados**, cubriendo `TC-SYS-01` a `TC-SYS-24` y `U1`–`U3`) contra `http://localhost:8080`, se obtuvieron **37 passed y 6 failed en 18.29s** (con `U1`, `U2` y `U3` en estado `PASSED`):

```text
============================= test session starts =============================
platform win32 -- Python 3.14.7, pytest-8.3.4, pluggy-1.6.0 -- C:\Users\GAMEZONE\AppData\Local\Python\pythoncore-3.14-64\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\GAMEZONE\Documents\JRCR\Diplomado\Calidad Software\Proyecto Piloto\online-boutique\system-tests
configfile: pytest.ini
plugins: anyio-4.14.2, platformdirs-4.14.0, cov-7.1.0
collecting ... collected 43 items

test_cart_checkout.py::test_tc_sys_06_add_quantity_1_lower_boundary PASSED [  2%]
test_cart_checkout.py::test_tc_sys_07_add_quantity_10_upper_ui_boundary PASSED [  4%]
test_cart_checkout.py::test_tc_sys_08_invalid_quantities_are_rejected[qty_0] PASSED [  6%]
test_cart_checkout.py::test_tc_sys_08_invalid_quantities_are_rejected[qty_-1] PASSED [  9%]
test_cart_checkout.py::test_tc_sys_08_invalid_quantities_are_rejected[qty_abc] PASSED [ 11%]
test_cart_checkout.py::test_tc_sys_14_add_quantity_11_above_upper_boundary PASSED [ 13%]
test_cart_checkout.py::test_tc_sys_09_empty_cart_transitions_to_empty_state PASSED [ 16%]
test_cart_checkout.py::test_tc_sys_10_valid_checkout_confirms_order_and_empties_cart PASSED [ 18%]
test_cart_checkout.py::test_tc_sys_11_checkout_with_empty_cart_is_rejected FAILED [ 20%]
test_cart_checkout.py::test_tc_sys_12_checkout_with_invalid_payment_or_fields_preserves_cart[expired_card] PASSED [ 23%]
test_cart_checkout.py::test_tc_sys_12_checkout_with_invalid_payment_or_fields_preserves_cart[empty_email] PASSED [ 25%]
test_cart_checkout.py::test_tc_sys_17_adding_same_product_accumulates_quantity[2+3] PASSED [ 27%]
test_cart_checkout.py::test_tc_sys_17_adding_same_product_accumulates_quantity[10+10] PASSED [ 30%]
test_cart_checkout.py::test_tc_sys_18_two_sessions_have_isolated_carts PASSED [ 32%]
test_cart_checkout.py::test_tc_sys_19_empty_already_empty_cart_remains_empty PASSED [ 34%]
test_cart_checkout.py::test_tc_sys_20_cart_shipping_and_total_arithmetic PASSED [ 37%]
test_cart_checkout.py::test_tc_sys_21_valid_mastercard_confirms_order PASSED [ 39%]
test_cart_checkout.py::test_tc_sys_22_unsupported_card_brands_rejected_preserving_cart[AmEx] PASSED [ 41%]
test_cart_checkout.py::test_tc_sys_22_unsupported_card_brands_rejected_preserving_cart[Discover] PASSED [ 44%]
test_cart_checkout.py::test_tc_sys_23_expiration_month_boundary_current_vs_previous PASSED [ 46%]
test_cart_checkout.py::test_tc_sys_24_invalid_checkout_field_bounds_rejected[zip_123] FAILED [ 48%]
test_cart_checkout.py::test_tc_sys_24_invalid_checkout_field_bounds_rejected[cvv_12] FAILED [ 51%]
test_cart_checkout.py::test_tc_sys_24_invalid_checkout_field_bounds_rejected[month_13] PASSED [ 53%]
test_cart_checkout.py::test_tc_sys_24_invalid_checkout_field_bounds_rejected[empty_street] PASSED [ 55%]
test_cart_checkout.py::test_tc_sys_24_invalid_checkout_field_bounds_rejected[empty_exp_year] PASSED [ 58%]
test_cart_checkout.py::test_tc_sys_24_valid_checkout_field_bounds_accepted FAILED [ 60%]
test_catalog_currency.py::test_tc_sys_01_home_catalog_returns_200_with_products PASSED [ 62%]
test_catalog_currency.py::test_tc_sys_02_valid_product_page_returns_200_with_details PASSED [ 65%]
test_catalog_currency.py::test_tc_sys_03_nonexistent_product_returns_controlled_4xx FAILED [ 67%]
test_catalog_currency.py::test_tc_sys_04_supported_currency_persists_and_converts[EUR] PASSED [ 69%]
test_catalog_currency.py::test_tc_sys_04_supported_currency_persists_and_converts[JPY] PASSED [ 72%]
test_catalog_currency.py::test_tc_sys_04_supported_currency_persists_and_converts[GBP] PASSED [ 74%]
test_catalog_currency.py::test_tc_sys_04_supported_currency_persists_and_converts[CAD] PASSED [ 76%]
test_catalog_currency.py::test_tc_sys_04_supported_currency_persists_and_converts[USD] PASSED [ 79%]
test_catalog_currency.py::test_tc_sys_05_invalid_currency_does_not_break_session PASSED [ 81%]
test_catalog_currency.py::test_tc_sys_13_product_page_shows_recommendations PASSED [ 83%]
test_catalog_currency.py::test_tc_sys_15_recommendations_absent_for_nonexistent_product PASSED [ 86%]
test_catalog_currency.py::test_tc_sys_16_try_currency_converts_home_and_cart PASSED [ 88%]
test_catalog_currency.py::test_tc_sys_16_unlisted_or_empty_currency_rejected[empty] PASSED [ 90%]
test_catalog_currency.py::test_tc_sys_16_unlisted_or_empty_currency_rejected[unsupported_AUD] FAILED [ 93%]
test_ui_scenarios.py::test_u1_multi_currency_checkout_main_course PASSED [ 95%]
test_ui_scenarios.py::test_u2_invalid_checkout_and_empty_cart_exception_course PASSED [ 97%]
test_ui_scenarios.py::test_u3_unsupported_card_brand_shows_error_in_ui PASSED [100%]

================================ traceability =================================
FR-01   5 tests  5 passed
FR-02   1 tests  1 failed
FR-03  10 tests  9 passed, 1 failed
FR-04  10 tests  10 passed
FR-05   7 tests  7 passed
FR-06   6 tests  5 passed, 1 failed
FR-07  13 tests  10 passed, 3 failed
FR-08   3 tests  3 passed
=========================== short test summary info ===========================
FAILED test_cart_checkout.py::test_tc_sys_11_checkout_with_empty_cart_is_rejected
FAILED test_cart_checkout.py::test_tc_sys_24_invalid_checkout_field_bounds_rejected[zip_123]
FAILED test_cart_checkout.py::test_tc_sys_24_invalid_checkout_field_bounds_rejected[cvv_12]
FAILED test_cart_checkout.py::test_tc_sys_24_valid_checkout_field_bounds_accepted
FAILED test_catalog_currency.py::test_tc_sys_03_nonexistent_product_returns_controlled_4xx
FAILED test_catalog_currency.py::test_tc_sys_16_unlisted_or_empty_currency_rejected[unsupported_AUD]
======================== 6 failed, 37 passed in 18.29s ========================
```

## 5.5. Diferencias entre el Entorno de Pruebas y Producción

- **Topología de despliegue:** La verificación se ejecutó mediante `docker compose` en un único nodo local (`localhost:8080`), mientras que un entorno productivo típico de Online Boutique opera sobre un clúster Kubernetes / GKE con balanceadores de carga, TLS, políticas de red y réplicas distribuidas.
- **Módulos simulados:** Los subsistemas de procesamiento de pagos y envío de correo operan en el modo simulado propio de la aplicación de demostración (sin pasarela bancaria real ni servidor SMTP externo), lo que constituye una diferencia controlada frente a producción que asume riesgo sobre integraciones externas reales.

---

# 6. Adecuación (Adequacy)

## 6.1. Matriz de Trazabilidad Observada

| Requisito | Casos asociados | Total evaluaciones | Passed | Failed | Skipped | Estado |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| `FR-01` | `TC-SYS-01`, `TC-SYS-02`, `U1`, `U2`, `U3` | 5 | 5 | 0 | 0 | Verificado (100 % pass) |
| `FR-02` | `TC-SYS-03` | 1 | 0 | 1 | 0 | Fallo detectado (defecto) |
| `FR-03` | `TC-SYS-04` (×5), `TC-SYS-05`, `TC-SYS-16` (×3), `U1` | 10 | 9 | 1 | 0 | Fallo detectado (`AUD`) |
| `FR-04` | `TC-SYS-06`, `TC-SYS-07`, `TC-SYS-14`, `TC-SYS-17` (×2), `TC-SYS-18`, `TC-SYS-20`, `U1`, `U2`, `U3` | 10 | 10 | 0 | 0 | Verificado (100 % pass) |
| `FR-05` | `TC-SYS-08` (×3), `TC-SYS-14`, `TC-SYS-09`, `TC-SYS-19`, `U2` | 7 | 7 | 0 | 0 | Verificado (100 % pass) |
| `FR-06` | `TC-SYS-10`, `TC-SYS-20`, `TC-SYS-21`, `TC-SYS-23`, `TC-SYS-24` (válido), `U1` | 6 | 5 | 1 | 0 | Fallo detectado (`CVV=000`) |
| `FR-07` | `TC-SYS-11`, `TC-SYS-12` (×2), `TC-SYS-22` (×2), `TC-SYS-23`, `TC-SYS-24` (×5), `U2`, `U3` | 13 | 10 | 3 | 0 | Fallos detectados (vacío, `zip`, `cvv`) |
| `FR-08` | `TC-SYS-13`, `TC-SYS-15`, `U1` | 3 | 3 | 0 | 0 | Verificado (100 % pass) |

## 6.2. Análisis de Extensión vs. Profundidad y Aspectos Sin Verificar

Alcanzar **8/8 requisitos cubiertos (`100 %`)** mide únicamente la **extensión** de la cobertura (cada requisito cuenta con al menos una prueba), pero **no la profundidad** ni la exhaustividad por requisito:

- **Desbalance de profundidad entre requisitos:** `FR-07` acumula 13 evaluaciones (carrito vacío, tarjetas expiradas, marcas AmEx/Discover, 5 casos de campos inválidos y dos escenarios UI), `FR-03` cuenta con 10 evaluaciones (todas las 6 divisas soportadas más 3 códigos inválidos y UI), `FR-04` cuenta con 10 evaluaciones (límites, persistencia entre navegaciones, acumulación, aislamiento, aritmética y 3 escenarios UI) y `FR-05` cuenta con 7 evaluaciones (`0`, `-1`, `"abc"`, `11`, vaciado e idempotencia sin formulario de pago). En contraste, `FR-02` tiene 1 sola evaluación (`ID_INEXISTENTE_999`) y `FR-08` tiene 3 evaluaciones.
- **Aspectos que permanecen sin verificar:**
  1. **Confirmación externa de correo (`emailservice`):** Al operar como caja negra sin un servidor SMTP externo observable como punto de observación, se verifica el mensaje visible en UI (`We've sent you a confirmation email.`), pero no la entrega efectiva del correo.
  2. **Combinaciones en `POST /cart` y múltiples SKU en UI:** No se probó `product_id` vacío/inexistente directamente en `POST /cart` ni escenarios UI en `/cart` que combinen múltiples SKU distintos simultáneamente.
  3. **Funcionalidades fuera de alcance (`F1`–`F5`):** Asistente de compras (`/assistant`), anuncios, compatibilidad en navegadores distintos a Chrome headless y atributos no funcionales (rendimiento, carga y seguridad).

---

# 7. Hallazgos (Findings)

Todos los hallazgos se formulan estrictamente desde la observación en la frontera HTTP/UI del sistema desplegado, sin inspeccionar ni referenciar su arquitectura interna.

## 7.1. Defectos Detectados en la Frontera del Sistema

### Defecto 1 — Respuesta HTTP `500` ante identificador de producto inexistente (`TC-SYS-03` / `FR-02`)

- **Requisito incumplido:** `FR-02` (error controlado `404` / `4xx` ante producto inexistente).
- **Pasos para reproducir:** Enviar `GET http://localhost:8080/product/ID_INEXISTENTE_999`.
- **Resultado esperado:** Respuesta controlada de cliente (`404 Not Found` o `4xx`).
- **Resultado observado:** La frontera responde con **HTTP `500 Internal Server Error`** y la plantilla `Uh, oh!`.

### Defecto 2 — Confirmación de orden con carrito en estado `Vacío` (`TC-SYS-11` / `FR-07`)

- **Requisito incumplido:** `FR-07` (rechazar `POST /cart/checkout` cuando el carrito está en estado `Vacío`).
- **Pasos para reproducir:** En sesión limpia sin ítems en el carrito, enviar `POST http://localhost:8080/cart/checkout` con los datos válidos de `TC-SYS-10`.
- **Resultado esperado:** Rechazo (`status >= 400`) sin generar confirmación de orden.
- **Resultado observado:** La frontera responde con **HTTP `200 OK`** y devuelve `Your order is complete!`, confirmando una compra sin productos.

### Defecto 3 — Aceptación de divisa no ofrecida por el selector (`TC-SYS-16[unsupported_AUD]` / `FR-03`)

- **Requisito incumplido:** `FR-03` (rechazar monedas no incluidas en el selector `{USD, EUR, JPY, GBP, TRY, CAD}`).
- **Pasos para reproducir:** Enviar `POST http://localhost:8080/setCurrency` con `currency_code="AUD"`.
- **Resultado esperado:** Respuesta de rechazo `4xx` manteniendo la divisa previa de la sesión.
- **Resultado observado:** La frontera responde con **HTTP `302 Found`** aceptando `"AUD"` en la sesión en lugar de rechazarla.

### Defecto 4 — Aceptación de código postal y CVV fuera de formato en checkout (`TC-SYS-24[zip_123]`, `TC-SYS-24[cvv_12]` / `FR-07`)

- **Requisito incumplido:** `FR-07` (rechazar campos fuera del formato exigido por el formulario: `zip_code` de 4–5 dígitos y `CVV` de 3 dígitos).
- **Pasos para reproducir:** Con 1 ítem en el carrito, enviar `POST http://localhost:8080/cart/checkout` con el payload de `TC-SYS-10` sustituyendo `zip_code="123"` (caso A) o `credit_card_cvv="12"` (caso B).
- **Resultado esperado:** Rechazo (`status >= 400`) sin confirmar orden.
- **Resultado observado:** En ambos casos la frontera responde con **HTTP `200 OK`** y confirma la orden (`Your order is complete!`), omitiendo en el servidor las restricciones de longitud declaradas en el formulario HTML.

### Defecto 5 — Rechazo de `CVV="000"` válido en el límite inferior (`TC-SYS-24[valid_bounds]` / `FR-06`)

- **Requisito incumplido:** `FR-06` (aceptar valores válidos en el límite del formulario, incluyendo `credit_card_cvv="000"`).
- **Pasos para reproducir:** Con 1 ítem en el carrito, enviar `POST http://localhost:8080/cart/checkout` con los datos válidos de `TC-SYS-10` y `credit_card_cvv="000"`.
- **Resultado esperado:** HTTP `200 OK` con confirmación de orden (`Your order is complete!`).
- **Resultado observado:** La frontera rechaza la compra con **HTTP `422 Unprocessable Entity`**, tratando `"000"` como valor ausente o inválido pese a cumplir el patrón de 3 dígitos del formulario.

## 7.2. Ambigüedades y Vacíos en los Requisitos Asumidos

1. **Coherencia de códigos HTTP de error en la frontera (`FR-02`, `FR-07`):** `FR-02` exige explícitamente una respuesta `404`/`4xx` (razón por la cual `TC-SYS-03` falla al recibir `500`). En cambio, `FR-07` (`TC-SYS-12`, `TC-SYS-22`, `TC-SYS-23`) verifica el rechazo en frontera mediante `status >= 400` y la preservación del carrito; bajo esta regla se observa que el sistema mezcla respuestas `422` (validación de cantidad en `/cart` o código de divisa inválido en `/setCurrency`) con respuestas `500` (`Uh, oh!`) ante tarjeta vencida, marca no soportada o recurso inexistente.
2. **Tope máximo acumulado en el carrito (`FR-04`, `FR-05`):** Aunque `POST /cart` rechaza `quantity=11` en un envío individual (`TC-SYS-14`), el sistema permite acumular `10 + 10 = 20` unidades en envíos sucesivos (`TC-SYS-17`), sin que exista un tope máximo total especificado.
3. **Etiquetado del selector de mes y orden del catálogo (`FR-01`, `FR-06`):** En `/cart` el formulario muestra el valor `12` etiquetado como `"January"` en el selector de mes de vencimiento, y en `/` no se especifica un orden fijo de productos; los oráculos validan el valor funcional enviado y la presencia estructural de los elementos.
