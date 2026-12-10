# U2 - Técnicas de pruebas de componente

**Fuente:** [PDF original](<../documents/[SQ_2026ii] - U2 - Component Testing Techniques.pdf>)  
**Uso:** seleccionar un conjunto finito de casos y argumentar qué evidencia aporta.

## Selección de casos

El dominio de entrada suele ser demasiado grande para probarlo exhaustivamente. El diseño pasa de condiciones derivadas de la base de prueba a casos con entradas, precondiciones y resultados esperados; luego a pruebas ejecutables, veredictos y medidas.

Las familias de técnicas son complementarias:

- **Basadas en especificación:** verifican comportamiento requerido, pero no descubren por sí solas lo que la especificación omitió.
- **Basadas en estructura:** muestran qué partes del código se ejecutaron, pero no detectan requisitos ausentes.
- **Basadas en experiencia:** usan conocimiento y defectos previos.
- **Basadas en propiedades:** expresan propiedades generales y exploran entradas generadas.
- **Basadas en fallos:** miden si las pruebas detectan cambios que representan defectos plausibles.

## Técnicas basadas en especificación

- **Partición de equivalencia:** divide valores en clases de comportamiento esperado; representa cada clase válida e inválida.
- **Análisis de valores límite:** prueba el límite y valores adyacentes, donde errores de comparación son probables.
- **Tabla de decisión:** cubre combinaciones de condiciones y acciones; ayuda a descubrir reglas omitidas o contradictorias.
- **Transición de estados:** modela estados, eventos, guardas y transiciones; prueba estados, transiciones y secuencias válidas e inválidas.
- **Combinatoria:** limita la explosión de combinaciones cubriendo interacciones *t-wise*; pairwise cubre pares de parámetros.

## Cobertura estructural

La cobertura de sentencias exige ejecutar cada sentencia; la de ramas, cada resultado de decisión; la de condiciones, cada condición atómica en ambos valores. MC/DC comprueba que cada condición pueda cambiar independientemente el resultado de su decisión. La cobertura de caminos es difícil de completar con ciclos. La cobertura de flujo de datos examina definiciones y usos de variables.

Una cobertura alta no prueba que las aserciones sean correctas ni que las reglas requeridas estén implementadas. Un porcentaje solo se interpreta respecto del criterio declarado.

## Oráculos y mutación

Los oráculos pueden venir de especificación, cálculo independiente, propiedades generales, una implementación alternativa, relaciones metamórficas, resultados previos o juicio humano; cada uno tiene límites. Sin un resultado esperado decidible, la prueba no produce un veredicto útil.

En **mutation testing** se aplican operadores que introducen cambios plausibles. Un mutante queda *muerto* si alguna prueba falla, *sobrevive* si todas pasan y puede ser equivalente si no cambia el comportamiento observable. El *mutation score* es mutantes muertos / mutantes no equivalentes. Analizar supervivientes fortalece entradas y aserciones. Cobertura y mutación son complementarias: la primera encuentra código no ejercitado; la segunda, comportamiento ejecutado pero insuficientemente comprobado.

## Selección práctica

Combinar técnicas según especificación disponible, estructura, estados, interacciones, riesgo, costo y regulación: diseñar desde contratos, medir estructura, reforzar zonas débiles con mutación o propiedades y mantener los casos como regresión. Evitar perseguir porcentajes, omitir entradas inválidas o ignorar supervivientes.
