// Vue TABLES (qcore 7.4) : « tableau de série » par TableView du manifeste.
// Édition en série, application d'une valeur à une sélection de lignes, et
// enregistrement en un seul PATCH /projects/{pid}/nodes (une seule révision).
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { ApiError, qcApi } from "../api";
import { useProjectEnv } from "../context";
import { Control } from "../fields/FieldInput";
import { effective, errorsFromLoc, toPatch } from "../fields/FieldGroupTabs";
import { findField, useLabel } from "../labels";
import type { DomainManifest, FieldDefinition, Props, QcNode, TableView } from "../types";

/** Définition d'une colonne : le champ du premier type visé qui la porte. */
function columnField(manifest: DomainManifest, types: string[], col: string): FieldDefinition | undefined {
  for (const t of types) {
    const nt = manifest.node_types.find((x) => x.id === t);
    const f = nt && findField(nt.groups, col);
    if (f) return f;
  }
  return undefined;
}

export function SeriesTable({ table }: { table: TableView }) {
  const { t } = useTranslation();
  const L = useLabel();
  const { project, manifest, mutate, select } = useProjectEnv();
  const [drafts, setDrafts] = useState<Record<number, Props>>({});
  const [picked, setPicked] = useState<Set<number>>(new Set());
  const [applyCol, setApplyCol] = useState(table.columns[0] ?? "");
  const [applyValue, setApplyValue] = useState<unknown>(undefined);
  const [errors, setErrors] = useState<Record<number, Record<string, string>>>({});
  const [other, setOther] = useState<string[]>([]);
  const [saving, setSaving] = useState(false);

  const rows = project.nodes.filter((n) => table.node_types.includes(n.type))
    .sort((a, b) => (a.system_id ?? 0) - (b.system_id ?? 0) || a.position - b.position);
  const cols = table.columns.map((c) => ({ id: c, field: columnField(manifest, table.node_types, c) }))
    .filter((c): c is { id: string; field: FieldDefinition } => !!c.field);
  const dirtyIds = Object.keys(drafts).map(Number).filter((id) => Object.keys(drafts[id]).length > 0);
  const setCell = (nid: number, col: string, v: unknown) =>
    setDrafts((d) => ({ ...d, [nid]: { ...d[nid], [col]: v } }));
  const allPicked = rows.length > 0 && rows.every((r) => picked.has(r.id));
  const applyField = cols.find((c) => c.id === applyCol)?.field;
  const hasField = (n: QcNode, col: string) => {
    const nt = manifest.node_types.find((x) => x.id === n.type);
    return !!nt && !!findField(nt.groups, col);
  };

  const save = async () => {
    const items = dirtyIds.map((id) => ({ id, properties: toPatch(drafts[id]) }));
    setSaving(true);
    try {
      const res = await mutate((r) => qcApi.updateNodes(project.id, items, r), { rethrow: true });
      if (res.ok) {
        setDrafts({});
        setErrors({});
        setOther([]);
      }
    } catch (e) {
      if (e instanceof ApiError && e.fieldErrors.length) {
        const byRow: Record<number, Record<string, string>> = {};
        const rest: string[] = [];
        for (const d of e.fieldErrors) {
          const idx = d.loc[1];
          const nid = typeof idx === "number" ? items[idx]?.id : undefined;
          const f = errorsFromLoc([d]);
          const key = Object.keys(f.fields)[0];
          if (nid !== undefined && key) byRow[nid] = { ...byRow[nid], [key]: f.fields[key] };
          else rest.push(d.msg);
        }
        setErrors(byRow);
        setOther(rest);
      } else if (e instanceof ApiError) {
        setOther([e.message]);
      }
    } finally {
      setSaving(false);
    }
  };

  return (
    <section className="qc-panel" aria-labelledby={`qc-table-${table.id}`}>
      <h3 id={`qc-table-${table.id}`} className="qc-h3">{L(table.label)}</h3>
      {rows.length === 0 ? <p className="qc-muted">{t("qcore.tables.empty")}</p> : (
        <div className="qc-scroll">
          <table className="qc-table qc-series">
            <thead>
              <tr>
                <th scope="col">
                  <input type="checkbox" aria-label={t("qcore.tables.selectAll")} checked={allPicked}
                    onChange={() => setPicked(allPicked ? new Set() : new Set(rows.map((r) => r.id)))} />
                </th>
                <th scope="col">{t("qcore.name")}</th>
                {cols.map((c) => (
                  <th key={c.id} scope="col">
                    {L(c.field.label)}{"unit" in c.field && c.field.unit ? ` (${c.field.unit})` : ""}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((n) => (
                <tr key={n.id} className={n.id in drafts && Object.keys(drafts[n.id]).length ? "qc-row-dirty" : undefined}>
                  <td>
                    <input type="checkbox" aria-label={`${t("qcore.tables.select")} ${n.name}`} checked={picked.has(n.id)}
                      onChange={() => setPicked((p) => {
                        const next = new Set(p);
                        if (next.has(n.id)) next.delete(n.id);
                        else next.add(n.id);
                        return next;
                      })} />
                  </td>
                  <th scope="row">
                    <button type="button" className="qc-link" onClick={() => select({ kind: "node", id: n.id })}>
                      {n.name}
                    </button>
                  </th>
                  {cols.map((c) => {
                    const draft = drafts[n.id] ?? {};
                    const err = errors[n.id]?.[c.id];
                    return (
                      <td key={c.id}>
                        {hasField(n, c.id) ? (
                          <span className="qc-cell" aria-label={`${L(c.field.label)} ${n.name}`}>
                            <Control field={c.field} compact value={effective(n.properties, draft, c.id)}
                              invalid={!!err} resolved={n.computed?.[c.id]} dirty={c.id in draft}
                              onChange={(v) => setCell(n.id, c.id, v)} />
                            {err && <span className="qc-err" role="alert">{err}</span>}
                          </span>
                        ) : <span className="qc-muted">—</span>}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {rows.length > 0 && (
        <div className="qc-inline-form" role="group" aria-label={t("qcore.tables.applyToSelection")}>
          <span>{t("qcore.tables.applyToSelection")} ({picked.size})</span>
          <select className="qc-input" aria-label={t("qcore.tables.column")} value={applyCol}
            onChange={(e) => { setApplyCol(e.target.value); setApplyValue(undefined); }}>
            {cols.map((c) => <option key={c.id} value={c.id}>{L(c.field.label)}</option>)}
          </select>
          {applyField && (
            <span className="qc-cell" aria-label={t("qcore.tables.value")}>
              <Control key={applyCol} field={applyField} compact value={applyValue} onChange={setApplyValue} />
            </span>
          )}
          <button type="button" className="qc-btn qc-btn-light" disabled={picked.size === 0}
            onClick={() => {
              for (const id of picked) {
                const n = rows.find((r) => r.id === id);
                if (n && hasField(n, applyCol)) setCell(id, applyCol, applyValue);
              }
            }}>
            {t("qcore.tables.apply")}
          </button>
        </div>
      )}
      <div className="qc-form-actions">
        <button type="button" className="qc-btn" disabled={dirtyIds.length === 0 || saving} onClick={() => void save()}>
          {saving ? t("qcore.saving") : t("qcore.save")}
        </button>
        {dirtyIds.length > 0 && (
          <button type="button" className="qc-btn qc-btn-light" onClick={() => { setDrafts({}); setErrors({}); }}>
            {t("qcore.cancel")}
          </button>
        )}
      </div>
      <div aria-live="polite">
        {other.map((m, i) => <p key={i} className="qc-err" role="alert">{m}</p>)}
        {dirtyIds.length > 0 && <p className="qc-unsaved">{t("qcore.unsaved")} ({dirtyIds.length})</p>}
      </div>
    </section>
  );
}

export default function TablesView() {
  const { t } = useTranslation();
  const { manifest } = useProjectEnv();
  if (manifest.ui.tables.length === 0) return <p className="qc-muted">{t("qcore.tables.none")}</p>;
  return (
    <div className="qc-view">
      {manifest.ui.tables.map((tv) => <SeriesTable key={tv.id} table={tv} />)}
    </div>
  );
}
