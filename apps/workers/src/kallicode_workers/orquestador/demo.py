"""Perfiles sintéticos para la demo sin LLM, uno por tipo de ticket."""

from dataclasses import dataclass
from typing import Any

from kallicode_core.config import get_settings


@dataclass(frozen=True)
class PerfilDemo:
    tipo_modelo: str
    accion: str
    alternativa: str
    ruta: str
    antes: str
    despues: str
    criterios: tuple[tuple[str, str, str], ...]


PERFILES = {
    "bug": PerfilDemo(
        "bug",
        "Corregir y prevenir la repetición del fallo reportado",
        "Aislar la corrección del resto del flujo",
        "demo/correccion.txt",
        "Fallo reproducible en el flujo reportado.\n",
        "El flujo reportado completa la operación esperada.\n",
        (
            (
                "el escenario del fallo reportado",
                "se repiten los pasos del ticket",
                "se obtiene el resultado esperado",
            ),
            (
                "un flujo relacionado que ya funciona",
                "se ejecuta después de la corrección",
                "conserva su comportamiento",
            ),
        ),
    ),
    "mejora": PerfilDemo(
        "improvement",
        "Mejorar el flujo existente según la solicitud",
        "Introducir la mejora detrás de una opción configurable",
        "demo/mejora.txt",
        "El flujo existente funciona con el comportamiento anterior.\n",
        "El flujo existente incorpora la mejora solicitada y conserva su resultado base.\n",
        (
            (
                "el flujo existente",
                "se usa con el escenario descrito en el ticket",
                "se observa la mejora solicitada",
            ),
            (
                "los usos habituales del flujo",
                "se ejecutan con entradas conocidas",
                "mantienen los resultados anteriores",
            ),
        ),
    ),
    "funcionalidad": PerfilDemo(
        "feature",
        "Incorporar la nueva capacidad solicitada",
        "Agregar la capacidad como un flujo independiente",
        "demo/funcionalidad.txt",
        "La capacidad solicitada aún no existe.\n",
        "La capacidad solicitada está disponible en el escenario principal.\n",
        (
            (
                "un usuario habilitado para la nueva funcionalidad",
                "realiza el flujo descrito en el ticket",
                "obtiene el resultado solicitado",
            ),
            (
                "una entrada incompleta para la nueva funcionalidad",
                "intenta continuar",
                "recibe una indicación para corregirla",
            ),
        ),
    ),
}


def contexto_demo(ticket: dict[str, Any]) -> dict[str, Any]:
    if not get_settings().demo_grabada:
        return {}
    datos = {k: ticket[k] for k in ("tipo", "titulo", "descripcion")}
    datos["criterios"] = (ticket.get("origen_ref") or {}).get("criterios", [])
    return {"demo_ticket": datos}
