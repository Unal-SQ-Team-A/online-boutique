# U1 - Verificación y validación

**Fuente:** [PDF original](<../documents/[SQ_2026ii] - U1 - Software Verification and Validation.pdf>)  
**Uso:** determinar contra qué referencia se evalúa el producto y qué evidencia respalda una conclusión.

## Distinción central

- **Verificación:** evidencia objetiva de que las propiedades del producto cumplen los requisitos especificados: “¿se construye correctamente el producto?”.
- **Validación:** evidencia objetiva de que el producto satisface las necesidades para su uso previsto: “¿se construye el producto correcto?”.

No son sinónimos. Un producto puede cumplir una especificación que no representa la necesidad, o parecer útil sin cumplir la especificación. Se necesitan ambas perspectivas.

## Técnicas y ciclo de vida

Verificación y validación son procesos que declaran qué se evalúa y contra qué referencia; las técnicas generan la evidencia. Entre ellas están revisiones e inspecciones, análisis estático, verificación formal, simulación, demostración, pruebas y monitoreo operacional. Las técnicas estáticas no ejecutan el software y pueden aplicarse a requisitos y diseño; las dinámicas ejecutan software o modelos y observan comportamiento.

La verificación se extiende a cada artefacto: requisitos respecto a necesidades, diseño respecto a requisitos, código respecto a diseño y especificación, integración respecto a arquitectura e interfaces, y sistema respecto a requisitos. En mantenimiento se repiten análisis de impacto, pruebas de confirmación y regresión.

## Evidencia, cobertura y riesgo

- La verificación es parcial: el conjunto de comportamientos posibles suele ser demasiado grande para examinarlo por completo.
- La **cobertura** expresa qué proporción de un conjunto definido se ejercitó o examinó (por ejemplo, requisitos, escenarios, sentencias o ramas). Mide extensión respecto de un criterio, no la calidad del producto ni la fuerza de las aserciones.
- Un **oráculo** decide si el resultado es correcto. Puede derivarse de especificaciones, propiedades, una referencia independiente, versiones previas o juicio humano; cada fuente tiene limitaciones.
- El resultado debe comunicar la confianza obtenida y el riesgo residual: lo que aún puede fallar y la probabilidad e impacto estimados.

## Organización recomendada

Planificar artefactos, propiedades, técnicas, criterios de terminación, entornos, responsabilidades y registros. Mantener trazabilidad entre necesidades, requisitos, diseño, código y pruebas para detectar requisitos sin evidencia y evaluar impactos de cambios. El grado de independencia del evaluador y el rigor dependen de la integridad y las consecuencias de fallo.

**Advertencia:** una cifra de cobertura aislada, una prueba sin oráculo o una verificación desconectada de los requisitos no justifican una conclusión de calidad.
