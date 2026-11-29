// Inspecteurs (qcore 7.3) : formulaires générés pour l'objet sélectionné.
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { qcApi } from "./api";
import { useProjectEnv } from "./context";
import { PropertiesForm } from "./fields/FieldGroupTabs";
import { useLabel } from "./labels";
import type { Props } from "./types";

function NameField({ value, onChange }: { value: string; onChange: (v: string) => void }) {
  const { t } = useTranslation();
  return (
    <div className="qc-field">
      <label className="qc-label">
        {t("qcore.name")}
        <input className="qc-input qc-input-wide" value={value} required maxLength={200}
          onChange={(e) => onChange(e.target.value)} />
      </label>
    </div>
  );
}

function DeleteButton({ onDelete }: { onDelete: () => void }) {
  const { t } = useTranslation();
  return (
    <button type="button" className="qc-btn qc-btn-danger" onClick={() => {
      if (window.confirm(t("qcore.confirmDelete"))) onDelete();
    }}>
      {t("qcore.delete")}
    </button>
  );
}

/** Nom éditable + formulaire de propriétés, avec un seul bouton Enregistrer. */
function NamedForm({ name, groups, properties, save, computed, nodeType, focusField, node }: {
  name: string;
  groups: Parameters<typeof PropertiesForm>[0]["groups"];
  properties: Props;
  save: (body: { name?: string; properties: Props }) => Promise<unknown>;
  computed?: Parameters<typeof PropertiesForm>[0]["computed"];
  nodeType?: string;
  focusField?: string | null;
  node?: Parameters<typeof PropertiesForm>[0]["node"];
}) {
  const [draftName, setDraftName] = useState(name);
  useEffect(() => setDraftName(name), [name]);
  const nameDirty = draftName.trim() !== name && draftName.trim() !== "";
  return (
    <PropertiesForm
      groups={groups}
      properties={properties}
      computed={computed}
      nodeType={nodeType}
      node={node}
      focusField={focusField}
      extraDirty={nameDirty}
      onReset={() => setDraftName(name)}
      header={<NameField value={draftName} onChange={setDraftName} />}
      onSave={(patch) => save({ ...(nameDirty ? { name: draftName.trim() } : {}), properties: patch })}
    />
  );
}

export function ProjectInspector() {
  const { t } = useTranslation();
  const { project, manifest, mutate } = useProjectEnv();
  return (
    <section aria-labelledby="qc-insp-title">
      <h3 id="qc-insp-title" className="qc-h3">{t("qcore.project.settings")}</h3>
      <NamedForm name={project.name} groups={manifest.project_groups} properties={project.properties}
        save={(body) => mutate((r) => qcApi.updateProject(project.id, body, r), { rethrow: true })} />
    </section>
  );
}

export function SystemInspector({ id }: { id: number }) {
  const { t } = useTranslation();
  const L = useLabel();
  const { project, manifest, mutate, select } = useProjectEnv();
  const s = project.systems.find((x) => x.id === id);
  if (!s) return <p className="qc-muted">{t("qcore.notFound")}</p>;
  const st = manifest.system_types.find((x) => x.id === s.type);
  return (
    <section aria-labelledby="qc-insp-title">
      <h3 id="qc-insp-title" className="qc-h3">{L(st?.label) || s.type} — {s.name}</h3>
      <NamedForm name={s.name} groups={st?.groups ?? []} properties={s.properties}
        save={(body) => mutate((r) => qcApi.updateSystem(project.id, s.id, body, r), { rethrow: true })} />
      <DeleteButton onDelete={async () => {
        if ((await mutate((r) => qcApi.deleteSystem(project.id, s.id, r))).ok) select(null);
      }} />
    </section>
  );
}

export function NodeInspector({ id, field }: { id: number; field?: string | null }) {
  const { t } = useTranslation();
  const L = useLabel();
  const { project, manifest, mutate, select } = useProjectEnv();
  const n = project.nodes.find((x) => x.id === id);
  if (!n) return <p className="qc-muted">{t("qcore.notFound")}</p>;
  const nt = manifest.node_types.find((x) => x.id === n.type);
  return (
    <section aria-labelledby="qc-insp-title">
      <h3 id="qc-insp-title" className="qc-h3">{L(nt?.label) || n.type} — {n.name}</h3>
      <NamedForm name={n.name} groups={nt?.groups ?? []} properties={n.properties} computed={n.computed}
        nodeType={n.type} node={n} focusField={field}
        save={(body) => mutate((r) => qcApi.updateNode(project.id, n.id, body, r), { rethrow: true })} />
      <DeleteButton onDelete={async () => {
        if ((await mutate((r) => qcApi.deleteNode(project.id, n.id, r))).ok) select(null);
      }} />
    </section>
  );
}

