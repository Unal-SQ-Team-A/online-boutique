# Entrega 4 — Verificación no funcional a nivel de sistema

## Equipo

**Equipo A**

- Nicolás Romero Niño
- Juan Camilo Mora Pulido
- Tania Gissell Quijano Gonzalez
- Julián David Rivas Sánchez
- Nelson Fernando Ferrucho
- Julián Cipamoncha Rincón
- Alejandra Mendoza Aguilera

## Sistema de software y versión

**Online Boutique** es una tienda web compuesta por microservicios. El objeto de prueba es la aplicación completa, desplegada mediante `system-test/docker-compose.yml`; el frontend es su punto de entrada público.

- Repositorio: <https://github.com/Unal-SQ-Team-A/online-boutique>
- Rama/versión: `test/project-delivery-4`, basada en el commit `ae317bb9`
- Comando de despliegue: `docker compose -f system-test/docker-compose.yml up -d --build`

## Entorno y validez de las mediciones

El entorno de prueba es Docker Desktop con contenedores Linux, Docker Engine 29.8.0, Docker Compose 5.5.1, 8 CPU y aproximadamente 7,7 GiB de memoria reportados a Docker. El frontend se publica en el puerto 8080. Las pruebas se ejecutan localmente en el mismo equipo que la aplicación y el generador de carga; por tanto, los resultados describen este entorno y no deben extrapolarse a la capacidad de producción.

El generador de carga es k6 0.55.0. Antes de cada corrida medida, `reset_state` inicia los servicios de Compose, espera al frontend y ejecuta `FLUSHALL` en Redis. QS-1 y QS-2 usan un calentamiento de 10 segundos con 5 VUs, excluido de la medición. Los escenarios medidos se repiten tres veces por defecto. Los umbrales marcados como **(A)** son supuestos del equipo, no SLO de producción.

## Escenarios de atributos de calidad

| ID / atributo | Fuente | Estímulo | Artefacto | Entorno | Respuesta | Medida / umbral |
|---|---|---|---|---|---|---|
| QS-1 Rendimiento | Usuarios virtuales generados por k6 | Solicitudes normales a la tienda: 50% inicio, 25% producto, 15% agregar al carrito y 10% carrito; 20 VUs durante 60 s; espera de 1 s entre solicitudes | Sistema desplegado completo, accedido por el frontend | Redis reiniciado, servicios disponibles y calentamiento de 10 s | El sistema atiende las solicitudes sin demoras ni errores inaceptables | p95 < 300 ms y tasa de solicitudes fallidas < 1% (A); se reporta throughput |
| QS-2 Escalabilidad | Usuarios virtuales generados por k6 | La misma mezcla de solicitudes con 20, 50, 100, 200 y 400 VUs; 30 s por nivel y espera de 1 s | Sistema desplegado completo, accedido por el frontend | Reinicio de datos y calentamiento antes de cada corrida; 3 corridas por nivel | El throughput crece al aumentar la concurrencia sin latencia ni errores inaceptables | p95 < 300 ms y tasa de solicitudes fallidas < 1% en cada nivel (A). Knee operacional: primer nivel cuya mediana de solicitudes/s por VU cae al menos 20% frente al nivel anterior (A). Máximo probado: 400 VUs |
| QS-3 Confiabilidad | Inyector de fallos y cliente que consulta continuamente el carrito | Interrupción, reinicio y recreación de Redis; terminación del proceso de cartservice; un fallo por corrida | Redis/cartservice y tienda completa | Sistema Compose desplegado; carrito preparado para el cliente; tres corridas por modo de fallo | El cliente recibe respuestas, el sistema se recupera y el carrito se conserva | Respuesta más lenta < 2 s, recuperación <= 15 s después de retirar el fallo y carrito conservado (A) |
| QS-4 Seguridad | Evaluador no autenticado y analizadores estáticos, de dependencias y dinámicos | Control de cookie de sesión, acceso entre sesiones, entrada reflejada, redirección externa, datos inválidos en checkout y puertos expuestos; Semgrep, Trivy y ZAP | Superficie del frontend, código fuente, imágenes y configuración de Compose | Despliegue local autorizado; resultados almacenados para triage | Ninguna explotación exitosa; cada hallazgo se confirma o se clasifica como falso positivo | Cero explotaciones exitosas (A); cada resultado de herramienta requiere una decisión de triage documentada |
| QS-5 Modificabilidad | Desarrollador que modifica datos de monedas admitidas | Agregar una moneda antes y después de aplicar la táctica de localización; ejecutar pruebas de currencyservice y del sistema | Código y pruebas de currencyservice y componentes relacionados | Repositorio en su versión base y sistema Compose desplegado | El cambio se implementa, prueba y despliega | Contar componentes/archivos de código afectados, pruebas cambiadas, resultados y tiempo. Objetivo estructural tras la táctica: solo cambia el componente fuente currencyservice (A) |
| QS-6 Desplegabilidad / disponibilidad | Desarrollador que redespliega shippingservice mientras un cliente usa el carrito | Agregar un comentario sin efecto funcional y reconstruir/redesplegar shippingservice | Despliegue de shippingservice observado a través de `/cart`, que solicita una cotización de envío | Sistema Compose desplegado; cliente y sonda de disponibilidad con carritos preparados | El servicio vuelve a estar disponible y los usuarios siguen recibiendo respuestas correctas del carrito | Se recrea exactamente 1 contenedor; `/cart` vuelve a responder HTTP 200 en <= 180 s; disponibilidad muestreada >= 99%; interrupción más larga < 5 s (A) |

