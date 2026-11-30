import { afterEach, expect, it, vi } from "vitest";

import { crearArranqueRender } from "./arranqueRender";

afterEach(() => {
  vi.restoreAllMocks();
  vi.useRealTimers();
});

it("comparte la espera y distingue la página de arranque de una API lista", async () => {
  vi.useFakeTimers();
  const fetch = vi
    .spyOn(globalThis, "fetch")
    .mockResolvedValueOnce(new Response("<html>Starting</html>"))
    .mockResolvedValueOnce(Response.json({ estado: "ok" }))
    .mockResolvedValueOnce(Response.json({ estado: "ok" }));
  const arranque = crearArranqueRender("https://kallicode-prueba.onrender.com");
  const inicio = arranque.esperar();
  const peticion = arranque.esperar();
  expect(inicio).toBe(peticion);
  expect(arranque.estaEsperando()).toBe(true);
  expect(fetch).toHaveBeenCalledTimes(1);
  expect(fetch.mock.calls[0]?.[0]).toBe("https://kallicode-prueba.onrender.com/health");

  await vi.advanceTimersByTimeAsync(2_000);
  expect(await peticion).toBe(true);
  expect(arranque.estaEsperando()).toBe(false);
  expect(await arranque.esperar()).toBe(true);
  expect(fetch).toHaveBeenCalledTimes(2);

  await vi.advanceTimersByTimeAsync(15 * 60_000);
  expect(await arranque.esperar()).toBe(true);
  expect(fetch).toHaveBeenCalledTimes(3);
});

it("limita la espera incluso cuando la sonda no recibe respuesta", async () => {
  vi.useFakeTimers();
  vi.spyOn(globalThis, "fetch").mockImplementation(
    (_url, opciones) =>
      new Promise((_resolver, rechazar) => {
        opciones?.signal?.addEventListener("abort", () => rechazar(opciones.signal?.reason));
      }),
  );
  const arranque = crearArranqueRender("https://kallicode-prueba.onrender.com");
  const espera = arranque.esperar();

  await vi.advanceTimersByTimeAsync(90_000);
  expect(await espera).toBe(false);
  expect(arranque.estaEsperando()).toBe(false);
});

it("omite la comprobación cuando la API usa el proxy local", async () => {
  const fetch = vi.spyOn(globalThis, "fetch");
  expect(await crearArranqueRender("").esperar()).toBe(true);
  expect(fetch).not.toHaveBeenCalled();
});
