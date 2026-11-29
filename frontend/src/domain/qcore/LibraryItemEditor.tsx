// Éditeur d'un élément de bibliothèque (qcore 7.3) : clé, nom, propriétés,
// et composants pour une bibliothèque composée.
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { ApiError, qcApi } from "./api";
import { moveItem } from "./fields/CollectionEditor";
import FieldGroupTabs, { errorsFromLoc, NO_ERRORS, toPatch, type FieldErrors } from "./fields/FieldGroupTabs";
import FieldInput from "./fields/FieldInput";
import { parseNumber } from "./fields/inputs";
import { useLabel } from "./labels";
import type { LibraryComponent, LibraryDefinition, LibraryItem, Props } from "./types";

interface Props_ {
  domainId: string;
  library: LibraryDefinition;
  /** Absent : création. */
  item?: LibraryItem;
  /** Éléments de la bibliothèque des composants (bibliothèque composée). */
  componentItems: LibraryItem[];
  onSaved: (item: LibraryItem) => void;
  onCancel: () => void;
}

export default function LibraryItemEditor({ domainId, library, item, componentItems, onSaved, onCancel }: Props_) {
  const { t } = useTranslation();
  const L = useLabel();
  const [key, setKey] = useState(item?.key ?? "");
  const [name, setName] = useState(item?.name ?? "");
  const [source, setSource] = useState(item?.source ?? "");
  const [draft, setDraft] = useState<Props>({});
  const [components, setComponents] = useState<LibraryComponent[]>(item?.components ?? []);
  const [errors, setErrors] = useState<FieldErrors>(NO_ERRORS);
  const [saving, setSaving] = useState(false);
  const compound = library.kind === "compound";
  const compFields = library.composition_groups.flatMap((g) => g.fields);

  const submit = async () => {
    setSaving(true);
    const comps = compound ? components.filter((c) => c.child_id > 0) : undefined;
    try {
      const saved = item
        ? await qcApi.updateItem(item.id, {
          ...(key !== item.key ? { key } : {}),
          ...(name !== item.name ? { name } : {}),
          ...(source !== (item.source ?? "") ? { source: source || null } : {}),
          properties: toPatch(draft),
          ...(compound ? { components: comps } : {}),
        })
        : await qcApi.createItem(domainId, library.id, {
          key, name, source: source || null,
          properties: Object.fromEntries(Object.entries(draft).filter(([, v]) => v !== undefined)),
          ...(compound ? { components: comps } : {}),
        });
      setDraft({});
      setErrors(NO_ERRORS);
      onSaved(saved);
    } catch (e) {
      if (e instanceof ApiError && e.fieldErrors.length) setErrors(errorsFromLoc(e.fieldErrors));
      else if (e instanceof ApiError) setErrors({ ...NO_ERRORS, other: [e.message] });
      else throw e;
    } finally {
      setSaving(false);
    }
  };

  return (
    <form className="qc-form qc-panel" onSubmit={(e) => { e.preventDefault(); void submit(); }}
      aria-label={item ? `${t("qcore.edit")} ${item.key}` : t("qcore.library.newItem")}>
      <div className="qc-fields">
        <label className="qc-label">
          {L(library.key_label)}
          <input className="qc-input" required maxLength={100} value={key} onChange={(e) => setKey(e.target.value)} />
        </label>
        <label className="qc-label">
          {t("qcore.name")}
          <input className="qc-input qc-input-wide" required maxLength={200} value={name}
            onChange={(e) => setName(e.target.value)} />
        </label>
      </div>
      <FieldGroupTabs groups={library.groups} base={item?.properties ?? {}} draft={draft} errors={errors}
        onField={(id, v) => setDraft((d) => ({ ...d, [id]: v }))} />
      {compound && (
        <fieldset className="qc-fieldset">
          <legend>{t("qcore.library.components")}</legend>
          <table className="qc-table">
            <thead>
              <tr>
                <th scope="col">{t("qcore.library.component")}</th>
                <th scope="col">{t("qcore.library.coefficient")}</th>
                {compFields.map((f) => <th key={f.id} scope="col">{L(f.label)}</th>)}
                <th scope="col"><span className="sr-only">{t("qcore.actions")}</span></th>
              </tr>
            </thead>
            <tbody>
              {components.map((c, i) => (
                <tr key={i}>
                  <td>
                    <select className="qc-input" aria-label={`${t("qcore.library.component")} ${i + 1}`}
                      value={c.child_id || ""}
                      onChange={(e) => setComponents(components.map((x, j) => j === i
                        ? { ...x, child_id: Number(e.target.value) || 0 } : x))}>
                      <option value="">—</option>
                      {componentItems.map((ci) => <option key={ci.id} value={ci.id}>{ci.key} — {ci.name}</option>)}
                    </select>
                  </td>
                  <td>
                    <input className="qc-input" inputMode="decimal" size={6}
                      aria-label={`${t("qcore.library.coefficient")} ${i + 1}`}
                      defaultValue={String(c.coefficient)}
                      onChange={(e) => {
                        const n = parseNumber(e.target.value);
                        if (n !== undefined && !Number.isNaN(n)) {
                          setComponents(components.map((x, j) => (j === i ? { ...x, coefficient: n } : x)));
                        }
                      }} />
                  </td>
                  {compFields.map((f) => (
                    <td key={f.id}>
                      <FieldInput field={f} compact value={c.properties?.[f.id]}
                        onChange={(v) => setComponents(components.map((x, j) => j === i
                          ? { ...x, properties: { ...x.properties, [f.id]: v } } : x))} />
                    </td>
                  ))}
                  <td className="qc-row-actions">
                    <button type="button" aria-label={t("qcore.moveUp")} disabled={i === 0}
                      onClick={() => setComponents(moveItem(components, i, i - 1))}>↑</button>
                    <button type="button" aria-label={t("qcore.remove")}
                      onClick={() => setComponents(components.filter((_, j) => j !== i))}>✕</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <button type="button" className="qc-btn qc-btn-light"
            onClick={() => setComponents([...components, { child_id: 0, coefficient: 1, properties: {} }])}>
            + {t("qcore.library.component")}
          </button>
        </fieldset>
      )}
      <label className="qc-label">
        {t("qcore.library.source")}
        <textarea className="qc-input qc-input-wide" rows={2} value={source} onChange={(e) => setSource(e.target.value)} />
      </label>
      <div aria-live="polite">
        {errors.other.map((m, i) => <p key={i} className="qc-err" role="alert">{m}</p>)}
      </div>
      <div className="qc-form-actions">
        <button type="submit" className="qc-btn" disabled={saving || !key.trim() || !name.trim()}>
          {saving ? t("qcore.saving") : t("qcore.save")}
        </button>
        <button type="button" className="qc-btn qc-btn-light" onClick={onCancel}>{t("qcore.cancel")}</button>
      </div>
    </form>
  );
}