## Diseño y ejecución de las pruebas

| ID | Generador y punto de aplicación | Preparación / calentamiento | Instrumento y regla de veredicto |
|---|---|---|---|
| QS-1 | k6, `quality/performance/load.js`; solicitudes HTTP al frontend | `reset_state`; calentamiento k6; 20 VUs durante 60 s de medición | JSON de resumen k6; p95 de `http_req_duration` y tasa `http_req_failed`; `quality/summarize.py` calcula medianas |
| QS-2 | El mismo script k6; cinco niveles de carga hasta 400 VUs | `reset_state` antes de cada repetición; calentamiento antes de la carga; métricas de Docker durante k6 | JSON k6 y CSV de estadísticas de Docker por corrida. Se calcula el knee con la mediana de throughput por VU; si no aparece, se informa que no fue alcanzado en el rango probado |
| QS-3 | `quality/reliability/fault.py`; fallos aplicados a Redis/cartservice mientras un cliente usa el carrito | `reset_state`; crear un carrito antes de inyectar un fallo; tres repeticiones | Reporte de texto por corrida con estados, respuesta más lenta, recuperación, conservación del carrito y veredicto |
| QS-4 | `quality/security/exploits.sh`; analizadores invocados por el runner | `reset_state`; frontend local disponible en la red de Compose | Salidas de exploits, JSON de Semgrep, resultados de Trivy e informe HTML de ZAP. Los informes son evidencia para triage, no un veredicto de vulnerabilidad por sí solos |
| QS-5 | Ensayos `quality/change/qs5_antes.sh` y `quality/change/qs5_despues.sh` | Pruebas unitarias de currencyservice y suite de pruebas del sistema después de cada ensayo | Logs, XML JUnit, cantidad de componentes cambiados y tiempo transcurrido |
| QS-6 | `quality/change/redeploy.py`; cliente activo consulta `/cart`, que solicita una cotización de envío | `reset_state`; preparar sesiones independientes para el cliente y la sonda de disponibilidad | Identificadores de contenedores, tiempo hasta que una solicitud dependiente a `/cart` devuelve HTTP 200, disponibilidad muestreada e interrupción más larga |

Ejecutar los escenarios medidos desde la raíz del repositorio:

```bash
bash quality/run_quality_tests.sh --deploy qs2
bash quality/run_quality_tests.sh qs6
```

