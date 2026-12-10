# U2 - Conceptos de pruebas de componente

**Fuente:** [PDF original](<../documents/[SQ_2026ii] - U2 - Component Testing Concepts.pdf>)  
**Uso:** definir el contrato del componente, aislarlo y evaluar la calidad de sus pruebas.

## Alcance y contrato

La prueba de componente es el nivel más detallado y de menor abstracción: verifica propiedades funcionales locales antes de integración. Un componente es la unidad con interfaz y comportamiento que puede ejecutarse separadamente con entradas controladas y resultados observables.

El contrato organiza las expectativas:

- **Precondición:** condición que debe cumplir quien invoca.
- **Postcondición:** garantía tras la operación cuando se cumplieron las precondiciones.
- **Invariante:** propiedad que debe mantenerse antes y después de las operaciones.
- **Comportamiento excepcional:** respuesta ante entradas inválidas o fallos.

Un contrato preciso da origen a condiciones de prueba y oráculos. Si una regla solo se infiere del código, el resultado demuestra consistencia con esa suposición, no conformidad con una especificación independiente.

## Estructura y calidad del caso

Un caso establece fixture/entorno, aplica el estímulo, observa el resultado, lo compara con el oráculo mediante aserciones y limpia el estado. Sus veredictos son **pass**, **fail** (desviación observada) o **error** (no se pudo completar, por ejemplo, al fallar la preparación).

Una buena prueba es aislada, repetible, rápida, autocontenida en su veredicto, enfocada y mantenible. La suite debería dar fallos atribuibles y evitar dependencia entre casos.

## Aislamiento y dobles

| Doble | Uso típico |
| --- | --- |
| Dummy | Completa una firma, pero no se usa. |
| Stub | Devuelve respuestas preparadas para controlar entradas indirectas. |
| Spy | Registra cómo se utilizó una dependencia. |
| Mock | Comprueba interacciones configuradas o el protocolo de llamadas. |
| Fake | Implementación simplificada pero funcional. |

La verificación de estado observa resultados y cambios; la verificación de interacción observa llamadas y secuencias. Usar dobles facilita control y diagnóstico, pero introduce supuestos sobre las dependencias; integración comprueba esos supuestos. Más aislamiento aumenta localización, pero puede reducir fidelidad.
La verificación de estado suele resistir mejor los cambios internos; la de interacción es necesaria cuando las llamadas o su orden forman parte del comportamiento que se debe comprobar.

## Testabilidad y determinismo

La testabilidad depende de **controlabilidad** (poder preparar estados y entradas) y **observabilidad** (poder comprobar salidas y efectos). Dependencias explícitas, bajo acoplamiento, separación de lógica e infraestructura, contratos claros y poco estado oculto la favorecen.

Fuentes comunes de no determinismo: reloj, azar, identificadores generados, red, sistema de archivos, concurrencia y orden de ejecución. Hacerlas explícitas o sustituirlas permite repetir pruebas. Las pruebas automatizadas deben correr con frecuencia; el costo de mantenerlas aumenta si son frágiles, lentas u oscuras.
