# Project Delivery 2 - Requisitos oficiales

**Fuente:** [entrega oficial](<../activities/[SQ_2026ii] - Project Delivery 2.pdf>)  
**Fecha límite:** viernes 4 de diciembre de 2026, 23:59.

## Objetivo

Aplicar verificación a nivel de integración: identificar componentes y conectores, seleccionar subestructuras, definir una estrategia y probar interacciones reales.

## Alcance

El objeto es una subestructura con al menos dos componentes y el conector entre ellos. Dentro de la subestructura, componentes y conector deben ser reales. Solo pueden sustituirse componentes externos.

Excluidos:

- Prueba de un componente aislado.
- Prueba end-to-end iniciada solo por la interfaz externa.
- Rendimiento y otros atributos no funcionales.

## Regla de precedencia

Para cada acción de Delivery 2, consultar el antecedente [team-A-p1.pdf](<../documents/team-A-p1.pdf>) y relacionar componentes, contratos y pruebas previas con interfaces y flujos nuevos. No tratar la cobertura de componentes como evidencia de integración.

## Estructura mínima

- Diagrama de componentes y conectores.
- Tabla con conector, componentes unidos, tipo e interfaz.
- Al menos cuatro subestructuras.
- Una subestructura con almacén de datos.
- Una subestructura con comunicación de red entre componentes.
- Justificación por riesgo y riesgo residual de no seleccionadas.

## Estrategia y contratos

Indicar bottom-up, top-down, sandwich o incremental. Enumerar pasos y dobles/drivers por paso.

Por conector documentar operación/mensaje, formato, errores y tiempos, con fuente. Supuestos inferidos del código se marcan explícitamente.

## Diseño mínimo

Incluir entre las subestructuras:

- Conectividad para cada conector.
- Interfaces y datos, con límites.
- Contrato bilateral de al menos un conector.
- Tres fallos inyectados.
- Dos flujos de negocio que atraviesen al menos tres componentes: flujo principal y error.
- Identificador, subestructura, conector, aspecto, técnica, entradas y resultado esperado.

## Entorno y ejecución

- Dependencias reales creadas por pruebas en entorno efímero.
- Sin direcciones o puertos fijos.
- Datos aislados entre pruebas.
- ID asociado a cada caso.
- Oráculo que observe el conector o el otro lado.
- Un comando por suite crea entorno, ejecuta y reporta.

## Adecuación

- Cobertura de interacciones: conectores, operaciones y flujos.
- Explicar lo no cubierto.
- Introducir al menos tres defectos de interacción y reportar qué prueba los detectó.
- Fortalecer pruebas que no detectaron fallos.

## Secciones del PDF

1. Equipo.
2. Sistema de software.
3. Estructura y subestructuras.
4. Estrategia y contratos.
5. Diseño de pruebas.
6. Entorno, implementación y ejecución.
7. Adecuación.
8. Hallazgos.