El primer comando despliega el sistema y ejecuta los cinco niveles de QS-2 con tres repeticiones cada uno. El segundo ejecuta QS-6 tres veces por defecto. Los demás escenarios se invocan con `bash quality/run_quality_tests.sh qs1|qs3|qs4`; QS-5 requiere `BASE_BRANCH=<referencia-base>`. Usar `REPS=1` solo para una prueba rápida, no para la evidencia final.

En Windows, ejecutar desde Git Bash con Docker Desktop disponible. Si `python3` no está disponible en Git Bash, definir `PYTHON=python`.

## Resultados y evidencias

### QS-1 y QS-2

La corrida actual en Docker Compose incluye tres ejecuciones por nivel. El runner reporta medianas de p95, tasa de solicitudes fallidas y throughput, además del veredicto frente al umbral. El knee operacional es el primer nivel donde la mediana del throughput por VU cae al menos 20% frente al nivel inmediatamente anterior (supuesto A).

| VUs de QS-2 | p95 mediano (ms) | Errores medianos | req/s medianos | Veredicto |
|---:|---:|---:|---:|---|
| 20 | 753,9 | 0,00% | 12,2 | FAIL |
| 50 | 2.299,8 | 0,00% | 17,9 | FAIL |
| 100 | 5.620,7 | 0,00% | 20,2 | FAIL |
| 200 | 17.371,7 | 0,00% | 13,9 | FAIL |
| 400 | 34.360,3 | 0,00% | 13,0 | FAIL |

**Conclusión:** el knee de eficiencia del throughput se detecta primero en **50 VUs**: la mediana de solicitudes por segundo por VU cae más de 20% frente al nivel de 20 VUs. La prueba continuó hasta el máximo solicitado de **400 VUs**; el throughput alcanza su máximo en 100 VUs y disminuye en 200 y 400. El requisito p95 < 300 ms ya falla con 20 VUs y sigue fallando en todos los niveles probados, aunque la tasa de errores HTTP permanece en 0%. Por tanto, el knee es un límite observado en este entorno local, no una capacidad aprobada ni una conclusión de producción. Evidencia: `quality/reports/qs2_vus*_run*.json` y los CSV `_stats.csv` correspondientes.

### QS-3 Confiabilidad

La evidencia de línea base registra 15/15 resultados FAIL; la regresión final registra 15/15 resultados PASS. La táctica en Compose aplica políticas de reinicio, AOF de Redis sobre un volumen nombrado y un límite de espera de 1 segundo para las conexiones de cartservice con Redis. Evidencia en `quality/reports/qs3_base_*` y `quality/reports/regresion_final/qs3_final_*`.

**Limitación de interpretación:** en los modos `redis-hardkill` y `redis-recreate`, el propio inyector inicia o recrea Redis después de la interrupción de 10 segundos. Esos casos prueban recuperación después de que el inyector restaura Redis, no el reinicio autónomo de Docker. `redis-kill` y `cart` terminan el proceso y son la evidencia pertinente para evaluar el reinicio automático.

### QS-4 Seguridad

Tres ejecuciones de exploits reportan repetidamente hallazgos S1 (identificador de sesión elegido por el cliente), S4 (redirección externa desde `Referer`) y S5 (checkout acepta valores inválidos de código postal/CVV); S2, S3 y los puertos internos probados reportan `NO-EXPLOIT`. ZAP informa 0 alertas altas, 4 medias y 7 bajas. Semgrep registra 30 hallazgos. Estos resultados no constituyen un PASS de seguridad: falta documentar la confirmación o descarte de cada hallazgo y aplicar de manera consistente el umbral de explotación. Evidencia en `quality/reports/qs4_exploits_run*.txt`, `semgrep.json`, `zap.html` y los reportes de Trivy.

### QS-5 Modificabilidad

