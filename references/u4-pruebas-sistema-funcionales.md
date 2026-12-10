# U4 - Pruebas funcionales de sistema

**Fuente:** [PDF original](<../documents/[SQ_2026ii] - U4 - Functional System Testing.pdf>)  
**Uso:** diseñar pruebas funcionales end-to-end desde funcionalidades y requisitos.

## Unidades de análisis

Una funcionalidad es una unidad de comportamiento ofrecida a un actor, solicitada y observable independientemente. El objeto no es el componente interno, sino el comportamiento integrado que atraviesa componentes, capas y datos.

Una prueba funcional requiere:

- Punto de entrada.
- Estímulo y precondiciones.
- Observación en la frontera.
- Resultado esperado derivado del requisito.
- Criterio de veredicto: aprobado, fallido o inconcluso.

El interior se trata como caja negra. Esta independencia ayuda ante refactorizaciones, pero implica localización débil: un fallo indica comportamiento incorrecto, no el componente responsable.

## Proceso de derivación

1. Identificar funcionalidades y requisitos.
2. Convertir cada requisito en una propiedad observable.
3. Identificar condiciones principales, alternativas y excepcionales.
4. Elegir una técnica por condición.
5. Preparar datos y estado inicial.
6. Organizar pruebas cortas y escenarios de flujo.

Si una fuente falta o es ambigua, registrar la duda y resolverla con conocimiento del dominio. Una prueba derivada de una suposición debe señalarse como tal.

## Categorías funcionales

Cubrir según riesgo:

- Comportamiento correcto.
- Validación de entradas.
- Reglas de negocio y cálculos.
- Manipulación y persistencia de datos.
- Estados y secuencias.
- Manejo de errores.
- Comportamiento dependiente de autorización.
- Interacciones externas.
- Contenido y formato de resultados.

## Escenarios

- **Funcionalidad única:** casos principales, alternativos y excepcionales.
- **Flujo de trabajo:** encadena varias funcionalidades hasta completar un proceso.
- **Varios actores:** acciones que afectan a diferentes usuarios.
- **Varios sistemas:** mensajes o intercambios con sistemas externos.

Usar escenarios cortos para cobertura frecuente y pocos escenarios largos para flujos principales. Los escenarios largos pueden ser lentos, frágiles y difíciles de diagnosticar.

## Datos y estado

Preparar datos consistentes, aislar pruebas y restaurar el estado. Controlar valores variables como fechas e identificadores. Usar datos sintéticos o mascarados cuando datos reales sean sensibles.

Si el comportamiento persiste en almacenes invisibles para el usuario, observarlo por una interfaz o efecto permitido por la especificación, no mediante representación interna no comprometida.

## Puntos de entrada

| Punto | Ventaja | Riesgo |
|---|---|---|
| UI | Representa al usuario y el flujo visible | Lento y sensible al diseño |
| API | Rápido y estable | No verifica presentación |
| Canal de mensajes | Evalúa asincronía y sistemas externos | Necesita observación y tiempo |
| Archivo/lote | Ejercita procesos disparados | Depende de programación y datos |

## Oráculos y automatización

Los oráculos provienen de requisitos, reglas independientes y datos preparados. Las aserciones deben tolerar solo la variación permitida.

Automatizar regresión y flujos importantes; no automatizar todo ni pruebas de juicio visual o cambios frecuentes. Separar el propósito del caso de la mecánica de Selenium/Playwright con Page Objects y esperas sobre condiciones observables.

## Adecuación

Mantener una matriz de trazabilidad:

`requisito -> funcionalidad -> condición -> caso -> resultado`

Medir cobertura de requisitos, funcionalidades, escenarios, reglas, entradas y estados solo como alcance verificable. Complementar con profundidad de aserciones, diversidad de datos y riesgo residual.

En el reporte incluir versión, entorno, casos ejecutados, resultados, defectos, cobertura y riesgo residual. Para cerrar, exigir pruebas planificadas ejecutadas, criterios de cobertura aplicados y ausencia de defectos abiertos por encima del nivel acordado.
