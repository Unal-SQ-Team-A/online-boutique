# U3 - Técnicas de pruebas de integración

**Fuente:** [PDF original](<../documents/[SQ_2026ii] - U3 - Integration Testing Techniques.pdf>)  
**Uso:** derivar pruebas desde la estructura, interfaces y flujos entre componentes.

## Diseño y selección

Para cada interacción se decide el alcance (subestructura), la perspectiva (técnica o de negocio), la fuente y técnica de derivación, y qué partes serán reales o sustituidas. Como no siempre es viable probar todas las subestructuras, se combinan criterios de riesgo, cobertura de conexiones e interfaces y cambios recientes.

## Técnicas principales

- **Conectividad:** compara la estructura desplegada con la arquitectura; verifica adjuntos y alcance de endpoints. Smoke tests ejecutan un intercambio mínimo antes de pruebas dependientes.
- **Interfaces y contratos:** comprueba operaciones, parámetros, tipos, precondiciones, resultados y errores. El contrato puede publicarlo el proveedor (*provider-driven*) o expresarlo cada consumidor (*consumer-driven*); documenta expectativas, pero no prueba por sí solo que el contrato refleje la necesidad real.
- **Datos de entrada/salida:** valida estructura, codificación, rangos, semántica, campos opcionales y transformaciones. Se pueden usar validación de esquemas y pruebas de ida y vuelta.
- **Protocolos, estado y tiempo:** cubre secuencias válidas e inválidas, estados, retrasos, orden, duplicados, pérdida y timeouts según el tipo de conector.
- **Inyección de fallos:** simula indisponibilidad, respuestas lentas o inválidas, mensajes perdidos y fallos de conectores; verifica propagación, contención y recuperación.
- **Flujos:** recorre escenarios principales, alternos y de error a través de varios componentes, observando intercambios para localizar fallos en interacciones.

## Cobertura de integración

Los criterios pueden medir cobertura de componentes, conectores, operaciones de interfaz, subestructuras o flujos. Los criterios de acoplamiento siguen valores definidos en un lado de un conector y usados en el otro. Como en pruebas de componente, cobertura mide extensión, no calidad de los oráculos.

## Entorno y ejecución

Los **stubs** sustituyen dependencias llamadas por el objeto; los **drivers** generan llamadas hacia el objeto. La estrategia de integración determina cuáles se necesitan. Sistemas externos pueden virtualizarse o sustituirse por registros; la fidelidad del doble limita las conclusiones. Contenedores y entornos efímeros con dependencias reales aportan fidelidad, pero consumen tiempo y recursos.

Controlar datos y configuración evita interferencias entre pruebas. En la tubería, ejecutar primero checks técnicos rápidos y luego flujos más amplios; conservar logs, trazas y capturas de intercambio para diagnosticar fallos.
