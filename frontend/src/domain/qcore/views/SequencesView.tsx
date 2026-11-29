// Vue SEQUENCES (qcore 7.4) : séquences de chaque système ; les étapes sont
// une liste ordonnée éditable, où un même nœud peut revenir.
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { ApiError, qcApi } from "../api";
import { useProjectEnv } from "../context";
import { cleanRow, moveItem } from "../fields/CollectionEditor";
import FieldInput from "../fields/FieldInput";
import { errorsFromLoc, NO_ERRORS, type FieldErrors } from "../fields/FieldGroupTabs";
import { formatNumber, useLabel } from "../labels";
import { stepHint } from "../registry";
import type { Props, QcSequence, QcStep } from "../types";

type DraftStep = { node_id: number | undefined; properties: Props };

function SequenceEditor({ sequence }: { sequence: QcSequence }) {
  const { t, i18n } = useTranslation();
  const L = useLabel();
  const { project, manifest, mutate, select, selection } = useProjectEnv();
  const schema = manifest.sequence!;
  const stepFields = schema.step_groups.flatMap((g) => g.fields);
  const saved: DraftStep[] = sequence.steps.map((s) => ({ node_id: s.node_id, properties: s.properties ?? {} }));
  const [steps, setSteps] = useState<DraftStep[]>(saved);
  const [errors, setErrors] = useState<FieldErrors>(NO_ERRORS);
  const savedKey = JSON.stringify(saved);
  useEffect(() => setSteps(JSON.parse(savedKey) as DraftStep[]), [savedKey]);
  const dirty = JSON.stringify(steps) !== savedKey;
  const candidates = project.nodes
    .filter((n) => n.system_id === sequence.system_id && schema.step_node_types.includes(n.type))
    .sort((a, b) => a.position - b.position);
  const hint = stepHint(manifest.id);
  const selected = selection?.kind === "sequence" && selection.id === sequence.id;

  const save = async () => {
    const body = steps.filter((s) => s.node_id !== undefined)
      .map((s) => ({ node_id: s.node_id as number, properties: cleanRow(s.properties) }));
    try {
      const res = await mutate((r) => qcApi.replaceSteps(project.id, sequence.id, body, r), { rethrow: true });
      if (res.ok) setErrors(NO_ERRORS);
    } catch (e) {
      if (e instanceof ApiError && e.fieldErrors.length) {
        // loc = ["steps", i, "properties", champ] : on garde l'indice de l'étape.
        const out: FieldErrors = { fields: {}, rows: {}, other: [] };
        for (const d of e.fieldErrors) {
          const i = d.loc.indexOf("steps");
          const idx = i >= 0 ? d.loc[i + 1] : undefined;
          const sub = errorsFromLoc([d]);
          const field = Object.keys(sub.fields)[0];
          if (typeof idx === "number" && field) out.rows[field] = { ...out.rows[field], [String(idx)]: d.msg };
          else out.other.push(typeof idx === "number" ? `${L(schema.step_label)} ${idx + 1} : ${d.msg}` : d.msg);
        }
        setErrors(out);
      } else if (e instanceof ApiError) {
        setErrors({ ...NO_ERRORS, other: [e.message] });
      }
    }
  };

  return (
    <article className={`qc-panel${selected ? " qc-panel-selected" : ""}`} aria-label={sequence.name}>
      <header className="qc-column-head">
        <button type="button" className="qc-link qc-strong" onClick={() => select({ kind: "sequence", id: sequence.id })}>
          {sequence.name}
        </button>
        <span className="qc-muted qc-small">
          {schema.groups.flatMap((g) => g.fields).map((f) => {
            const v = sequence.properties[f.id];
            return typeof v === "number"
              ? `${L(f.label)} ${formatNumber(v, i18n?.language ?? "fr")}${"unit" in f ? ` ${f.unit}` : ""}`
              : null;
          }).filter(Boolean).join(" · ")}
        </span>
      </header>
      <table className="qc-table">
        <thead>
          <tr>
            <th scope="col">#</th>
            <th scope="col">{L(schema.step_label)}</th>
            {stepFields.map((f) => (
              <th key={f.id} scope="col">{L(f.label)}{"unit" in f && f.unit ? ` (${f.unit})` : ""}</th>
            ))}
            <th scope="col"><span className="sr-only">{t("qcore.actions")}</span></th>
          </tr>
        </thead>
        <tbody>
          {steps.map((s, i) => {
            const node = candidates.find((n) => n.id === s.node_id);
            const help = hint && s.node_id !== undefined
              ? hint({ sequence, step: { node_id: s.node_id, properties: s.properties } as QcStep, node,
                lang: i18n?.language ?? "fr" })
              : null;
            return (
              <tr key={i}>
                <td>{i + 1}</td>
                <td>
                  <select className="qc-input" aria-label={`${L(schema.step_label)} ${i + 1}`}
                    value={s.node_id ?? ""}
                    onChange={(e) => setSteps(steps.map((x, j) => j === i
                      ? { ...x, node_id: e.target.value ? Number(e.target.value) : undefined } : x))}>
                    <option value="">—</option>
                    {candidates.map((n) => <option key={n.id} value={n.id}>{n.name}</option>)}
                  </select>
                  {help && <div className="qc-muted qc-small">{help}</div>}
                </td>
                {stepFields.map((f) => (
                  <td key={f.id}>
                    <FieldInput field={f} compact label={`${L(f.label)} ${i + 1}`} value={s.properties[f.id]}
                      error={errors.rows[f.id]?.[String(i)]}
                      onChange={(v) => setSteps(steps.map((x, j) => j === i
                        ? { ...x, properties: { ...x.properties, [f.id]: v } } : x))} />
                  </td>
                ))}
                <td className="qc-row-actions">
                  <button type="button" aria-label={t("qcore.moveUp")} disabled={i === 0}
                    onClick={() => setSteps(moveItem(steps, i, i - 1))}>↑</button>
                  <button type="button" aria-label={t("qcore.moveDown")} disabled={i === steps.length - 1}
                    onClick={() => setSteps(moveItem(steps, i, i + 1))}>↓</button>
                  <button type="button" aria-label={t("qcore.remove")}
                    onClick={() => setSteps(steps.filter((_, j) => j !== i))}>✕</button>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
      {steps.length === 0 && <p className="qc-muted">{t("qcore.sequences.noSteps")}</p>}
      <div className="qc-form-actions">
        <button type="button" className="qc-btn qc-btn-light" disabled={candidates.length === 0}
          onClick={() => setSteps([...steps, { node_id: undefined, properties: {} }])}>
          + {L(schema.step_label)}
        </button>
        <button type="button" className="qc-btn" disabled={!dirty} onClick={() => void save()}>{t("qcore.save")}</button>
        {dirty && (
          <button type="button" className="qc-btn qc-btn-light" onClick={() => setSteps(JSON.parse(savedKey))}>
            {t("qcore.cancel")}
          </button>
        )}
      </div>
      <div aria-live="polite">
        {errors.other.map((m, i) => <p key={i} className="qc-err" role="alert">{m}</p>)}
        {dirty && <p className="qc-unsaved">{t("qcore.unsaved")}</p>}
      </div>
    </article>
  );
}

function AddSequence({ systemId }: { systemId: number }) {
  const { t } = useTranslation();
  const L = useLabel();
  const { project, manifest, mutate, select } = useProjectEnv();
  const [name, setName] = useState("");
  return (
    <form className="qc-inline-form" onSubmit={async (e) => {
      e.preventDefault();
      if (!name.trim()) return;
      const res = await mutate((r) => qcApi.createSequence(project.id, { system_id: systemId, name: name.trim() }, r));
      if (res.ok && res.value) {
        setName("");
        select({ kind: "sequence", id: res.value.id });
      }
    }}>
      <input className="qc-input" aria-label={t("qcore.name")} placeholder={t("qcore.name")} value={name}
        maxLength={200} onChange={(e) => setName(e.target.value)} />
      <button type="submit" className="qc-btn qc-btn-light" disabled={!name.trim()}>
        + {L(manifest.sequence?.label)}
      </button>
    </form>
  );
}

export default function SequencesView() {
  const { t } = useTranslation();
  const { project, manifest } = useProjectEnv();
  if (!manifest.sequence) return null;
  const systems = [...project.systems].sort((a, b) => a.position - b.position || a.id - b.id);
  if (systems.length === 0) return <p className="qc-muted">{t("qcore.synoptic.noSystem")}</p>;
  return (
    <div className="qc-view">
      {systems.map((s) => (
        <section key={s.id} className="qc-stack" aria-label={s.name}>
          <h3 className="qc-h3">{s.name}</h3>
          {project.sequences.filter((q) => q.system_id === s.id)
            .sort((a, b) => a.position - b.position || a.id - b.id)
            .map((q) => <SequenceEditor key={q.id} sequence={q} />)}
          <AddSequence systemId={s.id} />
        </section>
      ))}
    </div>
  );
}
