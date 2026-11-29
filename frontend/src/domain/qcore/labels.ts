// Résolution des libellés du manifeste et formatage des nombres (qcore 7.3).
import { useTranslation } from "react-i18next";
import type { DomainManifest, FieldDefinition, FieldGroup, I18nLabel, NodeType } from "./types";

export function resolveLabel(label: I18nLabel | null | undefined, lang: string): string {
  if (label == null) return "";
  if (typeof label === "string") return label;
  const short = lang.slice(0, 2) as "fr" | "en";
  return label[short] ?? label.fr ?? label.en ?? "";
}

/** `L(label)` dans la langue courante. */
export function useLabel(): (label: I18nLabel | null | undefined) => string {
  const { i18n } = useTranslation();
  const lang = i18n?.language ?? "fr";
  return (label) => resolveLabel(label, lang);
}

/** Arrondi d'affichage : 4 chiffres significatifs (la valeur complète va au survol). */
export function formatNumber(v: number | null | undefined, lang = "fr", digits = 4): string {
  if (v == null || Number.isNaN(v)) return "—";
  if (v === 0) return "0";
  return new Intl.NumberFormat(lang.startsWith("en") ? "en-GB" : "fr-FR", {
    maximumSignificantDigits: digits,
  }).format(v);
}

export function nodeType(m: DomainManifest, id: string): NodeType | undefined {
  return m.node_types.find((t) => t.id === id);
}

export function findField(groups: FieldGroup[], id: string): FieldDefinition | undefined {
  for (const g of groups) for (const f of g.fields) if (f.id === id) return f;
  return undefined;
}

/** Couleurs nommées du manifeste → teinte d'affichage. */
const PALETTE: Record<string, string> = {
  slate: "#64748b",
  stone: "#78716c",
  amber: "#d97706",
  sky: "#0284c7",
  blue: "#2563eb",
  violet: "#7c3aed",
  emerald: "#059669",
  rose: "#e11d48",
  orange: "#ea580c",
  teal: "#0d9488",
};

export function colorOf(name: string | undefined): string {
  return (name && PALETTE[name]) || PALETTE.slate;
}
