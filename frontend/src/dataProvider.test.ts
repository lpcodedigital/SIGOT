import { describe, expect, it } from "vitest";

import { buildResourceUrl } from "./dataProvider";

describe("buildResourceUrl", () => {
  it("construye la ruta de una colección", () => {
    expect(buildResourceUrl("health")).toBe("/health/");
  });

  it("normaliza barras iniciales", () => {
    expect(buildResourceUrl("/health")).toBe("/health/");
  });

  it("añade el id para un recurso individual", () => {
    expect(buildResourceUrl("health", 7)).toBe("/health/7/");
  });

  it("compone recursos anidados", () => {
    expect(buildResourceUrl("prensa/medios")).toBe("/prensa/medios/");
  });
});
