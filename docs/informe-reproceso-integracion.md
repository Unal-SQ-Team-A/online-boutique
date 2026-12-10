# Informe de revisión y reproceso de pruebas de integración

**Fecha de revisión:** 4 de diciembre de 2026
**Alcance:** pruebas bajo `tests/integration/`, coherencia con `docs/team-A-p2.md` y plan para volver a ejecutarlas.
**Criterios consultados:** `activities/[SQ_2026ii] - Project Delivery 2.pdf` y `documents/[SQ_2026ii] - Laboratory 2.pdf`.

## 1. Resumen ejecutivo

El diseño de las subestructuras S1–S4 y la descripción general de los casos TC-INT-01 a TC-INT-11 son, en su mayor parte, coherentes con el código disponible. Sin embargo, **el informe no es completamente coherente con la suite actual ni con la evidencia reproducible disponible**.

Los principales bloqueos para considerar el documento listo para relanzar y reportar son:

1. El informe incluye TC-INT-12 y EXP-MUT-04, pero ninguno aparece implementado en `tests/integration/`.
2. El informe afirma una ejecución completa S1–S4, aunque en la última validación disponible aquí solo se ejecutaron S2 y S3. El entorno no tiene .NET SDK, requisito para S1 y S4.
3. La descripción de los códigos de error de S2 se contradice entre secciones y presenta como defecto una regla que no está especificada en `demo.proto` ni en documentación de negocio localizada.
4. El workflow de checkout/pago existente ejecuta `integration-test/compose.yaml`; no ejecuta `tests/integration/`.

**Conclusión:** mantener las observaciones verificadas, corregir las afirmaciones no respaldadas y completar la validación S1–S4 antes de declarar la suite completa aprobada. Este informe no modifica programas ni fija reglas de negocio nuevas.

## 2. Estado real de la suite y coherencia documental

La ruta disponible es `tests/integration/` (plural), no `test/integration/`. El runner divide la ejecución en cuatro grupos:

| Grupo | Casos que existen | Componentes reales en la subestructura | Evaluación documental |
|---|---|---|---|
| S1 | TC-INT-01–03 | `CartService`/`RedisCartStore` y Redis real efímero; el harness invoca el servicio directamente, no arranca el proceso gRPC de cartservice. | Coherente si se conserva esa limitación explícita. |
| S2 | TC-INT-04–05 | Procesos reales de checkoutservice y shippingservice; las demás dependencias de Checkout son dobles. | Coherente en general. La expectativa de error debe redactarse sin contradicciones. |
| S3 consumidor | TC-INT-06–07 | Proceso frontend real por HTTP frente a un proveedor gRPC virtualizado. | Coherente. |
| S3 proveedor | TC-INT-08–09 | RecommendationService real por gRPC frente a catálogo virtualizado. Ambos lados de la prueba leen `contract_recommendation.json`. | Coherente. |
| S4 | TC-INT-10–11 | Frontend y cartservice reales, con Redis real efímero; los colaboradores no ejercitados son dobles o destinos no disponibles. | Coherente en general; el harness de cartservice necesita .NET SDK. |

El conteo implementado es **11 casos**: 3 en S1, 2 en S2, 4 en S3 y 2 en S4. Los runners incluyen tres experimentos de mutación, EXP-MUT-01 a EXP-MUT-03.

Distinción de conteos: la corrida nominal ejecuta 14 funciones de prueba: 11 casos TC-INT y 3 funciones `TestEXP_MUT_*` (con la mutación desactivada). Luego el runner vuelve a invocar esos tres experimentos con la variable de mutación activa. Por eso “11 casos TC-INT” no necesariamente equivale al número de funciones `Test` que aparecerán como `PASS` en la salida completa.

### Discrepancias que deben resolverse en `docs/team-A-p2.md`

