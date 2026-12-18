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
MAX_DEPLOY_S, MAX_GAP_S = 180.0, 5.0                # medidas de respuesta de QS-6 (supuestos A)
MIN_AVAILABILITY = 0.99
REQUEST_TIMEOUT_S, SAMPLE_INTERVAL_S = 3.0, 0.2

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
            with opener.open(BASE + "/cart", timeout=REQUEST_TIMEOUT_S) as response:
                status = response.status
        except urllib.error.HTTPError as error:
            status = error.code
        except (urllib.error.URLError, TimeoutError, OSError):
            status = "no answer"
        samples.append((start, status, time.monotonic() - start))
        time.sleep(SAMPLE_INTERVAL_S)


def new_shopper():
    jar = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    with opener.open(BASE + "/", timeout=REQUEST_TIMEOUT_S) as response:
        response.read()
    data = urllib.parse.urlencode({"product_id": "OLJCESPC7Z", "quantity": "1"}).encode()
    with opener.open(BASE + "/cart", data=data, timeout=REQUEST_TIMEOUT_S) as response:
        response.read()
    return opener


def wait_for_cart(opener, timeout):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with opener.open(BASE + "/cart", timeout=REQUEST_TIMEOUT_S) as response:
                response.read()
                if response.status == 200:
                    return True
        except urllib.error.HTTPError:
            pass
        except (urllib.error.URLError, TimeoutError, OSError):
            pass
        time.sleep(SAMPLE_INTERVAL_S)
    return False


def longest_interruption(run_samples, observation_end):
    worst, first_fail = 0.0, None
    for t, s, duration in run_samples:
        if s != 200 and first_fail is None:
            first_fail = t
        elif s == 200 and first_fail is not None:
            worst, first_fail = max(worst, t - first_fail), None
    if first_fail is not None:                      # no volvió a responder
        worst = max(worst, observation_end - first_fail)
    return worst


def main():
    opener = new_shopper()
    readiness_opener = new_shopper()
    before = containers()
    original = open(SOURCE, "rb").read()
    worker = threading.Thread(target=client, args=(opener,), daemon=True)
    worker.start()
    time.sleep(3)
    deploy_started = time.monotonic()
    observation_end = deploy_started
    deployment_ready = False
    after = before
    source_changed = False
    try:
        source_changed = True
        with open(SOURCE, "ab") as f:               # el cambio: un comentario
            f.write(f"\n// qs6-trial {time.time()}\n".encode())
        subprocess.run([*COMPOSE, "up", "-d", "--build", SERVICE], check=True, capture_output=True)
        remaining = max(0.0, MAX_DEPLOY_S - (time.monotonic() - deploy_started))
        deployment_ready = wait_for_cart(readiness_opener, remaining)
        observation_end = time.monotonic()
        after = containers()
        if deployment_ready:
            time.sleep(5)
            observation_end = time.monotonic()
    finally:
        stop.set()
        worker.join(timeout=REQUEST_TIMEOUT_S + SAMPLE_INTERVAL_S + 1)
        if source_changed:
            with open(SOURCE, "wb") as source:
                source.write(original)              # se revierte el cambio
            subprocess.run([*COMPOSE, "up", "-d", "--build", SERVICE], check=True, capture_output=True)
            if not wait_for_cart(readiness_opener, MAX_DEPLOY_S):
                raise RuntimeError("shippingservice no volvió a estar disponible al restaurar la fuente")

    recreated = sorted(s for s in after if before.get(s) != after[s])
    run_samples = [sample for sample in samples if deploy_started <= sample[0] <= observation_end]
    successful = sum(1 for _, status, _ in run_samples if status == 200)
    failed = len(run_samples) - successful
    availability = successful / len(run_samples) if run_samples else 0.0
    gap = longest_interruption(run_samples, observation_end)
    slowest = max((duration for _, _, duration in run_samples), default=0.0)
    duration = observation_end - deploy_started
    print(f"peticiones del cliente durante el despliegue: {len(run_samples)}, fallidas: {failed}, "
          f"respuesta más lenta: {slowest:.2f} s")
    print(f"disponibilidad observada en /cart: {availability:.2%} "
          f"(umbral >= {MIN_AVAILABILITY:.0%})")
    print(f"contenedores recreados: {len(recreated)} {recreated}")
    print(f"duración hasta que /cart vuelve a responder 200: {duration:.1f} s "
          f"(umbral <= {MAX_DEPLOY_S} s; recuperación {'sí' if deployment_ready else 'no'})")
    print(f"interrupción más larga del cliente: {gap:.1f} s (umbral < {MAX_GAP_S} s)")
    ok = (len(recreated) == 1 and deployment_ready and duration <= MAX_DEPLOY_S
          and availability >= MIN_AVAILABILITY and gap < MAX_GAP_S)
    print("QS-6: PASS" if ok else "QS-6: FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
