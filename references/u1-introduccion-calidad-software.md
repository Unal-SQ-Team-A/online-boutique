# U1 - Introducción a la calidad del software

**Fuente:** [PDF original](<../documents/[SQ_2026ii] - U1 - Introduction to Software Quality.pdf>)  
**Uso:** consulta rápida de conceptos de calidad; la ficha resume, no reemplaza el material.

## Ideas principales

- La calidad es el grado en que las características inherentes satisfacen requisitos. Depende de quién necesita el software y del contexto; no es una propiedad absoluta.
- Las perspectivas de calidad son complementarias: conformidad con una especificación, aptitud para el uso, características medibles del producto, calidad del proceso y valor para quienes construyen, usan u operan el producto.
- Se distinguen calidad del proceso, calidad del producto y calidad en uso. Un buen proceso no garantiza automáticamente un buen producto ni una buena experiencia en cualquier contexto.
- Los modelos de calidad aportan vocabulario, ayudan a identificar requisitos y permiten definir medidas. El material presenta ISO/IEC 25010:2023 con nueve características del producto: adecuación funcional, eficiencia de desempeño, compatibilidad, capacidad de interacción, fiabilidad, seguridad (*security*), mantenibilidad, flexibilidad y protección frente a daños (*safety*).
- La calidad en uso considera los resultados de la interacción en un contexto: efectividad, eficiencia, satisfacción, libertad frente al riesgo y cobertura del contexto previsto.

## Necesidades, requisitos y propiedades

El ciclo de calidad conecta tres elementos:

1. **Necesidades:** lo que las partes interesadas requieren para resolver su problema.
2. **Requisitos:** lo que la organización registra que el producto debe hacer y cómo debe comportarse.
3. **Propiedades:** lo que el producto realmente hace y es.

Los problemas pueden aparecer entre necesidades y requisitos (la especificación no representa la necesidad) o entre requisitos y propiedades (el producto no cumple lo especificado). Un requisito de calidad útil debe ser específico, medible, alcanzable y trazable a una necesidad. Las propiedades funcionales se evalúan contra resultados esperados; las de calidad, contra medidas y umbrales bajo condiciones indicadas.

## Calidad durante el ciclo de vida

- La calidad se trabaja desde la identificación de necesidades hasta operación y mantenimiento: revisiones, análisis, pruebas y seguimiento son actividades complementarias.
- Distingue **error** (acción humana), **defecto/falla del artefacto** (imperfección introducida) y **fallo** (comportamiento observable incorrecto durante la ejecución). Un defecto puede existir sin producir un fallo en cada ejecución.
- Detectar defectos temprano suele reducir el costo de corregirlos; el costo exacto debe estimarse con datos del proyecto.
- Aseguramiento de calidad evalúa y mejora el proceso; control de calidad evalúa el producto. La gestión define objetivos, planificación y mejora.
- El costo de calidad incluye prevención, evaluación y fallos internos y externos. El rigor y el esfuerzo deben ser proporcionales al riesgo: probabilidad e impacto del fallo.

## Aplicación práctica

Antes de probar, especificar la característica, la condición bajo la que se mide y el criterio de aceptación. No asumir que una propiedad no documentada está garantizada. Priorizar componentes e interacciones por criticidad, probabilidad de defecto y consecuencias.
