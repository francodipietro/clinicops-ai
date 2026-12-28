import type { Language } from "./i18n";

/** Resolve a session choice before the configured build default. */
export function resolveLanguage(
  configured: string | undefined,
  session: string | null,
): Language {
  if (session === "es" || session === "en") return session;
  return configured === "en" ? "en" : "es";
}
