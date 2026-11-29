/**
 * Panel del gate pendiente (§10): se elige la alternativa (Gate 1) y se escribe el
 * comentario. Aprobar o pedir cambios no decide aquí: abre el modal de firma, que muestra
 * qué se firma antes de enviarlo (KC-PT-06-7).
 */
import { useId, useState } from "react";

import type { Spec } from "../../api/tipos";
import { useI18n } from "../../estado/i18n";
import type { SolicitudFirma } from "./ModalFirma";
import { MIN_COMENTARIO_CAMBIOS } from "./pestanas";

interface Props {
  gate: number;
  alternativas: Spec["alternativas"];
  alternativa?: Spec["alternativas"][number];
  alElegir: (id: string) => void;
  alSolicitar: (solicitud: SolicitudFirma) => void;
}

export default function PanelGate({
  gate,
  alternativas,
  alternativa,
  alElegir,
  alSolicitar,
}: Props) {
  const { t } = useI18n();
  const [comentario, setComentario] = useState("");
  const idAlternativa = useId();
  const idComentario = useId();
  const idTitulo = useId();
  const conAlternativa = gate === 1 && alternativas.length > 1;

  function aprobar() {
    alSolicitar({
      decision: {
        accion: "approve",
        cuerpo: {
          comentario: comentario || undefined,
          alternativa_id: conAlternativa ? alternativa?.id : undefined,
        },
      },
      comentario,
      alternativa:
        conAlternativa && alternativa ? `${alternativa.id} · ${alternativa.titulo}` : undefined,
    });
  }

  function pedirCambios() {
    alSolicitar({ decision: { accion: "request-changes", cuerpo: { comentario } }, comentario });
  }

  return (
    <section
      className="gate-panel"
      aria-labelledby={idTitulo}
      data-testid="detalle-ticket.gate.panel"
    >
      <h2 id={idTitulo}>{t(`gate.g${gate}`)}</h2>
      {conAlternativa && (
        <div className="mb-8">
          <label htmlFor={idAlternativa}>{t("gate.alternativa")}</label>
          <select
            id={idAlternativa}
            value={alternativa?.id ?? ""}
            onChange={(e) => alElegir(e.target.value)}
            data-testid="detalle-ticket.gate.alternativa"
          >
            {alternativas.map((a) => (
              <option key={a.id} value={a.id}>
                {a.id} · {a.titulo}
              </option>
            ))}
          </select>
        </div>
      )}
      <label htmlFor={idComentario}>{t("gate.comentario")}</label>
      <textarea
        id={idComentario}
        rows={3}
        value={comentario}
        onChange={(e) => setComentario(e.target.value)}
        data-testid="detalle-ticket.gate.comentario"
      />
      <div className="fila gap-8 mt-10">
        <button
          type="button"
          className="btn ok flex-1"
          aria-haspopup="dialog"
          onClick={aprobar}
          data-testid="detalle-ticket.gate.aprobar"
        >
          {t("gate.aprobar")}
        </button>
        <button
          type="button"
          className="btn warn flex-1"
          aria-haspopup="dialog"
          disabled={comentario.length < MIN_COMENTARIO_CAMBIOS}
          onClick={pedirCambios}
          data-testid="detalle-ticket.gate.pedir-cambios"
        >
          {t("gate.cambios")}
        </button>
      </div>
    </section>
  );
}
