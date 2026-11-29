"""Proveedor HTTP local de respuestas grabadas para el pipeline de demostración."""

import json
from difflib import unified_diff
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, HTTPException
from kallicode_core.llm.plantillas import PLANTILLAS
from kallicode_workers.orquestador.demo import PERFILES
from pydantic import BaseModel

app = FastAPI(title="Kallicode LLM de demostración")
_GRABACIONES = Path(__file__).with_name("grabaciones")
_RESPUESTAS = {
    (paso, tier): (_GRABACIONES / f"{paso.replace('.', '_')}_{tier}.json").read_text(
        encoding="utf-8"
    )
    for paso, tier in (
        ("triage.classify", "flash"),
        ("triage.dedup", "flash"),
        ("triage.impact", "flash"),
        ("design.digest", "flash"),
        ("design.alternatives", "pro"),
        ("design.adversarial_review", "fable"),
        ("design.compile", "flash"),
        ("build.plan", "pro"),
        ("build.diff", "flash"),
        ("build.selfreview", "fable"),
        ("qa.derive_cases", "flash"),
        ("qa.results_digest", "flash"),
        ("security.normalize", "flash"),
        ("security.report", "flash"),
        ("deploy.preflight_digest", "flash"),
        ("deploy.changelog", "flash"),
    )
}


class Mensaje(BaseModel):
    role: str
    content: str


class SolicitudChat(BaseModel):
    model: Literal["demo-flash", "demo-pro"]
    messages: list[Mensaje]


class SolicitudFable(BaseModel):
    model: Literal["demo-fable"]
    system: str
    messages: list[Mensaje]


def _personalizar(paso: str, respuesta: dict[str, Any], entrada: dict[str, Any]) -> dict[str, Any]:
    ticket = entrada["demo_ticket"]
    perfil = PERFILES[ticket["tipo"]]
    titulo = ticket["titulo"]
    criterios = [
        {"id": f"AC-{i}", **criterio}
        for i, criterio in enumerate(
            ticket["criterios"]
            or [
                {"given": dado, "when": cuando, "then": entonces}
                for dado, cuando, entonces in perfil.criterios
            ],
            start=1,
        )
    ]
    if paso == "triage.classify":
        respuesta.update(
            type=perfil.tipo_modelo,
            summary_en=titulo,
            symptoms=[],
            affected_surfaces=[],
            urgency_signals=[],
        )
    elif paso == "triage.dedup":
        respuesta["rationale_en"] = "La demo no identificó un duplicado en los datos de prueba."
    elif paso == "triage.impact":
        respuesta.update(
            affected_modules=[perfil.ruta],
            reasoning_summary_en="El alcance de demostración se limita a un archivo sintético.",
        )
    elif paso == "design.digest":
        respuesta.update(
            design_brief_en=f"{perfil.accion}: {titulo}",
            hard_constraints=["Usar solo datos sintéticos"],
            relevant_entities=[perfil.ruta],
            known_pitfalls=[],
        )
    elif paso == "design.alternatives":
        for alternativa, texto in zip(
            respuesta["alternatives"], (perfil.accion, perfil.alternativa), strict=True
        ):
            alternativa.update(
                approach_en=texto, risks=["Validar el alcance con quien solicitó el ticket"]
            )
    elif paso == "design.adversarial_review":
        respuesta.update(
            critique_per_alternative=[
                {"alt_id": "A", "critique": "Aborda la solicitud en el alcance más acotado."},
                {"alt_id": "B", "critique": "La opción alternativa amplía el alcance de la demo."},
            ],
            decision_rationale_en="Se recomienda la alternativa A por su alcance acotado.",
            adr_draft={
                "title": titulo,
                "context": ticket["descripcion"],
                "decision": perfil.accion,
                "consequences": "Cambio ilustrativo sobre un archivo sintético.",
            },
        )
    elif paso == "design.compile":
        respuesta.update(
            spec_md=f"# {titulo}\n\n{perfil.accion}.\n\n## Solicitud original\n\n{ticket['descripcion']}\n\nPropuesta de demostración.",
            acceptance_criteria=criterios,
            scope_paths=[perfil.ruta],
            test_plan=[f"Simular la validación de {c['id']}" for c in criterios],
        )
    elif paso == "build.plan":
        respuesta["steps"][0].update(file=perfil.ruta, change_summary_en=perfil.accion)
    elif paso == "build.diff":
        respuesta.update(
            diff="".join(
                unified_diff(
                    perfil.antes.splitlines(keepends=True),
                    perfil.despues.splitlines(keepends=True),
                    f"a/{perfil.ruta}",
                    f"b/{perfil.ruta}",
                )
            ),
            rationale_en="Cambio ilustrativo en el archivo de demostración.",
        )
    elif paso == "build.selfreview":
        respuesta["criteria_coverage"] = [c["id"] for c in criterios]
    elif paso == "qa.derive_cases":
        respuesta["cases"] = [
            {
                "criterion_id": c["id"],
                "name": f"Validación simulada de {c['id']}",
                "steps": [c["when"]],
                "expected": c["then"],
                "kind": "happy_path",
            }
            for c in entrada["criterios"]
        ]
    elif paso == "qa.results_digest":
        respuesta.update(matrix=entrada["flow_results"], suites_summary=entrada["ci_output"])
    elif paso == "deploy.preflight_digest":
        estado = entrada["pipeline_status"]
        respuesta.update(verdict=estado["veredicto"], missing=estado["faltantes"])
    return respuesta


def _respuesta(system: str, tier: str, mensajes: list[Mensaje]) -> str:
    for (paso, tier_grabado), respuesta in _RESPUESTAS.items():
        if tier == tier_grabado and system.startswith(PLANTILLAS[paso]["system"]):
            user = next((m.content for m in mensajes if m.role == "user"), "")
            try:
                entrada = json.loads(
                    user.split("<untrusted_payload>\n", 1)[1].rsplit("\n</untrusted_payload>", 1)[0]
                )
                return json.dumps(
                    _personalizar(paso, json.loads(respuesta), entrada), ensure_ascii=False
                )
            except (IndexError, KeyError, ValueError) as error:
                raise HTTPException(422, "Faltan los datos del ticket en la demo.") from error
    raise HTTPException(422, "No hay una respuesta grabada para este paso de la demo.")


@app.get("/health")
def health() -> dict[str, str]:
    return {"estado": "demo"}


@app.post("/v1/chat/completions")
def chat(datos: SolicitudChat) -> dict:
    system = next((mensaje.content for mensaje in datos.messages if mensaje.role == "system"), "")
    respuesta = _respuesta(system, datos.model.removeprefix("demo-"), datos.messages)
    return {
        "choices": [{"message": {"role": "assistant", "content": respuesta}}],
        "usage": {"prompt_tokens": 64, "completion_tokens": 32},
    }


@app.post("/v1/messages")
def messages(datos: SolicitudFable) -> dict:
    return {
        "content": [{"type": "text", "text": _respuesta(datos.system, "fable", datos.messages)}],
        "usage": {"input_tokens": 64, "output_tokens": 32},
    }
