// Champ calculé surchargeable (qcore 4.6, 7.3) : valeur résolue, unité,
// origine, sélecteur de mode, et détail (données manquantes ou paramètres).
import { useId } from "react";
import { useTranslation } from "react-i18next";
import { findField, formatNumber, useLabel } from "../labels";
import type { ComputedField, FieldGroup, ResolvedValue } from "../types";
import { NumberInput } from "./inputs";

export interface ComputedStored {
  mode?: "computed" | "entered" | "ignored";
  value?: number;
}

interface Props {
  field: ComputedField;
  value: unknown;
  onChange: (value: ComputedStored | undefined) => void;
  /** Valeur résolue par le serveur pour la dernière version enregistrée. */
  resolved?: ResolvedValue;
  /** Groupes du type, pour nommer les données manquantes. */
  groups?: FieldGroup[];
  projectGroups?: FieldGroup[];
  dirty?: boolean;
  compact?: boolean;
  id?: string;
  invalid?: boolean;
}

function stored(value: unknown): ComputedStored {
  return value && typeof value === "object" ? (value as ComputedStored) : {};
}

export default function ComputedFieldInput({
  field, value, onChange, resolved, groups = [], projectGroups = [], dirty, compact, id, invalid,
}: Props) {
  const { t, i18n } = useTranslation();
  const L = useLabel();
  const lang = i18n?.language ?? "fr";
  const s = stored(value);
  const mode = s.mode ?? "computed";
  const detailId = useId();

  const setMode = (m: string) => {
    if (m === "computed") onChange(undefined); // absent = calculé
    else if (m === "ignored") onChange({ mode: "ignored" });
    else onChange({ mode: "entered", ...(s.value !== undefined ? { value: s.value } : {}) });
  };

  const nameOf = (dep: string) => {
    if (dep.startsWith("project.")) {
      const f = findField(projectGroups, dep.slice(8));
      return f ? `${L(f.label)} (${t("qcore.computed.ofProject")})` : dep;
    }
    const f = findField(groups, dep);
    return f ? L(f.label) : dep;
  };

  const origin = resolved?.origin;
  const shown = resolved && !dirty
    ? resolved.value === null
      ? t("qcore.computed.unavailable")
      : `${formatNumber(resolved.value, lang)} ${resolved.unit}`
    : null;

  return (
    <div className={compact ? "qc-computed qc-computed-compact" : "qc-computed"}>
      <div className="qc-computed-line">
        {shown !== null && (
          <output className="qc-computed-value" title={resolved?.value != null ? String(resolved.value) : undefined}
            aria-describedby={detailId}>
            {shown}
            {origin && <span className={`qc-origin qc-origin-${origin}`}> — {t(`qcore.computed.origin.${origin}`)}</span>}
          </output>
        )}
        {dirty && <span className="qc-muted">{t("qcore.computed.afterSave")}</span>}
        <select
          id={id}
          className="qc-input"
          aria-label={`${L(field.label)} — ${t("qcore.computed.mode")}`}
          aria-invalid={invalid || undefined}
          value={mode}
          onChange={(e) => setMode(e.target.value)}
        >
          <option value="computed">{t("qcore.computed.mode_computed")}</option>
          {field.overridable !== false && <option value="entered">{t("qcore.computed.mode_entered")}</option>}
          {field.allow_ignore !== false && <option value="ignored">{t("qcore.computed.mode_ignored")}</option>}
        </select>
        {mode === "entered" && (
          <NumberInput
            field={{ id: field.id, label: field.label, type: "quantity", unit: field.unit, min: field.min }}
            value={s.value}
            compact={compact}
            invalid={invalid}
            onChange={(v) => onChange(v === undefined ? { mode: "entered" } : { mode: "entered", value: v })}
          />
        )}
      </div>
      {!compact && !dirty && resolved && mode === "computed" && (
        <div id={detailId} className="qc-computed-detail">
          {resolved.missing.length > 0 ? (
            <div>
              <strong>{t("qcore.computed.missing")}</strong>
              <ul>
                {resolved.missing.map((m) => (
                  <li key={m}>{nameOf(m)}</li>
                ))}
              </ul>
            </div>
          ) : (
            <details>
              <summary>{t("qcore.computed.details")}</summary>
              {Object.keys(resolved.inputs).length > 0 && (
                <dl className="qc-dl">
                  {Object.entries(resolved.inputs).map(([k, v]) => (
                    <div key={k}>
                      <dt>{k}</dt>
                      <dd>{typeof v === "number" ? formatNumber(v, lang, 6) : String(v)}</dd>
                    </div>
                  ))}
                </dl>
              )}
              {resolved.assumptions.length > 0 && (
                <>
                  <strong>{t("qcore.computed.assumptions")}</strong>
                  <ul>
                    {resolved.assumptions.map((a) => (
                      <li key={a}>{a}</li>
                    ))}
                  </ul>
                </>
              )}
              {resolved.diagnostics.map((d, i) => (
                <p key={i} className={`qc-diag qc-sev-${d.severity}`}>{d.message}</p>
              ))}
            </details>
          )}
        </div>
      )}
    </div>
  );
}
