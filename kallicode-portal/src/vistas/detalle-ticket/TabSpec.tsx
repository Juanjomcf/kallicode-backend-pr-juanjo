/** Pestaña Spec: alternativas evaluadas, criterios Given/When/Then y alcance autorizado. */
import type { Spec } from "../../api/tipos";
import Desplazable from "../../componentes/Desplazable";
import { CajaError, Cargando } from "../../componentes/ui";
import { useI18n } from "../../estado/i18n";
import SinDatos from "./SinDatos";

interface Props {
  datos?: Spec | null;
  error: Error | null;
  cargando: boolean;
  seleccionada?: string;
}

export default function TabSpec({ datos, error, cargando, seleccionada }: Props) {
  const { t } = useI18n();
  if (cargando) return <Cargando />;
  if (error) return <CajaError error={error} />;
  if (!datos) return <SinDatos zona="spec" />;
  return (
    <div className="columna gap-12" data-testid="detalle-ticket.spec.contenido">
      <p className="texto-tenue fs-12">
        {t("sp.version", { v: String(datos.version) })} · {t(`sp.estado.${datos.estado}`)}
      </p>
      <div>
        <b>{t("td.alt")}</b>
        <div className="grid2 mt-6">
          {datos.alternativas.map((a) => {
            const resaltada = seleccionada === undefined ? a.elegida : seleccionada === a.id;
            return (
              <div
                key={a.id}
                className={resaltada ? "card destacada" : "card"}
                aria-current={resaltada || undefined}
              >
                <b>
                  {a.id} · {a.titulo}
                </b>
                <p className="texto-tenue fs-12">{a.descripcion}</p>
                {a.recomendada && <p className="texto-tenue fs-12">{t("sp.recomendada")}</p>}
              </div>
            );
          })}
        </div>
      </div>
      <div>
        <b>{t("td.criterios")}</b>
        <Desplazable etiqueta={t("td.criterios")}>
          <table className="kc mt-6">
            <tbody>
              {datos.criterios.map((c) => (
                <tr key={c.id}>
                  <td className="ancho-60">
                    <b>{c.id}</b>
                  </td>
                  <td>{t("sp.criterio", { dado: c.given, cuando: c.when, entonces: c.then })}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Desplazable>
      </div>
      <div>
        <b>{t("td.scope")}</b>
        <p className="note mt-6">
          <span className="mono">{datos.scope_paths.join(" · ")}</span>
        </p>
      </div>
    </div>
  );
}
