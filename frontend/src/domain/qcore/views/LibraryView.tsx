// Vue LIBRARY (qcore 7.4) : bibliothèques d'un domaine. Sert aussi la page
// LibraryPage. Un élément partagé n'est modifiable que par un administrateur
// (vérifié par le serveur, 403 sinon).
import { useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { ApiError, qcApi } from "../api";
import { FieldEnvContext } from "../context";
import { formatNumber, useLabel } from "../labels";
import LibraryItemEditor from "../LibraryItemEditor";
import type { DomainManifest, FieldDefinition, LibraryItem } from "../types";

function cell(f: FieldDefinition, v: unknown, L: ReturnType<typeof useLabel>, lang: string): string {
  if (v === undefined || v === null) return "—";
  if (typeof v === "number") return formatNumber(v, lang, 6);
  if (typeof v === "boolean") return v ? "✓" : "✗";
  if (f.type === "select") return L(f.options.find((o) => o.value === v)?.label ?? String(v));
  return typeof v === "string" ? v : JSON.stringify(v);
}

export default function LibraryView({ manifest, onChanged }: { manifest: DomainManifest; onChanged?: () => void }) {
  const { t, i18n } = useTranslation();
  const L = useLabel();
  const lang = i18n?.language ?? "fr";
  const [active, setActive] = useState(manifest.libraries[0]?.id ?? "");
  const [items, setItems] = useState<Record<string, LibraryItem[]>>({});
  const [error, setError] = useState<string | null>(null);
  const [editing, setEditing] = useState<LibraryItem | "new" | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const all = await Promise.all(manifest.libraries.map((l) => qcApi.items(manifest.id, l.id)));
      setItems(Object.fromEntries(manifest.libraries.map((l, i) => [l.id, all[i]])));
      setError(null);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : t("qcore.networkError"));
    }
  }, [manifest, t]);
  useEffect(() => { void load(); }, [load]);

  const lib = manifest.libraries.find((l) => l.id === active);
  if (manifest.libraries.length === 0) return <p className="qc-muted">{t("qcore.library.none")}</p>;
  if (error) return <p className="qc-err" role="alert">{error}</p>;
  if (!lib) return null;
  const list = items[lib.id];
  const fields = lib.groups.flatMap((g) => g.fields).filter((f) => f.type !== "collection");
  const componentItems = lib.component_library ? items[lib.component_library] ?? [] : [];
  const keyOf = (id: number) => componentItems.find((c) => c.id === id)?.key ?? `#${id}`;

  const remove = async (it: LibraryItem) => {
    if (!window.confirm(t("qcore.confirmDelete"))) return;
    try {
      await qcApi.deleteItem(it.id);
      setMessage(null);
      await load();
      onChanged?.();
    } catch (e) {
      if (e instanceof ApiError && e.references.length) {
        setMessage(`${t("qcore.library.inUse")} ${e.references.map((r) => `${r.kind} #${r.id}`).join(", ")}`);
      } else setMessage(e instanceof ApiError ? e.message : t("qcore.networkError"));
    }
  };

  return (
    <FieldEnvContext.Provider value={{ domainId: manifest.id, manifest, libraries: items, nodes: [] }}>
      <div className="qc-view">
        <div role="tablist" className="qc-tablist">
          {manifest.libraries.map((l) => (
            <button key={l.id} type="button" role="tab" aria-selected={l.id === active}
              className={l.id === active ? "qc-tab qc-tab-active" : "qc-tab"}
              onClick={() => { setActive(l.id); setEditing(null); }}>
              {L(l.label)}
            </button>
          ))}
        </div>
        <div aria-live="polite">{message && <p className="qc-err" role="alert">{message}</p>}</div>
        {list === undefined ? <p className="qc-muted">{t("qcore.loading")}</p> : (
          <div className="qc-scroll">
            <table className="qc-table">
              <thead>
                <tr>
                  <th scope="col">{L(lib.key_label)}</th>
                  <th scope="col">{t("qcore.name")}</th>
                  {fields.map((f) => (
                    <th key={f.id} scope="col">{L(f.label)}{"unit" in f && f.unit ? ` (${f.unit})` : ""}</th>
                  ))}
                  {lib.kind === "compound" && <th scope="col">{t("qcore.library.components")}</th>}
                  <th scope="col">{t("qcore.library.scope")}</th>
                  <th scope="col"><span className="sr-only">{t("qcore.actions")}</span></th>
                </tr>
              </thead>
              <tbody>
                {list.map((it) => (
                  <tr key={it.id}>
                    <th scope="row">{it.key}</th>
                    <td>{it.name}</td>
                    {fields.map((f) => <td key={f.id}>{cell(f, it.properties[f.id], L, lang)}</td>)}
                    {lib.kind === "compound" && (
                      <td>{it.components.map((c) => `${keyOf(c.child_id)} × ${formatNumber(c.coefficient, lang)}`)
                        .join(", ")}</td>
                    )}
                    <td>{it.shared ? t("qcore.library.shared") : t("qcore.library.mine")}</td>
                    <td className="qc-row-actions">
                      <button type="button" onClick={() => setEditing(it)}>{t("qcore.edit")}</button>
                      <button type="button" onClick={() => void remove(it)}>{t("qcore.delete")}</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            {list.length === 0 && <p className="qc-muted">{t("qcore.library.empty")}</p>}
          </div>
        )}
        {editing ? (
          <LibraryItemEditor key={editing === "new" ? "new" : editing.id} domainId={manifest.id} library={lib}
            item={editing === "new" ? undefined : editing} componentItems={componentItems}
            onCancel={() => setEditing(null)}
            onSaved={async () => { setEditing(null); await load(); onChanged?.(); }} />
        ) : (
          <button type="button" className="qc-btn qc-btn-light" onClick={() => setEditing("new")}>
            + {t("qcore.library.newItem")}
          </button>
        )}
      </div>
    </FieldEnvContext.Provider>
  );
}
