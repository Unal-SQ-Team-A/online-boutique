# U4 - Conceptos y técnicas de pruebas de sistema

**Fuente:** [PDF original](<../documents/[SQ_2026ii] - U4 - System Testing Concepts and Techniques.pdf>)  
**Uso:** clasificar pruebas de sistema, diseñar casos desde requisitos y evaluar la adecuación sin confundir niveles, técnicas ni cobertura.

## Objeto y frontera

Las pruebas de sistema verifican el sistema integrado y desplegado contra requisitos del sistema. La entrada se aplica en un punto de entrada (UI, API, mensaje, archivo o proceso programado) y el resultado se observa en la frontera. El interior no pertenece al veredicto.

Se diferencian de componente e integración:

| Nivel | Objeto | Aplicación | Observación |
|---|---|---|---|
| Componente | Una unidad | Operación del componente | Estado o salida de la unidad |
| Integración | Subestructura de componentes y conector | Conector o interfaz | Interacción y respuesta remota |
| Sistema | Sistema desplegado completo | Punto de entrada externo | Respuesta, efectos visibles y mensajes externos |
| Aceptación | Sistema en el contexto real | Procesos operativos del usuario | Utilidad y satisfacción de la necesidad |

Las pruebas funcionales de sistema son la parte funcional del nivel formal de sistema. La pirámide de desarrollo es una representación distinta: sus pruebas end-to-end corresponden a esa parte funcional y las pruebas de cualidades ocupan su parte no funcional. No presentar end-to-end como un quinto nivel formal.

## Fuente de pruebas y trazabilidad

La base de pruebas puede incluir especificaciones, casos de uso, historias de usuario, reglas de negocio, procesos, contratos de interfaces y datos externos. Los requisitos incompletos o ambiguos limitan la calidad de las pruebas.

Mantener trazabilidad entre:

1. Requisito o propiedad observable.
2. Funcionalidad o escenario.
3. Condición de prueba.
4. Caso de prueba.
5. Resultado ejecutado y defecto encontrado.

## Diseño basado en especificación

- **Partición de equivalencia:** dividir entradas en clases con comportamiento esperado equivalente.
- **Análisis de valores límite:** probar límites y valores adyacentes de rangos.
- **Tablas de decisión:** cubrir combinaciones relevantes de condiciones y acciones.
- **Máquinas de estados:** derivar estados, eventos y transiciones.
- **Uso y escenarios:** cubrir el curso principal, alternativos y excepcionales.
- **Combinatoria:** limitar el conjunto usando cobertura t-wise cuando interactúan varios parámetros.
- **Pruebas basadas en modelos:** generar casos desde un modelo disponible.
- **Procesos de negocio:** recorrer rutas definidas por el proceso.

Las técnicas basadas en experiencia —error guessing, exploración y listas de comprobación— complementan las técnicas de especificación cuando esta es débil.

## Adecuación

Evaluar cobertura de requisitos, funcionalidades, escenarios, reglas, clases de entrada y estados según corresponda. La cobertura describe extensión, no demuestra suficiencia de los oráculos ni ausencia de defectos.

Dirigir profundidad por riesgo: funciones críticas, complejas, frecuentes o históricamente defectuosas reciben más pruebas y ejecución más temprana.

## Oráculos y entorno

El oráculo puede provenir del requisito, una regla independiente, datos preparados, una implementación de referencia o una relación metamórfica. Las aserciones deben ser precisas sin rechazar variaciones permitidas.

El entorno debe parecerse a producción en configuración, versiones, datos, red y sistemas externos. Cualquier diferencia conocida es una limitación que afecta la transferencia de los resultados.

## Ejecución, estabilidad y mantenimiento

- Registrar versión, entorno, datos, entradas, observaciones y veredicto.
- Considerar inconclusa una prueba que no pudo ejecutarse por disponibilidad o datos.
- Esperar condiciones observables, no tiempos fijos.
- Aislar datos y estado entre pruebas.
- Sustituir sistemas externos inestables solo registrando el impacto en fidelidad.
- Automatizar principalmente regresión, flujos principales y conjuntos con muchos datos.
- Mantener la automatización separando intención de prueba y mecánica de UI/API.

## Límites y riesgos

No usar pruebas de sistema para compensar cobertura faltante en componentes o integración. No exagerar el número de end-to-end: son lentos y frágiles. Un fallo en este nivel confirma comportamiento incorrecto pero puede requerir pruebas inferiores para localizarlo.
