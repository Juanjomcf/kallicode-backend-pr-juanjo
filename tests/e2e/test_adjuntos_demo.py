"""La captura de demo se recodifica, se asocia al ticket y se puede descargar."""

from io import BytesIO
from unittest.mock import AsyncMock

import pytest
from kallicode_api.routers import tickets
from kallicode_core.seguridad import emitir_access_token
from PIL import Image
from PIL.PngImagePlugin import PngInfo

pytestmark = [pytest.mark.asyncio, pytest.mark.integracion]


@pytest.mark.parametrize(
    ("formato", "tipo", "nombre"),
    [("PNG", "image/png", "captura.png"), ("JPEG", "image/jpeg", "captura.jpg")],
)
async def test_captura_creacion_ticket(
    client, seed_tenant_y_conexion, monkeypatch, formato, tipo, nombre
):
    datos = seed_tenant_y_conexion
    tenant = datos["tenant_id"]
    headers = {
        "Authorization": f"Bearer {emitir_access_token(datos['user_id'], tenant, 'approver')}"
    }
    no_propietario = {
        "Authorization": f"Bearer {emitir_access_token(datos['arquitecto_id'], tenant, 'architect')}"
    }
    subir = AsyncMock()
    monkeypatch.setattr(tickets.blob, "subir_archivo_servidor", subir)
    monkeypatch.setattr(tickets, "_embeber_y_persistir", AsyncMock(return_value=None))
    monkeypatch.setattr(
        tickets.blob,
        "url_descarga",
        lambda ref: (f"https://almacen.test/{ref}", "2026-11-30T12:00:00Z"),
    )

    buf = BytesIO()
    meta = PngInfo()
    meta.add_text("Comment", "Metadato que no se conserva")
    opciones = {"pnginfo": meta} if formato == "PNG" else {"comment": b"Metadato de prueba"}
    with Image.new("RGB", (12, 8), "blue") as imagen:
        imagen.save(buf, formato, **opciones)
    original = buf.getvalue()

    reserva = await client.post(
        "/api/v1/tickets/attachments",
        headers=headers,
        json={
            "nombre_archivo": nombre,
            "content_type": tipo,
            "tamano_bytes": len(original),
        },
    )
    assert reserva.status_code == 201, reserva.text
    assert reserva.json()["via_api"] is True
    adjunto_id = reserva.json()["adjunto_id"]
    ruta = f"/api/v1/tickets/attachments/{adjunto_id}/contenido"

    ajeno = await client.put(ruta, content=original, headers=no_propietario)
    assert ajeno.status_code == 404, ajeno.text
    invalida = await client.put(ruta, content=b"x" * len(original), headers=headers)
    assert invalida.status_code == 415, invalida.text
    subir.assert_not_awaited()

    for _ in range(2):
        cargada = await client.put(ruta, content=original, headers=headers)
        assert cargada.status_code == 204, cargada.text
    subir.assert_awaited_once()
    ref, procesada, tipo_subido = subir.await_args.args
    assert tipo_subido == tipo
    with Image.open(BytesIO(procesada)) as imagen:
        assert imagen.size == (12, 8)
        assert "Comment" not in imagen.info and "comment" not in imagen.info

    creado = await client.post(
        "/api/v1/tickets",
        headers=headers,
        json={
            "tipo": "bug",
            "titulo": "Ticket con captura",
            "descripcion": "El formulario muestra un resultado inesperado.",
            "adjuntos": [adjunto_id],
        },
    )
    assert creado.status_code == 201, creado.text
    ticket = f"/api/v1/tickets/{creado.json()['id']}"
    detalle = await client.get(ticket, headers=headers)
    assert detalle.status_code == 200, detalle.text
    assert detalle.json()["adjuntos"] == [
        {"id": adjunto_id, "nombre_archivo": nombre, "tamano_bytes": len(procesada)}
    ]
    descarga = await client.get(f"{ticket}/attachments/{adjunto_id}", headers=headers)
    assert descarga.status_code == 200, descarga.text
    assert descarga.json()["download_url"] == f"https://almacen.test/{ref}"
