# Project Delivery 3 - Requisitos oficiales

**Fuente:** [entrega oficial](<../activities/[SQ_2026ii] - Project Delivery 3.pdf>)  
**Fecha límite:** viernes 11 de diciembre de 2026, 23:59.

## Objetivo

Aplicar verificación funcional a nivel de sistema: derivar pruebas end-to-end desde requisitos funcionales y ejecutarlas sobre el sistema desplegado como caja negra.

## Alcance

- Objeto: sistema completo desplegado.
- Estímulos en UI o API.
- Observación en la frontera.
- No inspeccionar internamente ni verificar rendimiento o seguridad.
- Funcionalidad, no componentes internos, como unidad de organización.

## Funcionalidades y requisitos

- Al menos cinco funcionalidades justificadas por riesgo.
- Cada requisito funcional expresado de forma verificable: FR-01, FR-02, etc.
- Indicar fuente de cada requisito.
- Requisitos reconstruidos por observación se marcan como supuestos.

## Diseño mínimo

- Curso principal y cursos excepcionales de cada funcionalidad.
- Partición de equivalencia.
- Análisis de valores límite.
- Transición de estados o tabla de decisión.
- Dos escenarios que encadenen varias funcionalidades.
- Identificador, funcionalidad, requisitos, técnica, entradas y resultado esperado.

## Implementación y ejecución

- Desplegar el sistema con un comando.
- Controlar datos y estado inicial.
- Automatizar UI con Selenium o Playwright.
- Usar Page Object.
- Esperar condiciones observables, no tiempos fijos.
- Asociar requisitos o IDs a cada prueba.
- Reportar inconclusa una prueba que no pudo ejecutarse por indisponibilidad.

## Adecuación

Reportar matriz de trazabilidad:

`requisito -> casos -> veredicto`

Indicar requisitos no verificados y analizar el riesgo residual. No existe umbral mínimo; se evalúa el análisis.

## Secciones del PDF

1. Equipo.
2. Sistema de software.
3. Funcionalidades y requisitos.
4. Diseño de pruebas.
5. Implementación y ejecución.
6. Adecuación.
7. Hallazgos.

## Material disponible

La guía indica Laboratorio 3 como referencia, pero no existe un PDF del Laboratorio 3 en `documents/` en el estado actual. Para ejecutar esta entrega usar las fichas U4 y el PDF oficial de Delivery 3; no inventar ni representar como realizado un laboratorio inexistente.
