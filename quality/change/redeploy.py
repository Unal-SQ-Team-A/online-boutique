#!/usr/bin/env python3
"""QS-6: redespliega un solo servicio (shippingservice) con un cliente activo y mide el costo.

Uso (desde la raíz del repo):  python3 quality/change/redeploy.py
El cambio es trivial y sin efecto funcional (un comentario en main.go); se revierte al terminar.
Veredicto: PASS si se recrea 1 contenedor, el despliegue tarda <= 180 s y la interrupción es < 5 s.
"""
import http.cookiejar
import os
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = os.environ.get("BASE_URL", "http://localhost:8080")
COMPOSE = ["docker", "compose", "-f", os.environ.get("COMPOSE_FILE", "system-test/docker-compose.yml")]
SERVICE, SOURCE = "shippingservice", "src/shippingservice/main.go"
MAX_DEPLOY_S, MAX_GAP_S = 180.0, 5.0                # medida de respuesta de QS-6 (supuestos A)

samples = []
stop = threading.Event()


def containers():
    out = subprocess.run([*COMPOSE, "ps", "--format", "{{.Service}} {{.ID}}"],
                         check=True, capture_output=True, text=True).stdout
    return dict(line.split() for line in out.splitlines() if line.strip())


def client(opener):                                 # el entorno: alguien consulta el carrito (pide la tarifa de envío)
    while not stop.is_set():
        start = time.monotonic()
        try:
            status = opener.open(BASE + "/cart", timeout=10).status
        except urllib.error.HTTPError as error:
            status = error.code
        except Exception:
            status = "no answer"
        samples.append((start, status, time.monotonic() - start))
        time.sleep(0.2)


def longest_interruption():
    worst, first_fail = 0.0, None
    for t, s, _ in samples:
        if s != 200 and first_fail is None:
            first_fail = t
        elif s == 200 and first_fail is not None:
            worst, first_fail = max(worst, t - first_fail), None
    if first_fail is not None:                      # no volvió a responder
        worst = max(worst, samples[-1][0] - first_fail)
    return worst


def main():
    jar = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    opener.open(BASE + "/", timeout=10).read()
    data = urllib.parse.urlencode({"product_id": "OLJCESPC7Z", "quantity": "1"}).encode()
    opener.open(BASE + "/cart", data=data, timeout=10).read()

    before = containers()
    original = open(SOURCE, "rb").read()
    threading.Thread(target=client, args=(opener,), daemon=True).start()
    time.sleep(3)
    try:
        with open(SOURCE, "ab") as f:               # el cambio: un comentario
            f.write(f"\n// qs6-trial {time.time()}\n".encode())
        start = time.monotonic()
        subprocess.run([*COMPOSE, "up", "-d", "--build", SERVICE], check=True, capture_output=True)
        duration = time.monotonic() - start
        time.sleep(5)
    finally:
        open(SOURCE, "wb").write(original)          # se revierte el cambio
        stop.set()
    after = containers()

    recreated = sorted(s for s in after if before.get(s) != after[s])
    gap = longest_interruption()
    failed = sum(1 for _, s, _ in samples if s != 200)
    slowest = max(d for _, _, d in samples)
    print(f"peticiones del cliente: {len(samples)}, fallidas: {failed}, respuesta más lenta: {slowest:.2f} s")
    print(f"contenedores recreados: {len(recreated)} {recreated}")
    print(f"duración del despliegue: {duration:.1f} s (umbral {MAX_DEPLOY_S} s)")
    print(f"interrupción más larga del cliente: {gap:.1f} s (umbral {MAX_GAP_S} s)")
    ok = len(recreated) == 1 and duration <= MAX_DEPLOY_S and gap < MAX_GAP_S
    print("QS-6: PASS" if ok else "QS-6: FAIL")
    print("Nota: la imagen desplegada contiene el comentario; para volver a la fuente original: docker compose up -d --build shippingservice")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