| Prioridad | Discrepancia observada | Evidencia actual | Ajuste antes de publicar resultados |
|---|---|---|---|
| P0 | TC-INT-12 figura en la matriz, cobertura y trazabilidad, pero no existe la función `TestTC_INT_12_AddToCartQuantityBoundariesAcrossHTTPBoundary` ni otra prueba con ese identificador. | En `tests/integration/` solo aparecen TC-INT-01–11. El runner no tiene una etapa ni un caso TC-INT-12. | Recomendado: implementar el caso de frontera HTTP/Redis descrito en el documento. Alternativa: retirar todas las referencias a TC-INT-12 y reconocer que ese requisito de frontera no está cubierto en integración. |
| P0 | EXP-MUT-04 se describe como KILLED por TC-INT-12, pero no hay ni caso TC-INT-12 ni experimento EXP-MUT-04 en los runners. | Los runners automatizan únicamente EXP-MUT-01, 02 y 03. | Añadir evidencia verificable si se conserva como experimento manual; de lo contrario, retirar sus resultados y conclusiones. No automatizar una mutación que edite/revierta archivos productivos en el worktree compartido. |
| P0 | La sección 6.4 y la figura declaran que S1–S4 pasaron, pero esa ejecución completa no se pudo reproducir en la validación disponible. Además, el texto de entorno contiene `Go <versión>`. | Última evidencia disponible: S2 y S3 ejecutados; S1 y S4 no verificados porque el entorno carece de .NET SDK. | Sustituir la tabla y figura por evidencia con comandos, revisión/commit, versiones y salida real de la nueva corrida. Marcar expresamente como no ejecutado cualquier grupo que no se corra. |
| P1 | Hay un conteo de “11/11” junto con una matriz que lista TC-INT-12; la cobertura habla de TC-INT-01–11 pero luego incluye TC-INT-12. | Suite actual: 11 casos; matriz documental: 12. | Alinear matriz, cobertura, tabla de mutaciones, hallazgos y figuras con los casos que realmente se implementen y ejecuten. |
| P1 | La Sección 3.3 generaliza que el error de Shipping se traduce a `Unavailable`, mientras que la Sección 4.2 y TC-INT-05 dicen que la falla de `GetQuote` produce `Internal`; `ShipOrder` sí produce `Unavailable`. | `PlaceOrder` convierte la falla de cotización en `Internal` y la falla de `shipOrder` en `Unavailable`; TC-INT-05 comprueba el primer camino. | Documentar por operación y mantener separado el comportamiento observado de la regla deseada. No cambiar el código hasta que se apruebe la semántica. |
| P1 | H-INT-04 clasifica el mapeo de `GetQuote` a `Internal` como defecto frente a una convención de `Unavailable`. | `demo.proto` no define códigos para este error y no se encontró `reference/business-docs/` ni una regla equivalente en `docs/product-requirements.md`. | Reclasificar como ambigüedad/decisión pendiente, salvo que el equipo confirme una regla de negocio o contrato que exija `Unavailable`. |
| P1 | H-INT-05 plantea compensar un cobro si falla el envío, pero TC-INT-05 no induce ese escenario: falla durante la cotización o antes de observar un envío posterior al cobro. | En `PlaceOrder`, `chargeCard` precede a `shipOrder`; no se observa compensación en ese flujo. | Mantenerlo como riesgo inferido, no como incumplimiento confirmado. Definir primero el comportamiento esperado y después diseñar una prueba específica con fallo de `ShipOrder`. |

La ausencia de `reference/business-docs/` es relevante: importes como USD 8.99, política de compensación y códigos de error deben marcarse como comportamiento inferido `(A)` mientras no exista una regla de negocio aprobada. La especificación de Delivery 2 pide identificar explícitamente qué cláusulas provienen solo del código.

## 3. Evidencia de ejecución disponible

Resultados conocidos de la última validación:

| Alcance | Resultado conocido |
|---|---|
| S2, TC-INT-04 y TC-INT-05 | `go test -count=1 -timeout 120s -v ./...`: PASS. |
| S2, EXP-MUT-03 | Mutación activa de timeout: KILLED por la aserción esperada. |
| S3 consumidor, TC-INT-06 y TC-INT-07 | `go test -timeout 120s ./...`: PASS. |
| S3 proveedor, TC-INT-08 y TC-INT-09 | pytest: 2 passed; se reportó una advertencia de deprecación de `pythonjsonlogger`. |
| S3, EXP-MUT-01 y EXP-MUT-02 | Ambas mutaciones se detectaron en las aserciones del consumidor. |
| S1 y S4 | No ejecutados en la última validación. El entorno no encontró .NET SDK. |
| Ejecución unificada S1–S4 | No verificada; el runner comienza por S1 y no puede completarlo sin .NET SDK y Docker. |

Estos resultados no demuestran una corrida completa ni sustituyen la captura de salida de la siguiente ejecución. El workflow `.github/workflows/checkout-payment-integration.yml` utiliza `integration-test/compose.yaml`; no es evidencia de ejecución de esta suite.

## 4. Mapa rápido de ajustes por código

La tabla ayuda a ubicar el código a inspeccionar si un caso falla. Un fallo de prueba no implica automáticamente que deba cambiarse el programa: primero se debe determinar si el resultado esperado está respaldado por un contrato aprobado.

