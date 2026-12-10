# Delivery 3 — 3.1 Funcionalidades y requerimientos

## Alcance

Se selecciona un flujo continuo de compra: **explorar productos → agregar al carrito → revisar el carrito → completar el checkout → ver la confirmación**. Así se verifica el recorrido principal sin detener ni deshabilitar servicios que puedan afectar otros procesos. La ejecución usará una sesión y datos de prueba aislados.

El Laboratorio 3 no está disponible en los archivos del repositorio. Se toma como guía la estructura concisa de requisitos de Delivery 3 y el enfoque de pruebas funcionales de sistema de U4. No se encontró documentación detallada de reglas de negocio; por ello, los criterios inferidos de la interfaz o del código se marcan como **SUPUESTO**.

## Funcionalidades y requisitos

| ID | Funcionalidad | Requisito verificable | Riesgo y fuente |
| --- | --- | --- | --- |
| F-01 / FR-01 | Explorar el catálogo y seleccionar un producto. | Desde la página inicial, el usuario puede abrir un producto disponible y consultar su información. **SUPUESTO:** los campos mínimos se confirman con el catálogo y la interfaz desplegada. | Un catálogo o producto inaccesible bloquea la compra. [README](../../README.md); detalle inferido de [handlers.go](../../src/frontend/handlers.go). |
| F-02 / FR-02 | Agregar el producto al carrito. | Al agregar el producto, el carrito de la misma sesión muestra el producto y la cantidad seleccionada. **SUPUESTO:** no se define aquí una cantidad máxima. | Una selección perdida o asociada a otra sesión interrumpe el flujo. [README](../../README.md); [prueba de flujo existente](../../tests/integration/s4_flow/flow_integration_test.go). |
| F-03 / FR-03 | Revisar el carrito. | El carrito muestra los productos agregados y sus cantidades, junto con los importes y el costo de envío presentados por el sistema. **SUPUESTO:** no se fija una fórmula de total, redondeo o conversión de moneda. | Una vista incompleta puede llevar a confirmar una compra incorrecta. Comportamiento observado en [handlers.go](../../src/frontend/handlers.go). |
| F-04 / FR-04 | Enviar la orden desde el checkout. | Con el carrito y los datos requeridos completos, al enviar el formulario el sistema procesa la orden y presenta su resultado. **SUPUESTO:** los campos y validaciones se confirmarán en la interfaz, pues no hay especificación funcional detallada. | El checkout coordina el cierre de la compra y sus servicios relacionados. [README](../../README.md); flujo de compra en [handlers.go](../../src/frontend/handlers.go). |
| F-05 / FR-05 | Consultar la confirmación de la orden. | En `TC-SYS-01`, el usuario compra Sunglasses (`OLJCESPC7Z`, USD 19.99), un artículo del catálogo. Antes del checkout se verifica SKU y cantidad en el carrito. Después, la confirmación muestra “Your order is complete!”, número de confirmación, número de rastreo y total pagado; este total coincide con el total mostrado en el carrito. La pantalla de confirmación no presenta la lista de artículos. **SUPUESTO:** se compara con el total visible del carrito; no se establece una fórmula de cálculo independiente. | El artículo y su precio están en [products.json](../../src/productcatalogservice/products.json); los campos visibles están en [order.html](../../src/frontend/templates/order.html); el caso está en [shopping-flow.spec.ts](./tests/shopping-flow.spec.ts) y el importe se calcula en [handlers.go](../../src/frontend/handlers.go). |

## Condiciones de ejecución

- Ejecutar las cinco funcionalidades en secuencia, dentro de la misma sesión de prueba.
- Usar datos sintéticos aislados; no modificar datos ni sesiones de otros usuarios.
- Mantener los servicios activos. Si el entorno no está disponible, registrar el caso como **inconcluso**; no detener ni deshabilitar procesos para ejecutarlo.
- Verificar resultados en la interfaz, como caja negra. Las reglas de importes y validación marcadas como supuesto requieren confirmación antes de usarse como oráculo.

## Referencias

- [Requisitos oficiales de Delivery 3](../../references/project-delivery-3-requisitos.md).
- [Pruebas funcionales de sistema U4](../../references/u4-pruebas-sistema-funcionales.md).
- [Requisitos del producto](../../docs/product-requirements.md).
