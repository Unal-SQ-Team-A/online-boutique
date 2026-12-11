# Pruebas de sistema funcionales (Entrega 3)

Despliegue y pruebas de caja negra de Online Boutique (Docker Compose + pytest + Selenium).

    ./system-test/run_system_tests.sh        # despliega, prueba, guarda evidencia en reports/ y limpia

Requisitos: Docker (con Compose v2), Python 3.12+, Google Chrome. Variables opcionales: `BASE_URL`,
`READY_TIMEOUT` (segundos de espera del sistema; por defecto 120), `COMPOSE_FILE_PATH`.
Si el sistema no responde, todas las pruebas se reportan INCONCLUSAS, no como fallos.
