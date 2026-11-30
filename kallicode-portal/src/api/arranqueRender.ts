/** Render Free suspende el servicio tras 15 minutos sin tráfico entrante. */
const INACTIVIDAD_MS = 14 * 60_000;
const ESPERA_MAXIMA_MS = 90_000;
const PAUSA_MS = 2_000;

export function crearArranqueRender(base: string) {
  const origen = new URL(
    base || "/",
    typeof location === "undefined" ? "http://localhost" : location.origin,
  );
  const salud = origen.hostname.endsWith(".onrender.com") ? new URL("/health", origen).href : null;
  const oyentes = new Set<() => void>();
  let ultimaRespuesta = -Infinity;
  let enCurso: Promise<boolean> | null = null;

  function registrarRespuesta(respuesta: Response) {
    if (!salud) return;
    const respondioApi =
      respuesta.status < 500 &&
      (respuesta.status === 204 || respuesta.headers.get("content-type")?.includes("json"));
    ultimaRespuesta = respondioApi ? Date.now() : -Infinity;
  }

  async function comprobar(url: string): Promise<boolean> {
    const control = new AbortController();
    const limite = setTimeout(() => control.abort(), ESPERA_MAXIMA_MS);
    try {
      while (!control.signal.aborted) {
        try {
          const respuesta = await fetch(url, { signal: control.signal, cache: "no-store" });
          if (respuesta.ok && respuesta.headers.get("content-type")?.includes("application/json")) {
            const datos = await respuesta.json();
            if (datos?.estado === "ok") {
              registrarRespuesta(respuesta);
              return true;
            }
          }
        } catch {
          // Durante el arranque el proxy puede responder sin CORS.
        }
        if (!control.signal.aborted) await new Promise((r) => setTimeout(r, PAUSA_MS));
      }
      return false;
    } finally {
      clearTimeout(limite);
    }
  }

  function esperar(): Promise<boolean> {
    if (!salud || Date.now() - ultimaRespuesta < INACTIVIDAD_MS) return Promise.resolve(true);
    if (!enCurso) {
      enCurso = comprobar(salud).finally(() => {
        enCurso = null;
        oyentes.forEach((avisar) => avisar());
      });
      oyentes.forEach((avisar) => avisar());
    }
    return enCurso;
  }

  return {
    esperar,
    registrarRespuesta,
    estaEsperando: () => enCurso !== null,
    suscribir(avisar: () => void) {
      oyentes.add(avisar);
      return () => {
        oyentes.delete(avisar);
      };
    },
  };
}

export const arranqueRender = crearArranqueRender(import.meta.env.VITE_API_URL || "");
