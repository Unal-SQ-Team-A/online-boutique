# U3 - Conceptos de pruebas de integración

**Fuente:** [PDF original](<../documents/[SQ_2026ii] - U3 - Integration Testing Concepts.pdf>)  
**Uso:** identificar qué interacciones probar y cómo organizar su integración.

## Objeto de prueba

La integración verifica interacciones, no una unidad aislada: componentes correctos por separado pueden fallar juntos por supuestos incompatibles sobre interfaces, datos, secuencia, tiempos, errores o recursos compartidos. La base principal es arquitectura, contratos e interfaces.

Elementos de la estructura:

- **Componente:** unidad de cómputo o almacenamiento.
- **Puerto/interfaz:** punto y conjunto de operaciones o mensajes para interactuar.
- **Conector:** llamada, canal, almacenamiento compartido o flujo que media el intercambio.
- **Rol/adjunto:** expectativas del conector y su vinculación al puerto.
- **Subestructura:** conjunto conectado de al menos dos componentes y un conector; es la unidad mínima con interacción que probar.

El número de subestructuras crece rápidamente con conectores y topología, por lo que la selección debe justificarse por riesgo, cobertura requerida o cambios.

## Perspectivas y defectos

- **Técnica:** conectividad, compatibilidad de interfaz, entradas/salidas y contratos.
- **De negocio:** flujos de varios componentes que realizan una función del sistema.

La perspectiva técnica suele verificarse primero: una conexión o dato inválido impide que el flujo funcione. Defectos típicos incluyen conexiones mal configuradas, interfaces incompatibles, datos con unidades o semántica distinta, protocolos y secuencias incorrectos, tiempos de espera, concurrencia, propagación de errores, diferencias de entorno y comportamiento emergente.

La integración de componentes dentro de un sistema ocurre en un entorno más controlado; la integración de sistemas depende de partes externas cuya disponibilidad y comportamiento pueden estar fuera del control del equipo.

## Estrategias

| Estrategia | Orden | Consideración |
| --- | --- | --- |
| *Bottom-up* | Desde componentes de bajo nivel hacia arriba | Usa drivers; verifica comportamiento de usuario más tarde. |
| *Top-down* | Desde componentes de alto nivel hacia abajo | Usa stubs; muestra flujos globales temprano. |
| *Sandwich* | Top-down y bottom-up convergen | Permite progreso paralelo, con coordinación adicional. |
| *Big bang* | Combina todo de una vez | Fácil de iniciar, difícil localizar fallos y deja defectos para tarde. |
| Incremental/continua | Agrega y verifica en pasos pequeños | Facilita atribución al último cambio; requiere automatización. |

La arquitectura, riesgo, disponibilidad, costo de stubs/drivers y facilidad de localizar fallos determinan la estrategia. El criterio tipo pirámide ubica muchas pruebas de componente, menos de integración y pocas de sistema, sin reemplazar el análisis de riesgo.
