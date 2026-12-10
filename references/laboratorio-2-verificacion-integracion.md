# Laboratorio 2 - Verificación a nivel de integración

**Fuente:** [guía original](<../documents/[SQ_2026ii] - Laboratory 2.pdf>)  
**Uso:** patrón de ejecución para Project Delivery 2.

## Objeto de prueba

El laboratorio ya no prueba componentes solos. El objeto es una subestructura formada por al menos dos componentes reales y el conector que los une. Componentes y conectores internos deben ser reales. Solo se sustituyen partes externas.

No presentar pruebas unitarias o end-to-end externas como evidencia de integración.

## Subestructuras y estrategia

La estrategia puede combinar integración ascendente, descendente o incremental. Los pasos se justifican por el orden de disponibilidad, riesgo y localización.

Conceptos operativos:

- **Stub:** responde desde el lado llamado.
- **Driver:** ejecuta o llama desde el lado cliente.
- **WireMock o contenedor:** puede virtualizar un sistema externo.
- **Testcontainers:** crea dependencias reales efímeras.

Documentar qué parte es real, qué parte se sustituye y qué supuesto representa la sustitución.

## Entorno efímero

El laboratorio usa red, puerto y dependencia creados por la prueba. Evitar direcciones y puertos fijos. Separar datos y limpiar el entorno.

Un único comando debe:

1. Crear entorno.
2. Ejecutar suites.
3. Destruir o limpiar recursos.
4. Reportar cada prueba.

## Contratos bilaterales

Para un conector revisar:

- Operación o mensaje.
- Formato de datos.
- Errores.
- Límites y tiempos.
- Expectativas del consumidor.
- Cumplimiento del proveedor.

El contrato genera contratos derivados o virtuales solo si conserva compatibilidad. La prueba bilateral debe observar ambos lados o el intercambio real.

## Técnicas ilustradas

- Conectividad.
- Datos de entrada y salida.
- Límites y formatos.
- Estado y secuencia.
- Retrasos y tiempos.
- Inyección de fallos:
  - Respuesta de error.
  - Respuesta lenta.
  - Conector caído o pérdida.
- Flujos de negocio entre varios componentes.

Los defectos introducidos pueden incluir renombrar campos, cambiar formatos o estrechar límites en una sola parte.

## Evidencia válida

Una prueba es válida para integración si observa la interacción, el conector o la parte opuesta. Una respuesta exitosa del cliente no basta si no se verifica que el intercambio cumplió el contrato.
