# Team A - Antecedente Project Delivery 1

**Fuente:** [solución del equipo](<../documents/team-A-p1.pdf>)  
**Uso:** antecedente obligatorio para analizar, diseñar, implementar o revisar Delivery 2.

## Alcance registrado

La entrega documenta la verificación a nivel de componente de seis componentes principales del sistema y un componente de interfaz:

- Payment Service.
- Shipping Service.
- Recommendation Service.
- Currency Service.
- Cart Service.
- Checkout Service.
- Frontend.

Los detalles exactos de contratos, ubicaciones y resultados deben verificarse en el PDF, no inferirse de esta ficha.

## Forma del trabajo

El documento contiene componentes y contratos, casos con identificadores, diseño de pruebas, dobles de prueba, aislamiento, ejecución, cobertura de ramas y resultados de mutación. Los casos de Checkout usan identificadores como CHECKOUT-001 a CHECKOUT-011.

En los componentes estudiados aparecen estrategias como:

- Stub para entradas indirectas o servicios externos.
- Mock para verificar llamadas o ausencia de llamadas.
- Fake o repositorio in-memory para controlar estado.
- MagicMock como sustituto configurable en pruebas de Python.

La taxonomía real de cada doble y su suposición deben comprobarse en la sección correspondiente del PDF.

## Cobertura y mutación

El informe presenta cobertura por componente y mutación en varios componentes. Esta información es evidencia de verificación de unidades, no evidencia de integración.

Para Delivery 2:

- Identificar qué interfaces reales de estos componentes son conectores.
- Probar subestructuras, no repetir llamadas internas.
- Comparar contratos con interacción observada.
- Diferenciar defectos del componente de defectos del conector.
- Preservar trazabilidad desde el trabajo previo.

## Uso correcto

Usar el documento para reconocer:

- Componentes existentes.
- Acciones y contratos previos.
- Dependencias sustituidas.
- Casos ya definidos.
- Riesgos o partes difíciles.

No reutilizar:

- Cobertura de componentes como cobertura de integración.
- Aserciones unitarias como oráculo de conector.
- Supuestos escritos como requisitos aprobados.
- Pruebas de un componente como flujos de integración o sistema.
