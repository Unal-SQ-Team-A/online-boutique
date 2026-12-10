# Project Delivery 1 - Requisitos oficiales

**Fuente:** [entrega oficial](<../activities/[SQ_2026ii] - Project Delivery 1.pdf>)  
**Fecha límite:** viernes 27 de noviembre de 2026, 23:59.

## Objetivo

Aplicar verificación a nivel de componente: identificar componentes, formalizar contratos, diseñar e implementar pruebas aisladas y evaluar adecuación.

## Alcance mínimo

- Al menos seis componentes.
- Incluir un componente de datos.
- Incluir un componente de lógica.
- Incluir al menos un componente de otro tipo: UI, API, CLI o similar.
- Selección justificada por riesgo.
- No incluir integración real, flujo end-to-end ni atributos no funcionales.

## Contratos

Por componente documentar precondiciones, postcondiciones, invariantes y comportamiento excepcional. Indicar fuente y marcar `(R)` para regla aprobada o `(A)` para supuesto, cuando se use el formato requerido.

## Diseño mínimo

Entre todos los componentes incluir:

- Partición de equivalencia.
- Análisis de valores límite.
- Transición de estados o tabla de decisión.
- Caso excepcional por cada componente.
- Identificador, componente, condición, técnica, entradas y resultado esperado.

Derivar los casos antes de implementar.

## Aislamiento

Para cada dependencia indicar doble utilizado: stub, mock, fake, spy o dummy. Explicar control de reloj, aleatoriedad y orden. Registrar supuestos de los dobles sobre dependencias reales.

## Implementación

- Framework por nivel.
- Pruebas aisladas, repetibles y auto-verificables.
- Tag o asociación con el identificador del caso.
- Un comando ejecuta todas las suites y presenta veredicto por prueba.

## Adecuación

- Cobertura de ramas por componente.
- Explicar código no ejecutado.
- Mutación en al menos dos componentes.
- Reportar mutation score y mutantes supervivientes.
- Explicar qué pruebas se fortalecieron.

No existe umbral mínimo; se evalúa el análisis.

## Secciones del PDF

1. Equipo.
2. Sistema de software.
3. Tabla de componentes.
4. Contratos.
5. Diseño de pruebas.
6. Aislamiento.
7. Implementación y ejecución.
8. Adecuación.
9. Hallazgos.