export function EdgeInspector({ id, field }: { id: number; field?: string | null }) {
  const { t } = useTranslation();
  const L = useLabel();
  const { project, manifest, mutate, select } = useProjectEnv();
  const e = project.edges.find((x) => x.id === id);
  if (!e) return <p className="qc-muted">{t("qcore.notFound")}</p>;
  const et = manifest.edge_types.find((x) => x.id === e.type);
  const name = (nid: number) => project.nodes.find((n) => n.id === nid)?.name ?? `#${nid}`;
  return (
    <section aria-labelledby="qc-insp-title">
      <h3 id="qc-insp-title" className="qc-h3">
        {L(et?.label) || e.type} : {name(e.source_id)} → {name(e.target_id)}
      </h3>
      {(et?.groups.length ?? 0) > 0 ? (
        <PropertiesForm groups={et!.groups} properties={e.properties} focusField={field}
          onSave={(patch) => mutate((r) => qcApi.updateEdge(project.id, e.id, { properties: patch }, r),
            { rethrow: true })} />
      ) : (
        <p className="qc-muted">{t("qcore.edge.noFields")}</p>
      )}
      <DeleteButton onDelete={async () => {
        if ((await mutate((r) => qcApi.deleteEdge(project.id, e.id, r))).ok) select(null);
      }} />
    </section>
  );
}

export function SequenceInspector({ id, field }: { id: number; field?: string | null }) {
  const { t } = useTranslation();
  const L = useLabel();
  const { project, manifest, mutate, select } = useProjectEnv();
  const q = project.sequences.find((x) => x.id === id);
  if (!q || !manifest.sequence) return <p className="qc-muted">{t("qcore.notFound")}</p>;
  return (
    <section aria-labelledby="qc-insp-title">
      <h3 id="qc-insp-title" className="qc-h3">{L(manifest.sequence.label)} — {q.name}</h3>
      <NamedForm name={q.name} groups={manifest.sequence.groups} properties={q.properties} focusField={field}
        save={(body) => mutate((r) => qcApi.updateSequence(project.id, q.id, body, r), { rethrow: true })} />
      <DeleteButton onDelete={async () => {
        if ((await mutate((r) => qcApi.deleteSequence(project.id, q.id, r))).ok) select(null);
      }} />
    </section>
  );
}

/** Panneau latéral : inspecteur de l'objet sélectionné (ou de l'étude). */
export default function InspectorPanel() {
  const { t } = useTranslation();
  const { selection, select, project } = useProjectEnv();
  let body;
  switch (selection?.kind) {
    case "node":
      body = <NodeInspector id={selection.id} field={selection.field} />;
      break;
    case "edge":
      body = <EdgeInspector id={selection.id} field={selection.field} />;
      break;
    case "sequence":
      body = <SequenceInspector id={selection.id} field={selection.field} />;
      break;
    case "step": {
      const q = project.sequences.find((s) => s.steps.some((st) => st.id === selection.id));
      body = q ? <SequenceInspector id={q.id} /> : <p className="qc-muted">{t("qcore.notFound")}</p>;
      break;
    }
    case "system":
      body = <SystemInspector id={selection.id} />;
      break;
    case "library_item":
      body = <p className="qc-muted">{t("qcore.libraryItemRef", { id: selection.id })}</p>;
      break;
    default:
      body = <ProjectInspector />;
  }
  return (
    <aside className="qc-inspector" aria-label={t("qcore.inspector")}>
      {selection && selection.kind !== "project" && (
        <button type="button" className="qc-link" onClick={() => select(null)}>
          ← {t("qcore.project.settings")}
        </button>
      )}
      {/* Une clé par objet : changer de sélection repart d'un brouillon vide. */}
      <div key={`${selection?.kind ?? "project"}:${selection?.id ?? ""}`}>{body}</div>
    </aside>
  );
}
