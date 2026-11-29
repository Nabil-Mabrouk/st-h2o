// Composants élémentaires des formulaires générés (qcore 7.3).
// Règle commune : un champ vide est ABSENT (onChange(undefined)), jamais 0.
import { useEffect, useId, useState } from "react";
import { useTranslation } from "react-i18next";
import { formatNumber, useLabel } from "../labels";
import type {
  BooleanField,
  LibraryRefField,
  NodeRefField,
  NumberField,
  QuantityField,
  SelectField,
  StringField,
} from "../types";
import { useFieldEnv } from "../context";

export interface InputProps<F, V> {
  field: F;
  value: V | undefined;
  onChange: (value: V | undefined) => void;
  id?: string;
  invalid?: boolean;
  compact?: boolean;
}

/** Lit un nombre saisi (virgule ou point décimal). undefined si vide, NaN si invalide. */
export function parseNumber(text: string): number | undefined {
  const t = text.trim().replace(/\s/g, "").replace(",", ".");
  if (t === "") return undefined;
  const n = Number(t);
  return Number.isFinite(n) ? n : NaN;
}

function asNumber(v: unknown): number | undefined {
  return typeof v === "number" && Number.isFinite(v) ? v : undefined;
}

export function NumberInput({ field, value, onChange, id, invalid, compact }:
  InputProps<NumberField | QuantityField, number>) {
  const { t, i18n } = useTranslation();
  const [text, setText] = useState(value === undefined ? "" : String(value));
  const [bad, setBad] = useState(false);
  // Resynchronise quand la valeur change de l'extérieur (rechargement, « appliquer à la sélection »).
  useEffect(() => {
    const parsed = parseNumber(text);
    if (parsed !== value && !(parsed !== undefined && Number.isNaN(parsed))) {
      setText(value === undefined ? "" : String(value));
      setBad(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [value]);
  const unit = field.type === "quantity" ? field.unit : null;
  const suggested = asNumber(field.suggested);
  return (
    <span className="qc-num">
      <input
        id={id}
        inputMode="decimal"
        className="qc-input"
        aria-invalid={invalid || bad || undefined}
        value={text}
        size={compact ? 7 : 10}
        onChange={(e) => {
          setText(e.target.value);
          const n = parseNumber(e.target.value);
          if (n !== undefined && Number.isNaN(n)) {
            setBad(true);
            return;
          }
          setBad(false);
          onChange(n);
        }}
      />
      {unit && <span className="qc-unit">{unit}</span>}
      {bad && <span className="qc-err">{t("qcore.field.notANumber")}</span>}
      {suggested !== undefined && value === undefined && !compact && (
        <button type="button" className="qc-link" onClick={() => onChange(suggested)}>
          {t("qcore.field.useSuggested")} ({formatNumber(suggested, i18n?.language ?? "fr")})
        </button>
      )}
    </span>
  );
}

export function TextInput({ field, value, onChange, id, invalid }: InputProps<StringField, string>) {
  return (
    <input
      id={id}
      className="qc-input"
      aria-invalid={invalid || undefined}
      maxLength={field.max_length ?? 200}
      value={value ?? ""}
      onChange={(e) => onChange(e.target.value === "" ? undefined : e.target.value)}
    />
  );
}

/** Booléen à trois états : absent, oui, non (absent ≠ non). */
export function Toggle({ value, onChange, id, invalid }: InputProps<BooleanField, boolean>) {
  const { t } = useTranslation();
  return (
    <select
      id={id}
      className="qc-input"
      aria-invalid={invalid || undefined}
      value={value === undefined ? "" : value ? "true" : "false"}
      onChange={(e) => onChange(e.target.value === "" ? undefined : e.target.value === "true")}
    >
      <option value="">—</option>
      <option value="true">{t("qcore.field.yes")}</option>
      <option value="false">{t("qcore.field.no")}</option>
    </select>
  );
}

export function Select({ field, value, onChange, id, invalid, compact }: InputProps<SelectField, string>) {
  const { t } = useTranslation();
  const L = useLabel();
  const suggested = typeof field.suggested === "string" ? field.suggested : undefined;
  const sugLabel = field.options.find((o) => o.value === suggested)?.label;
  return (
    <span className="qc-num">
      <select
        id={id}
        className="qc-input"
        aria-invalid={invalid || undefined}
        value={value ?? ""}
        onChange={(e) => onChange(e.target.value === "" ? undefined : e.target.value)}
      >
        <option value="">—</option>
        {field.options.map((o) => (
          <option key={o.value} value={o.value}>
            {L(o.label)}
          </option>
        ))}
      </select>
      {suggested !== undefined && value === undefined && !compact && (
        <button type="button" className="qc-link" onClick={() => onChange(suggested)}>
          {t("qcore.field.useSuggested")} ({L(sugLabel)})
        </button>
      )}
    </span>
  );
}

export function LibraryPicker({ field, value, onChange, id, invalid }: InputProps<LibraryRefField, number>) {
  const { t } = useTranslation();
  const { libraries } = useFieldEnv();
  const items = libraries[field.library_id] ?? [];
  const [filter, setFilter] = useState("");
  const shown = filter
    ? items.filter((i) => `${i.key} ${i.name}`.toLowerCase().includes(filter.toLowerCase()) || i.id === value)
    : items;
  const searchId = useId();
  return (
    <span className="qc-num">
      {items.length > 8 && (
        <input
          id={searchId}
          className="qc-input qc-search"
          placeholder={t("qcore.field.search")}
          aria-label={t("qcore.field.search")}
          value={filter}
          size={8}
          onChange={(e) => setFilter(e.target.value)}
        />
      )}
      <select
        id={id}
        className="qc-input"
        aria-invalid={invalid || undefined}
        value={value === undefined ? "" : String(value)}
        onChange={(e) => onChange(e.target.value === "" ? undefined : Number(e.target.value))}
      >
        <option value="">—</option>
        {shown.map((i) => (
          <option key={i.id} value={i.id}>
            {i.key} — {i.name}
          </option>
        ))}
        {value !== undefined && !items.some((i) => i.id === value) && (
          <option value={value}>#{value} ({t("qcore.field.unknownItem")})</option>
        )}
      </select>
    </span>
  );
}

export function NodePicker({ field, value, onChange, id, invalid }: InputProps<NodeRefField, number>) {
  const { nodes } = useFieldEnv();
  const allowed = nodes.filter((n) => field.node_types.includes(n.type));
  return (
    <select
      id={id}
      className="qc-input"
      aria-invalid={invalid || undefined}
      value={value === undefined ? "" : String(value)}
      onChange={(e) => onChange(e.target.value === "" ? undefined : Number(e.target.value))}
    >
      <option value="">—</option>
      {allowed.map((n) => (
        <option key={n.id} value={n.id}>
          {n.name}
        </option>
      ))}
    </select>
  );
}
