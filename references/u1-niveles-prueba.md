# U1 - Niveles de prueba

**Fuente:** [PDF original](<../documents/[SQ_2026ii] - U1 - Software Testing Levels.pdf>)  
**Uso:** diferenciar el objeto y la evidencia de cada nivel.

## Conceptos

Una prueba ejecuta el objeto con entradas seleccionadas y compara el comportamiento observado con un resultado esperado. Como el dominio suele ser demasiado grande para probarlo exhaustivamente, las pruebas pueden revelar defectos, pero un conjunto finito no demuestra su ausencia.

Términos útiles:

- **Base de prueba:** requisitos, diseño, interfaces, modelos o código de los que se derivan condiciones.
- **Caso de prueba:** precondiciones, entradas, acciones y resultados esperados para una condición.
- **Oráculo:** fuente que permite decidir si el resultado observado es correcto.
- **Suite:** conjunto de casos ejecutados juntos.
- **Criterio de adecuación:** regla para valorar si el conjunto de pruebas es suficiente.

## Los cuatro niveles

| Nivel | Objeto | Base principal | Pregunta |
| --- | --- | --- | --- |
| Componente | Función, clase, módulo o unidad aislada | Diseño detallado, código y contrato | ¿La unidad cumple su especificación? |
| Integración | Interacciones e interfaces entre componentes o sistemas | Arquitectura e interfaces | ¿Los elementos colaboran según lo acordado? |
| Sistema | Producto integrado completo | Requisitos del sistema y casos de uso | ¿El sistema satisface sus requisitos? |
| Aceptación | Sistema en contexto de uso | Necesidades, procesos y criterios acordados | ¿Es apto para el uso previsto? |

Los primeros tres niveles son principalmente verificación contra especificaciones. Aceptación se orienta principalmente a validación frente a las necesidades.
La relación entre artefactos y niveles suele representarse con el modelo en V, pero no obliga a un ciclo secuencial: los niveles pueden repetirse por incremento y ejecutarse concurrentemente en partes distintas.

## Diferencias y estrategias

- **Componente:** localiza con precisión errores de lógica, cálculo, límites y manejo de datos. Se aísla mediante dobles y suele ser rápido y automatizable.
- **Integración:** busca incompatibilidades de interfaz, formato, secuencia, tiempos y manejo de errores. Incluye integración de componentes de un sistema y de sistemas externos.
- **Sistema:** verifica flujos completos y atributos como rendimiento, seguridad, fiabilidad y usabilidad, a menudo en un entorno parecido al de producción.
- **Aceptación:** sustenta la decisión de aceptación; puede ser de usuario, operacional, contractual o regulatoria, e incluir pruebas alfa o beta.

La integración puede ser *bottom-up*, *top-down*, *sandwich*, *big bang* o incremental. El material destaca que los enfoques incrementales facilitan atribuir fallos a los cambios recientes; la estrategia debe responder a arquitectura y riesgo.

## Organización

Los niveles corresponden a artefactos distintos, pero pueden aplicarse iterativamente y en paralelo para incrementos diferentes. Definir criterios de entrada y salida, automatizar pruebas repetibles y priorizar riesgos. La pirámide de pruebas representa muchas pruebas rápidas de componente, menos pruebas de integración y pocas pruebas de sistema; la proporción real depende de arquitectura y riesgos.

Los tipos de prueba —funcional, no funcional, estructural, confirmación y regresión— pueden aparecer en distintos niveles. No confundir un nivel (qué se prueba) con una técnica (cómo se seleccionan casos).