El ensayo previo a la táctica cambió currencyservice y frontend; el ensayo posterior cambió los datos de conversión y la lista de monedas ofrecidas dentro de currencyservice. Las pruebas unitarias de currencyservice pasaron 16/16 en ambos ensayos. La suite del sistema registró 40/47 pruebas aprobadas y los mismos 7 fallos antes y después: la evidencia respalda “no se observó una regresión adicional en este ensayo”, no “la suite del sistema pasa”. Evidencia en `quality/reports/qs5_antes/` y `quality/reports/qs5_despues/`.

### QS-6 Disponibilidad durante el redespliegue

El runner de QS-6 mide las respuestas exitosas del carrito mientras se reconstruye shippingservice, informa disponibilidad e interrupción más larga y restaura/reconstruye el código original después de cada ensayo.

Las tres corridas de esta versión del ensayo terminaron. Compose recreó un contenedor en cada corrida, pero el despliegue excedió el umbral de 180 s y la disponibilidad/continuidad observada en `/cart` no cumplió los umbrales.

| Corrida | Contenedores recreados | Duración reportada (s) | Disponibilidad `/cart` | Interrupción más larga | Solicitudes fallidas | Veredicto |
|---:|---|---:|---:|---:|---:|---|
| 1 | 1 (`shippingservice`) | 357,9 | 97,68% | 6,9 s | 18/777 | FAIL |
| 2 | 1 (`shippingservice`) | 458,6 | 97,30% | 11,6 s | 24/888 | FAIL |
| 3 | 1 (`shippingservice`) | 398,7 | 97,92% | 7,6 s | 18/866 | FAIL |

**Conclusión:** QS-6 **no pasó**: las tres corridas excedieron 180 s, la disponibilidad fue menor que 99% y la interrupción superó 5 s. La reconstrucción de imágenes puede completarse correctamente, pero eso no significa que la prueba de disponibilidad haya pasado. Como la orden de Compose ya excedía 180 s, el chequeo de disponibilidad posterior no tuvo tiempo restante para confirmar la recuperación dentro del umbral; el cliente sí registró respuestas exitosas y fallidas durante el intervalo. Evidencia: `quality/reports/qs6_run1.txt`, `quality/reports/qs6_run2.txt` y `quality/reports/qs6_run3.txt`.

## Tácticas y reverificación

| Escenario / resultado inicial | Diagnóstico | Táctica | Reverificación | Costo / compensación |
|---|---|---|---|---|
| QS-3 Confiabilidad: línea base 15/15 FAIL en variaciones de fallo | La interrupción o el reinicio de Redis/cartservice puede perder el carrito o exceder los límites de respuesta/recuperación | Políticas de reinicio; AOF de Redis con almacenamiento persistente nombrado; espera de Redis limitada a 1 s en cartservice | Regresión final: 15/15 PASS. Interpretar los casos de Redis restaurados manualmente como recuperación con intervención, según la limitación descrita | Cambios de configuración Compose y almacenamiento persistente; posibles costos de reinicio/recuperación y escritura a disco. No se midió el costo a escala de producción |
| QS-5 Modificabilidad: agregar COP antes de la táctica modificó currencyservice y frontend | La política de monedas ofrecidas estaba acoplada al código del frontend | Localizar los datos de monedas admitidas en currencyservice; agregar PEN modificando archivos de datos del servicio | Después de la táctica solo cambia el componente fuente currencyservice; pasan 16/16 pruebas unitarias del servicio | El tiempo del ensayo y los resultados de la suite del sistema constan en los logs; permanecen 7 fallos iguales de la suite antes y después |
| QS-2 Escalabilidad: no se cumple el umbral p95 desde 20 VUs y el knee se detecta en 50 VUs | No se alcanza el objetivo de latencia y la eficiencia del throughput cae al aumentar la carga | No se aplicó táctica; extender la prueba solo si se requiere afirmar capacidad por encima de 400 VUs | Se probó hasta 400 VUs; el knee observado es 50 VUs conforme al criterio operacional definido | Se requiere probar recursos/configuraciones alternativas en un entorno representativo para evaluar la mejora |
| QS-6 Desplegabilidad: 3/3 corridas FAIL | La reconstrucción/recreación tarda demasiado y produce interrupciones observables en las consultas al carrito | No se aplicó una táctica; evaluar construir la imagen antes de la ventana de despliegue, despliegue gradual y readiness/rollback | Las tres corridas recrearon únicamente shippingservice, pero excedieron los límites de duración, disponibilidad e interrupción | El despliegue observado tarda 357,9–458,6 s; disponibilidad 97,30–97,92%; interrupciones 6,9–11,6 s. Se requiere optimizar y volver a medir antes de afirmar disponibilidad |