| Caso / fallo observado | Programa o interfaz a inspeccionar | Prueba/oráculo que debe relanzarse |
|---|---|---|
| S1: conexión, escritura, acumulación, serialización o estado Redis | `src/cartservice/src/cartstore/RedisCartStore.cs` (`AddItemAsync`, `GetCartAsync`, `EmptyCartAsync`); configuración de `RedisCache` en `src/cartservice/src/Startup.cs`. | `tests/integration/s1_cart_redis/CartRedisIntegrationTests.cs`: TC-INT-01, 02 o 03. TC-INT-02 inspecciona el hash `data` y el protobuf directamente en Redis. |
| S2: costo, tracking ID, deadline o respuesta ante falla de Shipping | `src/checkoutservice/main.go` (`PlaceOrder`, `prepareOrderItemsAndShippingQuoteFromCart`, `quoteShipping`, `shipOrder`) y `src/shippingservice/quote.go` / `tracker.go`. | `tests/integration/s2_checkout_shipping/checkout_shipping_integration_test.go`: TC-INT-04 y TC-INT-05. Antes de cambiar el código, confirmar si se modifica una regla o solo el mapeo observado. |
| S3 consumidor: request enviado o HTML incorrecto | `src/frontend/rpc.go` (request e hidratación de recomendaciones) y handlers de página en `src/frontend/handlers.go`. | `tests/integration/s3_contract/consumer/frontend_consumer_contract_test.go`: TC-INT-06/07; el test arranca el frontend real, captura el request gRPC y verifica el HTML. |
| S3 proveedor: filtrado, duplicados, cardinalidad o respuesta vacía | `src/recommendationservice/recommendation_server.py`, especialmente `RecommendationService.ListRecommendations`. No cambiar el proto si la falla corresponde solo a la regla local del contrato. | `tests/integration/s3_contract/provider/test_recommendation_provider_contract.py`: TC-INT-08/09 y `tests/integration/s3_contract/contract_recommendation.json`. |
| S4: HTTP 302/500, cookie, cantidad o persistencia | `src/frontend/handlers.go`, `src/frontend/validator/validator.go` (`AddToCartPayload`, rango actual 1–10), `src/cartservice/src/cartstore/RedisCartStore.cs`. | `tests/integration/s4_flow/flow_integration_test.go`: TC-INT-10/11. El oráculo lee el hash Redis independiente del frontend. |
| S4: límites HTTP 0, 1, 10, 11 y product_id ausente | Primero validar el contrato deseado; el validador actual declara cantidad 1–10 y `product_id` requerido. | No hay prueba de integración para estos límites. Si se conserva TC-INT-12, implementarla en `flow_integration_test.go`, verificar HTTP y estado Redis por sesión y actualizar la matriz/evidencia. |
| Harness/arranque, puertos, procesos o limpieza | Archivos de `tests/integration/s1_cart_redis/`, `s2_checkout_shipping/`, `s3_contract/consumer/`, `s4_flow/` y los dos runners. | Corregir el harness si el fallo ocurre antes de la aserción funcional; guardar el primer error completo y no modificar lógica productiva como workaround. |

### Cambios de comportamiento que necesitan decisión previa

1. **Código gRPC de `GetQuote`:** la implementación y TC-INT-05 concuerdan en el comportamiento actual (`Internal`). El documento presenta `Unavailable` como posible comportamiento deseado, pero no hay contrato aprobado que lo exija. Acordar primero la regla; después cambiar `src/checkoutservice/main.go`, actualizar la expectativa de TC-INT-05 y corregir el contrato/documento en el mismo cambio.
2. **Cobro antes del envío:** el código carga la tarjeta antes de llamar `ShipOrder`; una falla posterior puede dejar un cobro sin tracking. No hay regla documentada sobre reembolso, compensación o reintento. No alterar ese flujo sin decisión de negocio. Si se decide cubrirlo, agregar un caso que haga pasar el cobro y falle específicamente `ShipOrder`, con un oráculo explícito del resultado esperado.
3. **Límites de carrito:** la regla 1–10 está en el validador, pero no se halló fuente empresarial aprobada. La prueba propuesta verifica integración HTTP/Redis de la regla observada, no la convierte por sí sola en requisito de negocio.

## 5. Plan para reprocesar la suite

### Fase 0 — Congelar el punto de partida

- Confirmar branch y commit bajo prueba; registrar `git status --short` y preservar cualquier cambio local.
- Acordar si TC-INT-12 será implementado antes del reproceso o se eliminarán sus afirmaciones del documento.
- Registrar la regla esperada para los errores de Shipping y la política frente a cobros cuyo envío falla. Si no hay decisión, conservar los comportamientos actuales como observaciones, no cambiarlos.

