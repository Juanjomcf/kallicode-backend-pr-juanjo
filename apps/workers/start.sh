#!/usr/bin/env bash
# Render Web Service: la API pública despierta el contenedor y el worker.
set -euo pipefail

PORT="${PORT:-10000}"
puerto_interno=8001
puerto_demo=8082
if [[ "$PORT" == "$puerto_interno" ]]; then
    echo "El puerto público de Render debe ser distinto del puerto interno 8001." >&2
    exit 1
fi
if [[ "${KC_DEMO_GRABADA:-false}" == "true" && "$PORT" == "$puerto_demo" ]]; then
    echo "El puerto público de Render debe ser distinto del puerto de demo 8082." >&2
    exit 1
fi

export KC_INTERNAL_API_BASE_URL="http://127.0.0.1:${puerto_interno}/internal/v1"
export KC_WORKERS_CONTAINER=true

pids=()
detener() {
    if (( ${#pids[@]} )); then
        kill "${pids[@]}" 2>/dev/null || true
        wait "${pids[@]}" 2>/dev/null || true
    fi
}
trap detener EXIT
trap 'exit 0' INT TERM

esperar_salud() {
    python - "$1" "$2" <<'PY'
import sys
import time
from urllib.error import URLError
from urllib.request import urlopen

puerto, servicio = sys.argv[1:]
url = f"http://127.0.0.1:{puerto}/health"
limite = time.monotonic() + 30
while time.monotonic() < limite:
    try:
        with urlopen(url, timeout=1) as respuesta:
            if respuesta.status == 200:
                sys.exit(0)
    except (URLError, TimeoutError):
        time.sleep(0.25)
sys.exit(f"{servicio} no arrancó dentro del plazo.")
PY
}

worker=(python -m kallicode_workers.main)
if [[ "${KC_DEMO_GRABADA:-false}" == "true" ]]; then
    # La demo comparte un pooler pequeño y Redis espera hasta dos segundos por mensajes.
    export KC_DB_POOL_SIZE="${KC_DB_POOL_SIZE:-2}" KC_DB_POOL_MAX_OVERFLOW="${KC_DB_POOL_MAX_OVERFLOW:-0}"
    export KC_HEALTH_TIMEOUT_S="${KC_HEALTH_TIMEOUT_S:-5}"
    # Dos locks de sesión pueden coincidir: reserva y un trabajo programado.
    worker=(env KC_DB_POOL_SIZE=3 "${worker[@]}")
    demo_url="http://127.0.0.1:${puerto_demo}/v1"
    export KC_LLM_FLASH_BASE_URL="$demo_url" KC_LLM_FLASH_MODEL=demo-flash KC_LLM_FLASH_API_KEY=demo
    export KC_LLM_PRO_BASE_URL="$demo_url" KC_LLM_PRO_MODEL=demo-pro KC_LLM_PRO_API_KEY=demo
    export KC_LLM_FABLE_BASE_URL="$demo_url" KC_LLM_FABLE_MODEL=demo-fable KC_LLM_FABLE_API_KEY=demo
    export KC_LLM_FABLE_PROTOCOLO=anthropic KC_PERSISTIR_TIER_FABLE=true

    uvicorn llm_demo:app --app-dir demo_llm --host 127.0.0.1 --port "$puerto_demo" --no-proxy-headers &
    pids+=("$!")
    esperar_salud "$puerto_demo" "El proveedor grabado"
fi

# Las operaciones internas y /metrics quedan accesibles solo dentro del contenedor.
uvicorn kallicode_api.main_interna:app --host 127.0.0.1 --port "$puerto_interno" --no-proxy-headers &
pids+=("$!")
esperar_salud "$puerto_interno" "La API interna de Kallicode"

"${worker[@]}" &
pids+=("$!")
uvicorn kallicode_api.main:app --host 0.0.0.0 --port "$PORT" &
pids+=("$!")

# Render debe reiniciar el conjunto si se detiene alguno de los procesos.
wait -n "${pids[@]}" || true
exit 1
