# Stubs gRPC para Checkout — Payment

El servidor implementa los colaboradores de Checkout que quedan fuera de la subestructura escogida: Cart, Product Catalog, Currency, Shipping y Email. Registra las interfaces del mismo `demo.proto` que usa PaymentService y entrega fixtures deterministas para el flujo de `PlaceOrder`.

**No implementa ni sustituye PaymentService.** En los casos de integración de Delivery 2, CheckoutService y PaymentService deben ejecutarse como componentes reales.

## Construcción

Desde la raíz del repositorio:

```powershell
docker build -f integration-test/stubs/Dockerfile -t checkout-integration-stubs .
```

El servidor usa `PORT` (por defecto `50052`) y `PROTO_PATH` para localizar el contrato. El endpoint de control interno usa `CONTROL_PORT` (por defecto `8081`) y expone `/health`, `GET /calls` y `POST /reset`; se usa únicamente para comprobar conectividad y contadores de la suite.

En la red efímera de pruebas, configurar `CART_SERVICE_ADDR`, `PRODUCT_CATALOG_SERVICE_ADDR`, `CURRENCY_SERVICE_ADDR`, `SHIPPING_SERVICE_ADDR` y `EMAIL_SERVICE_ADDR` de CheckoutService con el nombre/puerto del servidor de stubs; configurar `PAYMENT_SERVICE_ADDR` con el proxy TCP transparente de fallos, que reenvía al PaymentService real. No fijar puertos del host en las pruebas.

## Suite de integración

La ejecución del equipo se realiza en GitHub Actions por el workflow [`checkout-payment-integration.yml`](../../.github/workflows/checkout-payment-integration.yml), en cambios de los módulos involucrados y al solicitar una ejecución manual.

Para una ejecución manual opcional desde PowerShell en la raíz del repositorio:

```powershell
.\integration-test\run.ps1
```

El script levanta el entorno efímero, ejecuta la suite y elimina contenedores y volúmenes al terminar. El runner sale con código distinto de cero si falla una aserción. Los casos de `Money.nanos` fuera de rango verifican la regla publicada en Protobuf y pueden fallar con la implementación actual de Payment, que no valida el monto. Ver [el diseño de casos 3.3](../3.3-diseno-pruebas-integracion.md) para el alcance y las expectativas.

El contenedor del driver se llama `implementation-test`. El comportamiento de aislamiento y la salida por caso se resumen en [3.4](../3.4-implementacion-pruebas-integracion.md).

## Fixtures

- Carrito: producto `delivery2-product`, cantidad 2.
- Producto: precio de prueba 3 USD.
- Conversión: identidad para USD.
- Envío: cotización 2 USD y tracking `delivery2-tracking`.
- Correo: respuesta vacía exitosa.

Son datos técnicos para habilitar el flujo del componente consumidor; no representan valores de aceptación del producto.