## Hallazgos y limitaciones

- Los umbrales son supuestos de esta práctica, no acuerdos de nivel de servicio.
- La conclusión de escalabilidad se limita a 400 VUs en el host Docker registrado; no se infiere capacidad más allá de ese nivel.
- El generador de carga y el sistema comparten el mismo host, lo cual puede afectar las mediciones.
- Las variaciones de QS-3 con reinicio/recreación manual no demuestran recuperación autónoma.
- QS-4 tiene hallazgos repetibles; antes de declarar PASS se requiere un registro completo de triage de herramientas y exploits.
- La suite del sistema en ambos ensayos de QS-5 tiene 7 fallos de 47, con los mismos casos antes y después del cambio. Deben reportarse como fallos/limitaciones existentes, no ocultarse por el resultado de modificabilidad.
- La disponibilidad de QS-6 se muestrea cada 200 ms por medio de `/cart`; interrupciones muy breves entre solicitudes pueden no observarse.
- QS-6 completó tres corridas, pero las tres fallaron los umbrales definidos. El mensaje de construcción exitosa de imágenes solo confirma que Compose construyó las imágenes; no cambia el veredicto no funcional.

## Amenazas a la fiabilidad, corrección de las pruebas y aseguramiento

### ¿Qué amenazas a la fiabilidad existen?

Las pruebas identifican o dejan expuestas estas amenazas:

1. **Fallo de Redis o pérdida del estado del carrito.** Redis es una dependencia central y un único servicio Redis local representa un punto de fallo. AOF y el volumen nombrado ayudan a conservar datos ante ciertos reinicios, pero por sí solos no proporcionan redundancia ni una copia de seguridad externa.
2. **Fallos de proceso o de dependencia que afectan solicitudes del usuario.** Los reinicios automáticos recuperan procesos, pero no garantizan que la aplicación esté lista ni que sus dependencias ya respondan. El reinicio manual del inyector en algunos modos de QS-3 puede ocultar la falta de recuperación autónoma.
3. **Saturación y degradación bajo carga.** En la corrida local de QS-2 el p95 supera 300 ms desde 20 VUs; el knee operacional se detecta en 50 VUs y se midió hasta 400. La prueba evidencia un riesgo en este entorno, no su causa raíz ni el límite de producción.
4. **Fallo del host o del entorno común.** Todos los microservicios y el generador de carga comparten Docker Desktop y el mismo equipo. Un fallo o contención del host puede afectar simultáneamente al sistema y al instrumento.
5. **Interrupción durante un despliegue.** En QS-6, las tres corridas registraron 6,9–11,6 s de interrupción, disponibilidad de 97,30–97,92% y tiempos reportados de 357,9–458,6 s; los tres resultados incumplen sus umbrales.

Medidas recomendadas:

| Amenaza | Solución sugerida | Cómo verificarla |
|---|---|---|
| Redis no disponible o datos perdidos | Mantener persistencia probada; añadir respaldos y, si el requisito lo exige, Redis administrado con réplica/failover | Inyectar fallos sin que el inyector restaure el servicio; comprobar recuperación autónoma y contenido del carrito |
| Dependencias lentas o caídas | Conservar timeouts acotados; evaluar reintentos con backoff y circuit breaker para operaciones seguras/idempotentes; añadir readiness/health checks | Repetir QS-3 midiendo errores, tiempo de recuperación y consistencia, no solo el estado del contenedor |
| Saturación bajo carga | Investigar CPU/memoria y trazas por servicio; ajustar recursos o escalar componentes; fijar objetivos de rendimiento con responsables del producto | Repetir QS-2 en un host representativo, conservar métricas por servicio y confirmar que el p95 queda bajo el SLO aprobado |
| Fallo común del host | Probar despliegue multi-nodo o infraestructura redundante cuando el objetivo sea disponibilidad de producción | Pruebas de fallo de nodo/zona en un entorno autorizado y aislado |
| Interrupción en despliegues | Usar rolling/canary deployment, readiness gates y rollback automático; separar la construcción de imagen de la ventana de cambio cuando sea posible | Optimizar la duración del despliegue, verificar disponibilidad y recuperación de `/cart` en tres nuevas corridas y dejar el servicio en la versión original |

### ¿Las pruebas están correctas?

**Parcialmente.** La estructura es apropiada para pruebas no funcionales: se fija una medida y un umbral, QS-1/QS-2 usan calentamiento y tres repeticiones, QS-3 limpia el estado antes de cada corrida y se guardan resultados por ejecución. No obstante, la validez de cada conclusión es limitada:

- **QS-2:** se ejecutaron los cinco niveles y sus tres repeticiones hasta 400 VUs. Los datos muestran 0% de errores HTTP, pero el p95 excede el umbral en todos los niveles. El resultado correcto es **FAIL** para el objetivo de latencia; el knee en 50 VUs usa un criterio operacional explícito de pérdida de eficiencia, no un límite de capacidad universal.
- **QS-3:** mide respuesta, recuperación y conservación del carrito; sin embargo, `redis-hardkill` y `redis-recreate` reciben restauración manual desde el inyector. No deben presentarse como demostración de reinicio autónomo. Los resultados sirven para el comportamiento observado con ese modelo de fallo.
- **QS-4:** hay resultados repetibles, pero falta triage completo por hallazgo. Por ello, no se puede afirmar “cero vulnerabilidades” ni PASS global.
- **QS-5:** currencyservice pasa sus pruebas unitarias (16/16), mientras que la suite del sistema tiene 7 fallos de 47 antes y después. La comparación sugiere que no aparecieron fallos adicionales en esos ensayos, pero no que toda la funcionalidad esté aprobada.
- **QS-6:** las tres repeticiones finalizaron, pero fallaron los límites de duración, disponibilidad e interrupción. El chequeo posterior de readiness no tuvo tiempo disponible tras una orden de Compose superior a 180 s; el muestreo del cliente sí registró respuestas exitosas y fallidas.

### ¿Tenemos la calidad asegurada? ¿Cumplimos con las tres preguntas?

**No se puede afirmar que la calidad esté asegurada en su totalidad.** Las pruebas producen evidencia sobre escenarios seleccionados; no prueban la ausencia de fallos. Además, varios umbrales son supuestos del equipo y el entorno local no representa necesariamente producción.

| Pregunta | Evaluación actual |
|---|---|
| ¿Identificamos amenazas a la fiabilidad? | **Parcialmente.** Se prueban fallos de Redis/cartservice y se documentan límites de carga; quedan por cubrir fallos del host, dependencias externas y recuperación autónoma en todos los modos. |
| ¿Las pruebas están correctas? | **Parcialmente.** QS-1/QS-2 y parte de QS-3 tienen controles y evidencia repetible; QS-3 tiene modos de restauración manual, QS-4 necesita triage, QS-5 conserva fallos existentes y QS-6 terminó con tres veredictos FAIL. |
| ¿La calidad está asegurada? | **No todavía.** Los resultados muestran riesgos y fallos medidos, no un aseguramiento completo del producto ni de producción. |

Para responder afirmativamente se requiere, como mínimo, aplicar una mejora al proceso de despliegue y volver a ejecutar QS-6 sin interferir con otros despliegues, documentar el triage de QS-4, diagnosticar los siete fallos conocidos de la suite del sistema y volver a ejecutar la carga tras acordar un objetivo de latencia y un entorno representativo.
