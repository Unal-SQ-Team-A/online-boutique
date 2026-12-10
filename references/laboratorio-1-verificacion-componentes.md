# Laboratorio 1 - Verificación a nivel de componente

**Fuente:** [guía original](<../documents/[SQ_2026ii] - Laboratory 1.pdf>)  
**Uso:** patrón de ejecución para Project Delivery 1.

## Alcance

El laboratorio prueba unidades de forma experimental y aislada. El objeto puede ser una clase, función, módulo o pequeño conjunto cohesionado. El objetivo es atribuir el resultado al contrato de la unidad, sustituyendo dependencias externas.

No entregar pruebas de integración ni flujos end-to-end como si fueran pruebas de componente.

## Patrón de cada prueba

`fixture -> estímulo -> aserción contra oráculo -> limpieza`

Cada prueba debe documentar fixture, entrada, precondiciones, observación, resultado esperado y limpieza.

## Contratos y casos

Extraer:

- Precondiciones.
- Postcondiciones.
- Invariantes.
- Comportamiento excepcional.
- Fuente de cada cláusula.

Inferencias obtenidas solo del código se marcan como supuestos. Derivar casos antes de implementar.

## Dobles y oráculos

Ejemplos del laboratorio:

- Stub de reloj para controlar una fecha fija.
- Fake de repositorio para verificar estado.
- Mock de repositorio para verificar interacción o ausencia de llamada.
- Stub global de API o módulo para probar UI sin servidor.

Usar aserciones de estado cuando el contrato describe resultados y aserciones de interacción cuando comunica el protocolo requerido.

## Ambientes ilustrados

El laboratorio usa varios marcos y estrategias:

- Backend: pytest, mocks, stubs y limpieza/rollback.
- Frontend: Vitest y Testing Library.
- UI sin servidor: sustitución de API y respuestas controladas.
- Contenedores o bases aisladas: cuando el repositorio real participa.

Los dobles son modelos de la dependencia real. Registrar qué parte de su comportamiento se supone y contrastarla posteriormente.

## Ejecución reproducible

- Suites aisladas y repetibles.
- Datos controlados.
- IDs de caso visibles o asociados a pruebas.
- Veredicto por prueba.
- Un comando o flujo único cuando exista un delivery.

## Adecuación

El laboratorio guía cobertura estructural y mutación:

- Cobertura de ramas para analizar no ejecutado.
- Mutación para evaluar si las aserciones detectan cambios.
- Analizar supervivientes y equivalentes; explicar fortalecimiento posterior.

Cobertura alta no sustituye un oráculo adecuado.
