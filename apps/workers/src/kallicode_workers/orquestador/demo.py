"""Datos del caso sintético que usa el proveedor grabado."""

from collections.abc import Mapping

TITULO_DEMO = "Login fails with valid credentials"
DESCRIPCION_DEMO = "When I log in with correct credentials, the form returns 500."
ARCHIVO_DEMO = "src/auth.py"
CONTENIDO_DEMO = "def login(user, pwd):\n    return True\n"


def validar_ticket_demo(ticket: Mapping[str, object]) -> None:
    if (ticket["titulo"], ticket["descripcion"]) != (TITULO_DEMO, DESCRIPCION_DEMO):
        raise ValueError("Build y QA de la demo solo cubren el caso sintético de inicio de sesión.")
