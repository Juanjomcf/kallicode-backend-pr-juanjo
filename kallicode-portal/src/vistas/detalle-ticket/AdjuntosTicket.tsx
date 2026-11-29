import { useMutation } from "@tanstack/react-query";
import { z } from "zod";

import { api } from "../../api/client";
import type { TicketDetalle } from "../../api/tipos";
import { CajaError } from "../../componentes/ui";
import { useFormato } from "../../estado/formato";
import { useI18n } from "../../estado/i18n";

const DescargaEsquema = z.object({ download_url: z.url({ protocol: /^https?$/ }) });

export default function AdjuntosTicket({
  numero,
  adjuntos,
}: {
  numero: string;
  adjuntos: NonNullable<TicketDetalle["adjuntos"]>;
}) {
  const fmt = useFormato();
  const { t } = useI18n();
  const descarga = useMutation({
    mutationFn: (id: string) =>
      api.get(
        `/api/v1/tickets/${encodeURIComponent(numero)}/attachments/${encodeURIComponent(id)}`,
        { esquema: DescargaEsquema },
      ),
    onSuccess: ({ download_url }) => window.location.assign(download_url),
  });

  return (
    <section className="card" aria-label={t("adj.ticket")}>
      <h2 className="caption">{t("adj.ticket")}</h2>
      <ul className="subida-lista">
        {adjuntos.map((adjunto) => (
          <li key={adjunto.id}>
            <span className="mono">{adjunto.nombre_archivo}</span>
            <span className="subida-info">{fmt.bytes(adjunto.tamano_bytes)}</span>
            <button
              type="button"
              className="btn sm"
              onClick={() => descarga.mutate(adjunto.id)}
              disabled={descarga.isPending}
              aria-label={t("adj.descargar_archivo", { nombre: adjunto.nombre_archivo })}
            >
              {t("adj.descargar")}
            </button>
          </li>
        ))}
      </ul>
      <CajaError error={descarga.error} />
    </section>
  );
}
