import os
import time
import csv
import math
import argparse
import statistics
import urllib.request
import urllib.error
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor

parser = argparse.ArgumentParser()
parser.add_argument("--rps", type=int, default=2)
parser.add_argument("--duracion", type=int, default=60)
parser.add_argument("--escenario", required=True)
args = parser.parse_args()

URL = os.environ["NEXUS_GATEWAY_URL"] + "/api/usuarios"
API_KEY = os.environ["NEXUS_API_KEY"]


def solicitud(numero):
    fecha = datetime.now().isoformat(timespec="milliseconds")
    inicio = time.perf_counter()

    try:
        req = urllib.request.Request(
            URL,
            headers={"x-api-key": API_KEY}
        )

        with urllib.request.urlopen(req, timeout=10) as resp:
            resp.read()
            codigo = resp.status

    except urllib.error.HTTPError as e:
        codigo = e.code

    except Exception:
        codigo = 0

    latencia = (time.perf_counter() - inicio) * 1000

    return numero, fecha, codigo, round(latencia, 2)


total = args.rps * args.duracion
resultados = []

print(f"Escenario: {args.escenario}")
print(f"Carga: {args.rps} solicitudes/segundo")
print(f"Duracion: {args.duracion} segundos")
print(f"Solicitudes programadas: {total}")
print("Iniciando prueba...\n")

inicio = time.perf_counter()

with ThreadPoolExecutor(max_workers=32) as executor:
    futuros = []

    for i in range(total):
        objetivo = inicio + i / args.rps
        espera = objetivo - time.perf_counter()

        if espera > 0:
            time.sleep(espera)

        futuros.append(executor.submit(solicitud, i + 1))

        if (i + 1) % (args.rps * 10) == 0:
            print(f"Solicitudes enviadas: {i + 1}/{total}",
                  flush=True)

    resultados = [f.result() for f in futuros]

exitos = [r for r in resultados if r[2] == 200]
errores = len(resultados) - len(exitos)
latencias = sorted(r[3] for r in exitos)

os.makedirs("evidencias", exist_ok=True)

archivo = f"evidencias/carga_{args.escenario}.csv"

with open(archivo, "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow([
        "solicitud", "fecha", "http", "latencia_ms"
    ])
    writer.writerows(resultados)

print("\n===== RESULTADOS =====")
print(f"Escenario: {args.escenario}")
print(f"Total: {len(resultados)}")
print(f"Exitos HTTP 200: {len(exitos)}")
print(f"Errores: {errores}")
print(f"Disponibilidad: {len(exitos)/total*100:.2f}%")

if latencias:
    p95 = latencias[math.ceil(len(latencias) * 0.95) - 1]

    print(f"Latencia promedio: {statistics.mean(latencias):.2f} ms")
    print(f"Latencia minima: {min(latencias):.2f} ms")
    print(f"Latencia maxima: {max(latencias):.2f} ms")
    print(f"Latencia P95: {p95:.2f} ms")

print(f"Evidencia guardada: {archivo}")