### Fase 1 — Verificar herramientas y entorno

Desde la raíz del repositorio:

```powershell
docker info
dotnet --list-sdks
go version
py --version
py -m pytest --version
```

Se requiere Docker en ejecución para las suites basadas en Testcontainers. S1 y S4 requieren además un .NET SDK; S2/S3 consumidor y S4 requieren Go; S3 proveedor requiere Python, pytest y las dependencias del servicio de recomendaciones. En el entorno de la última validación faltaba .NET SDK, por lo que primero debe instalarse/configurarse antes de intentar S1/S4.

### Fase 2 — Ejecutar las suites individualmente, de abajo hacia arriba

Los comandos siguientes se ejecutan desde la raíz, salvo donde se indica:

1. **S1 — Redis/cartservice**

   ```powershell
   dotnet test .\tests\integration\s1_cart_redis\s1_cart_redis.csproj --verbosity normal
   ```

   Confirmar 3 tests aprobados, puertos efímeros y limpieza del contenedor.

2. **S2 — checkoutservice/shippingservice**

   ```powershell
   Push-Location .\tests\integration\s2_checkout_shipping
   go test -count=1 -timeout 120s -v ./...
   Pop-Location
   ```

   Confirmar TC-INT-04 y TC-INT-05. Ante cambios de regla de error, comprobar que el resultado esperado de TC-INT-05 fue actualizado deliberadamente.

3. **S3 — contrato consumidor**

   ```powershell
   Push-Location .\tests\integration\s3_contract\consumer
   go test -count=1 -timeout 120s -v ./...
   Pop-Location
   ```

   Confirmar TC-INT-06/07 y que se ejecuta el frontend real.

4. **S3 — contrato proveedor**

   ```powershell
   py -m pytest -v .\tests\integration\s3_contract\provider\test_recommendation_provider_contract.py
   ```

   Confirmar TC-INT-08/09 y guardar la salida, incluidas advertencias.

5. **S4 — flujo HTTP → cartservice → Redis**

   ```powershell
   Push-Location .\tests\integration\s4_flow
   go test -count=1 -timeout 180s -v ./...
   Pop-Location
   ```

   Aunque el test está escrito en Go, el harness construye y ejecuta cartservice con `dotnet build`/`dotnet run`; por eso requiere el SDK .NET. Confirmar TC-INT-10/11 y detener/limpiar procesos y contenedores.

No avanzar a interpretar un caso posterior como fallo funcional si la suite no pudo construir o iniciar sus dependencias. Registrar por separado errores de entorno, compilación y aserciones.

### Fase 3 — Mutaciones controladas

Después de que los casos nominales pasen:

```powershell
powershell -ExecutionPolicy Bypass -File .\tests\integration\run_integration_tests.ps1 -RunMutationExperiments
```

El runner ejecuta EXP-MUT-01/02 en S3 consumidor y EXP-MUT-03 en S2. Para cada uno, el resultado correcto es que falle la aserción específica y el runner lo clasifique como `[KILLED]`; un error de compilación o de arranque no cuenta como mutante detectado. **EXP-MUT-04 no está incluido** en este runner.

### Fase 4 — Corrida unificada y cierre de evidencia

Cuando las suites individuales pasen y el entorno esté completo:

```powershell
powershell -ExecutionPolicy Bypass -File .\tests\integration\run_integration_tests.ps1
```

Usar `-RunMutationExperiments` para incluir también los tres mutantes automatizados. Al cierre:

- Guardar comando exacto, fecha, commit, versiones de Docker/.NET/Go/Python y salida sin recortar.
- Reportar el conteo real de casos implementados. Si TC-INT-12 sigue pendiente, el total nominal continúa siendo 11; no reportar 12.
- Actualizar `docs/team-A-p2.md` y cualquier figura con resultados que provengan de esa ejecución concreta.
- No atribuir la corrida a GitHub Actions: el workflow actual de checkout/pago ejecuta otra carpeta (`integration-test/`), no `tests/integration/`.

## 6. Criterio de aceptación para cerrar el reproceso

- Cada suite que se declara aprobada tiene una ejecución real y su salida capturada; ningún grupo no ejecutado se reporta como PASS.
- Los IDs del informe corresponden exactamente a funciones automatizadas, salvo experimentos manuales etiquetados como tales.
- Las fallas se localizan en el conector y aserción que las observó; el código productivo solo se cambia si el resultado esperado está respaldado por una regla acordada.
- El documento diferencia requisitos confirmados de comportamiento inferido del código, y mantiene explícitos los riesgos no cubiertos (incluida la compensación de cobro/envío).
