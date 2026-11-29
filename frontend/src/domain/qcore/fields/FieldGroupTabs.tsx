// Groupes de champs présentés en onglets (qcore 7.3), et formulaire de
// propriétés avec brouillon local : rien n'est présenté comme enregistré avant
// la réponse du serveur.
import { useEffect, useId, useMemo, useState, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { ApiError } from "../api";
import { useLabel } from "../labels";
import type { FieldErrorDetail, FieldGroup, Props, QcNode, ResolvedValue } from "../types";
import FieldInput from "./FieldInput";

export interface FieldErrors {
  /** Message par champ de premier niveau. */
  fields: Record<string, string>;
  /** Messages des lignes de collection, par champ puis `ligne.sous-champ`. */
  rows: Record<string, Record<string, string>>;
  /** Erreurs qui ne désignent aucun champ. */
  other: string[];
}

export const NO_ERRORS: FieldErrors = { fields: {}, rows: {}, other: [] };

/** Place les erreurs 422 sur les champs désignés par `loc` (qcore 7.2). */
export function errorsFromLoc(details: FieldErrorDetail[]): FieldErrors {
  const out: FieldErrors = { fields: {}, rows: {}, other: [] };
  for (const d of details) {
    const i = d.loc.indexOf("properties");
    const field = i >= 0 ? d.loc[i + 1] : undefined;
    if (typeof field !== "string") {
      out.other.push(d.msg);
      continue;
    }
    const rest = d.loc.slice(i + 2);
    if (typeof rest[0] === "number") {
      const key = `${rest[0]}.${rest[1] ?? ""}`;
      (out.rows[field] ??= {})[key] = d.msg;
      out.fields[field] ??= d.msg;
    } else {
      out.fields[field] = rest.length ? `${rest.join(".")} : ${d.msg}` : d.msg;
    }
  }
  return out;
}

/** Valeur effective d'un champ : brouillon s'il existe, sinon valeur enregistrée. */
export function effective(base: Props, draft: Props, id: string): unknown {
  if (id in draft) return draft[id] ?? undefined;
  return base[id];
}

/** Brouillon → corps de PATCH : une valeur absente devient null (suppression). */
export function toPatch(draft: Props): Props {
  return Object.fromEntries(Object.entries(draft).map(([k, v]) => [k, v === undefined ? null : v]));
}

interface TabsProps {
  groups: FieldGroup[];
  base: Props;
  draft: Props;
  onField: (id: string, value: unknown) => void;
  errors: FieldErrors;
  computed?: Record<string, ResolvedValue>;
  nodeType?: string;
  node?: QcNode;
  focusField?: string | null;
}

export default function FieldGroupTabs({ groups, base, draft, onField, errors, computed, nodeType, node,
  focusField }: TabsProps) {
  const L = useLabel();
  const tabsId = useId();
  const groupOf = (fid: string | null | undefined) =>
    fid ? groups.findIndex((g) => g.fields.some((f) => f.id === fid)) : -1;
  const [active, setActive] = useState(() => Math.max(0, groupOf(focusField)));
  useEffect(() => {
    const g = groupOf(focusField);
    if (g >= 0) setActive(g);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [focusField]);
  if (groups.length === 0) return null;
  const current = groups[Math.min(active, groups.length - 1)];
  const groupHasError = (g: FieldGroup) => g.fields.some((f) => errors.fields[f.id]);

  return (
    <div className="qc-tabs">
      {groups.length > 1 && (
        <div role="tablist" className="qc-tablist">
          {groups.map((g, i) => (
            <button
              key={g.id}
              type="button"
              role="tab"
              id={`${tabsId}-${g.id}`}
              aria-selected={g === current}
              className={g === current ? "qc-tab qc-tab-active" : "qc-tab"}
              onClick={() => setActive(i)}
            >
              {L(g.label)}
              {groupHasError(g) && <span className="qc-err-dot" aria-hidden="true"> ●</span>}
            </button>
          ))}
        </div>
      )}
      <div role={groups.length > 1 ? "tabpanel" : undefined} aria-labelledby={`${tabsId}-${current.id}`}
        className="qc-fields">
        {current.fields.map((f) => (
          <FieldInput
            key={f.id}
            field={f}
            value={effective(base, draft, f.id)}
            onChange={(v) => onField(f.id, v)}
            error={errors.fields[f.id]}
            errors={errors.rows[f.id]}
            resolved={computed?.[f.id]}
            groups={groups}
            dirty={f.id in draft}
            widgetKey={nodeType ? `${nodeType}.${f.id}` : undefined}
            node={node}
            highlight={focusField === f.id}
          />
        ))}
      </div>
    </div>
  );
}

interface FormProps {
  groups: FieldGroup[];
  properties: Props;
  /** Enregistre le PATCH ; lève ApiError (422) pour placer les erreurs. */
  onSave: (patch: Props) => Promise<unknown>;
  computed?: Record<string, ResolvedValue>;
  nodeType?: string;
  node?: QcNode;
  focusField?: string | null;
  /** Contenu en tête (nom, etc.) dont les modifications comptent dans le brouillon. */
  header?: ReactNode;
  extraDirty?: boolean;
  onReset?: () => void;
}

/** Formulaire de propriétés : brouillon, indicateur « non enregistré », erreurs par champ. */
export function PropertiesForm({ groups, properties, onSave, computed, nodeType, node, focusField, header,
  extraDirty, onReset }: FormProps) {
  const { t } = useTranslation();
  const [draft, setDraft] = useState<Props>({});
  const [errors, setErrors] = useState<FieldErrors>(NO_ERRORS);
  const [saving, setSaving] = useState(false);
  const dirty = Object.keys(draft).length > 0 || !!extraDirty;
  const key = useMemo(() => JSON.stringify(properties), [properties]);
  // Une nouvelle version enregistrée remplace le brouillon déjà envoyé.
  useEffect(() => setErrors(NO_ERRORS), [key]);

  const save = async () => {
    setSaving(true);
    try {
      await onSave(toPatch(draft));
      setDraft({});
      setErrors(NO_ERRORS);
    } catch (e) {
      if (e instanceof ApiError && e.fieldErrors.length) setErrors(errorsFromLoc(e.fieldErrors));
      else if (e instanceof ApiError) setErrors({ ...NO_ERRORS, other: [e.message] });
      else throw e;
    } finally {
      setSaving(false);
    }
  };

  return (
    <form
      className="qc-form"
      onSubmit={(e) => {
        e.preventDefault();
        void save();
      }}
    >
      {header}
      <FieldGroupTabs groups={groups} base={properties} draft={draft} errors={errors} computed={computed}
        nodeType={nodeType} node={node} focusField={focusField}
        onField={(id, v) => setDraft((d) => ({ ...d, [id]: v }))} />
      <div aria-live="polite" className="qc-form-status">
        {errors.other.map((m, i) => (
          <p key={i} className="qc-err" role="alert">{m}</p>
        ))}
        {dirty && <p className="qc-unsaved">{t("qcore.unsaved")}</p>}
      </div>
      <div className="qc-form-actions">
        <button type="submit" className="qc-btn" disabled={!dirty || saving}>
          {saving ? t("qcore.saving") : t("qcore.save")}
        </button>
        {dirty && (
          <button type="button" className="qc-btn qc-btn-light" onClick={() => {
            setDraft({});
            setErrors(NO_ERRORS);
            onReset?.();
          }}>
            {t("qcore.cancel")}
          </button>
        )}
      </div>
    </form>
  );
}
