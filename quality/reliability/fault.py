#!/usr/bin/env python3
"""QS-3: inyecta un fallo mientras un cliente sigue usando la tienda y mide la respuesta.

Uso (desde la raíz del repo):
  python3 quality/reliability/fault.py redis           # falla A: redis-cart se detiene 10 s y vuelve (stop/start)
  python3 quality/reliability/fault.py redis-kill      # variación: el proceso de redis-cart termina (SIGTERM desde dentro), 10 s, start
  python3 quality/reliability/fault.py redis-recreate  # variación: el contenedor de redis-cart se elimina y se crea de nuevo
  python3 quality/reliability/fault.py redis-hardkill  # variación: redis-cart muere con SIGKILL (docker kill), 10 s, start (pierde datos sin persistencia)
  python3 quality/reliability/fault.py cart            # falla B: el proceso de cartservice termina (SIGTERM desde dentro)

Nota: "docker kill"/"docker stop" cuentan como parada manual y Docker no aplica la política de reinicio.
Por eso redis-kill y cart terminan el proceso (PID 1) desde un contenedor auxiliar que comparte su espacio
de procesos; el demonio solo ve que el proceso salió, igual que ante un fallo real.

Veredicto: PASS si la respuesta más lenta < 2 s, la recuperación <= 15 s y el carrito se conserva.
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
MAX_ANSWER_S, MAX_RECOVERY_S = 2.0, 15.0           # medida de respuesta de QS-3 (supuestos A)
FAULT_A_SECONDS = 10
PRODUCT_ID = "OLJCESPC7Z"
EMPTY_MARK = "Your shopping cart is empty"          # mensaje del carrito vacío (FR-11)

samples = []                                        # (instante, estado, segundos, carrito con producto)
stop = threading.Event()


def compose(*args):
    subprocess.run([*COMPOSE, *args], check=True, capture_output=True)


def crash(service):
    """Termina el proceso principal del servicio sin pasar por docker kill/stop."""
    cid = subprocess.run([*COMPOSE, "ps", "-q", service], check=True, capture_output=True, text=True).stdout.strip()
    subprocess.run(["docker", "run", "--rm", f"--pid=container:{cid}", "alpine", "kill", "-TERM", "1"],
                   check=True, capture_output=True)


def wait_until_up(timeout=90):
    """Espera a que la tienda responda 200 antes de medir (preparación, no se cuenta en la medición)."""
    limit = time.monotonic() + timeout
    while time.monotonic() < limit:
        try:
            if urllib.request.urlopen(BASE + "/", timeout=10).status == 200:
                return
        except Exception:
            pass
        time.sleep(1)
    sys.exit("la tienda no responde antes de empezar; no se mide")


def new_session():
    wait_until_up()
    jar = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    opener.open(BASE + "/", timeout=10).read()                       # crea la sesión
    data = urllib.parse.urlencode({"product_id": PRODUCT_ID, "quantity": "1"}).encode()
    opener.open(BASE + "/cart", data=data, timeout=10).read()        # el carrito tiene un producto
    return opener


def client(opener):                                 # el entorno: el sistema está en uso
    while not stop.is_set():
        start = time.monotonic()
        has_item = False
        try:
            resp = opener.open(BASE + "/cart", timeout=10)
            status = resp.status
            has_item = EMPTY_MARK not in resp.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as error:
            status = error.code
        except Exception:
            status = "no answer"
        samples.append((start, status, time.monotonic() - start, has_item))
        time.sleep(0.2)


def inject(mode):
    """Aplica el fallo y devuelve el instante en que el fallo termina (o se vuelve permanente)."""
    if mode == "redis":
        compose("stop", "redis-cart")
        time.sleep(FAULT_A_SECONDS)
        end = time.monotonic()
        compose("start", "redis-cart")
    elif mode == "redis-kill":
        crash("redis-cart")
        time.sleep(FAULT_A_SECONDS)
        end = time.monotonic()
        compose("start", "redis-cart")                               # sin política de reinicio lo repone el script
    elif mode == "redis-hardkill":
        compose("kill", "-s", "KILL", "redis-cart")                  # parada manual: la política no actúa, lo repone el script
        time.sleep(FAULT_A_SECONDS)
        end = time.monotonic()
        compose("start", "redis-cart")
    elif mode == "redis-recreate":
        compose("rm", "-s", "-f", "redis-cart")
        time.sleep(FAULT_A_SECONDS)
        end = time.monotonic()
        compose("up", "-d", "redis-cart")
    elif mode == "cart":
        crash("cartservice")                                         # nada lo repone: debe recuperarse solo
        end = time.monotonic()
    else:
        sys.exit(__doc__)
    return end


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode not in ("redis", "redis-kill", "redis-hardkill", "redis-recreate", "cart"):
        sys.exit(__doc__)
    opener = new_session()
    threading.Thread(target=client, args=(opener,), daemon=True).start()
    time.sleep(5)
    fault_start = time.monotonic()
    fault_end = inject(mode)

    deadline = fault_end + 60
    while time.monotonic() < deadline:
        time.sleep(0.5)
        if any(t > fault_end and s == 200 for t, s, _, _ in samples):
            break
    time.sleep(1)
    stop.set()

    during = [x for x in samples if x[0] >= fault_start]
    first_ok = next((x for x in during if x[0] > fault_end and x[1] == 200), None)
    slowest = max(d for _, _, d, _ in during)
    recovery = None if first_ok is None else first_ok[0] - fault_end
    cart_kept = bool(first_ok and first_ok[3])

    print(f"modo: {mode}")
    print(f"peticiones durante el fallo: {len(during)}, respuestas: {sorted({str(s) for _, s, _, _ in during})}")
    print(f"respuesta más lenta: {slowest:.2f} s (umbral {MAX_ANSWER_S} s)")
    print(f"tiempo de recuperación: {'nunca (60 s)' if recovery is None else f'{recovery:.1f} s'} (umbral {MAX_RECOVERY_S} s)")
    bad = [x for x in during if x[1] != 200 or not x[3]]
    if not bad:
        outage = "0 s (no se observó interrupción)"
    elif first_ok is None:
        outage = "nunca (60 s)"
    else:
        outage = f"{max(t + d for t, _, d, _ in bad if t < first_ok[0]) - bad[0][0]:.1f} s"
    print(f"interrupción observada desde la primera petición fallida o con carrito vacío: {outage}")
    print(f"carrito conservado: {'sí' if cart_kept else 'no'}")
    ok = slowest < MAX_ANSWER_S and recovery is not None and recovery <= MAX_RECOVERY_S and cart_kept
    print("QS-3: PASS" if ok else "QS-3: FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
