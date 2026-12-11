import os
import json
import time
import uuid
import urllib.request
import urllib.error

from datetime import datetime
from concurrent.futures import ThreadPoolExecutor

URL = os.environ["NEXUS_GATEWAY_URL"]
API_KEY = os.environ["NEXUS_API_KEY"]

USUARIO_ID = 1
TOTAL = 10

LOTE = datetime.now().strftime("%Y%m%d_%H%M%S")
LOTE += "_" + uuid.uuid4().hex[:8]


def peticion(ruta, metodo="GET", datos=None):
    headers = {
        "x-api-key": API_KEY,
        "Content-Type": "application/json"
    }

    body = None

    if datos is not None:
        body = json.dumps(datos).encode("utf-8")

    req = urllib.request.Request(
        URL + ruta,
        data=body,
        headers=headers,
        method=metodo
    )

    with urllib.request.urlopen(req, timeout=40) as resp:
        contenido = resp.read().decode("utf-8")
        return resp.status, json.loads(contenido)


def crear_documento(numero):
    nombre = f"e2e_{LOTE}_{numero:02d}.pdf"

    datos = {
        "usuarioId": USUARIO_ID,
        "nombreArchivo": nombre,
        "tipoDocumento": "EXAMEN",
        "urlAlmacenamiento": f"https://example.com/{nombre}",
        "fechaSubida": datetime.now().strftime("%Y-%m-%d")
    }

    inicio = time.perf_counter()

    resultado = {
        "numero": numero,
        "nombre": nombre,
        "http": 0,
        "documentoId": None
    }

    try:
        codigo, respuesta = peticion(
            "/api/documentos",
            "POST",
            datos
        )

        resultado["http"] = codigo
        resultado["documentoId"] = respuesta.get("id")

    except urllib.error.HTTPError as e:
        resultado["http"] = e.code
        resultado["error"] = str(e)

    except Exception as e:
        resultado["error"] = str(e)

    resultado["latencia_ms"] = round(
        (time.perf_counter() - inicio) * 1000, 2
    )

    return resultado


print("===== PRUEBA E2E SIMULTANEA =====")
print(f"Lote: {LOTE}")
print(f"Usuario: {USUARIO_ID}")
print(f"Documentos programados: {TOTAL}")

# Validar existencia del usuario
_, usuarios = peticion("/api/usuarios")

if not any(u["id"] == USUARIO_ID for u in usuarios):
    raise SystemExit("El usuario de prueba no existe")

inicio = time.perf_counter()

# Crear documentos concurrentemente
with ThreadPoolExecutor(max_workers=TOTAL) as executor:
    resultados = list(
        executor.map(crear_documento, range(1, TOTAL + 1))
    )

print("\n===== DOCUMENTOS =====")

for r in resultados:
    print(
        f"Documento {r['numero']:02d} | "
        f"HTTP {r['http']} | "
        f"ID {r['documentoId']} | "
        f"{r['latencia_ms']} ms"
    )

# Esperar procesamiento asincrono
print("\nEsperando registros de historial...")

limite = time.monotonic() + 120

while True:
    try:
        _, historiales = peticion("/api/historiales")

        for r in resultados:
            coincidencias = [
                h for h in historiales
                if h.get("usuarioId") == USUARIO_ID
                and h.get("diagnostico")
                == f"Documento cargado: {r['nombre']}"
            ]

            r["historiales"] = len(coincidencias)
            r["historialIds"] = [
                h.get("id") for h in coincidencias
            ]

        encontrados = sum(
            r["historiales"] >= 1 for r in resultados
        )

        print(f"Historiales encontrados: {encontrados}/{TOTAL}")

        if encontrados == TOTAL:
            break

    except Exception as e:
        print(f"Error consultando historial: {e}")

    if time.monotonic() >= limite:
        break

    time.sleep(5)

# Comprobacion adicional de documentos persistidos
_, documentos = peticion("/api/documentos")

for r in resultados:
    r["documentosPersistidos"] = sum(
        d.get("nombreArchivo") == r["nombre"]
        and d.get("usuarioId") == USUARIO_ID
        for d in documentos
    )

creados = sum(
    r["http"] in (200, 201)
    and r["documentoId"] is not None
    for r in resultados
)

persistidos = sum(
    r["documentosPersistidos"] == 1
    for r in resultados
)

procesados = sum(
    r.get("historiales", 0) == 1
    for r in resultados
)

duplicados = sum(
    max(0, r.get("historiales", 0) - 1)
    for r in resultados
)

faltantes = sum(
    r.get("historiales", 0) == 0
    for r in resultados
)

ids = [
    r["documentoId"] for r in resultados
    if r["documentoId"] is not None
]

ids_unicos = len(set(ids))

duracion = round(time.perf_counter() - inicio, 2)

print("\n===== VALIDACION INDIVIDUAL =====")

for r in resultados:
    print(
        f"Documento {r['numero']:02d} | "
        f"ID {r['documentoId']} | "
        f"Persistidos: {r['documentosPersistidos']} | "
        f"Historiales: {r.get('historiales', 0)} | "
        f"IDs historial: {r.get('historialIds', [])}"
    )

aprobado = (
    creados == TOTAL
    and persistidos == TOTAL
    and ids_unicos == TOTAL
    and procesados == TOTAL
    and duplicados == 0
    and faltantes == 0
)

resumen = {
    "lote": LOTE,
    "solicitudes": TOTAL,
    "documentos_creados": creados,
    "documentos_persistidos": persistidos,
    "ids_unicos": ids_unicos,
    "historiales_correctos": procesados,
    "historiales_duplicados": duplicados,
    "historiales_faltantes": faltantes,
    "duracion_segundos": duracion,
    "aprobado": aprobado,
    "detalle": resultados
}

os.makedirs("evidencias", exist_ok=True)

archivo = f"evidencias/e2e_{LOTE}.json"

with open(archivo, "w", encoding="utf-8") as f:
    json.dump(resumen, f, indent=4, ensure_ascii=False)

print("\n===== RESULTADO FINAL E2E =====")
print(f"Solicitudes: {TOTAL}")
print(f"Documentos creados: {creados}")
print(f"Documentos persistidos: {persistidos}")
print(f"IDs unicos: {ids_unicos}")
print(f"Historiales correctos: {procesados}")
print(f"Historiales duplicados: {duplicados}")
print(f"Historiales faltantes: {faltantes}")
print(f"Duracion total: {duracion} segundos")
print(f"Resultado: {'APROBADO' if aprobado else 'REVISAR'}")
print(f"Evidencia: {archivo}")