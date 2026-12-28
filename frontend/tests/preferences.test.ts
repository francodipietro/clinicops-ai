import { describe, expect, it } from "vitest";
import { resolveLanguage } from "../src/preferences";

describe("spec003:R5 — language configuration", () => {
  it("defaults to Spanish and permits an English build default", () => {
    expect(resolveLanguage(undefined, null)).toBe("es");
    expect(resolveLanguage("en", null)).toBe("en");
    expect(resolveLanguage("invalid", null)).toBe("es");
  });
  it("keeps the session selection without modifying the build default", () => {
    expect(resolveLanguage("en", "es")).toBe("es");
    expect(resolveLanguage("es", "en")).toBe("en");
    expect(resolveLanguage("en", null)).toBe("en");
  });
});
