# quality/ — Entrega 4 (verificación no funcional)

Todo se ejecuta desde la raíz del repositorio, sobre `system-test/docker-compose.yml`.

```bash
bash quality/run_quality_tests.sh --deploy qs1        # QS-1 rendimiento
bash quality/run_quality_tests.sh qs2                 # QS-2 escalabilidad (escalones 20..400 usuarios)
bash quality/run_quality_tests.sh qs3                 # QS-3 confiabilidad (redis, redis-kill, redis-recreate, cart)
bash quality/run_quality_tests.sh qs4                 # QS-4 seguridad (exploits + Semgrep + Trivy + ZAP)
BASE_BRANCH=<rama> bash quality/run_quality_tests.sh qs5   # QS-5 mide el cambio ya hecho
bash quality/run_quality_tests.sh qs6                 # QS-6 desplegabilidad (cambia y revierte un comentario en shippingservice)
REPS=1 bash quality/run_quality_tests.sh qs1          # una sola repetición para ensayar
```

Salidas en `quality/reports/` (k6 JSON, `docker stats` a CSV, salidas de `fault.py`, ZAP, Trivy, Semgrep).
`python3 quality/summarize.py` imprime p95, errores y throughput por corrida y su mediana.

Para ensayar QS-3 sin las herramientas: `python3 quality/reliability/fault.py cart`.
Antes de cada corrida, `reset_state` levanta todos los servicios y vacía Redis (`FLUSHALL`).
Los umbrales de los scripts son supuestos (A) y están al inicio de cada archivo.
