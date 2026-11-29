// Vue SYNOPTIC (qcore 7.4) : une colonne par système, nœuds rangés par
// position, bandeau des nœuds hors système, panneau des liaisons, tracé SVG.
import { useState, type DragEvent, type KeyboardEvent } from "react";
import { useTranslation } from "react-i18next";
import { qcApi } from "../api";
import { useProjectEnv } from "../context";
import { moveItem } from "../fields/CollectionEditor";
import { colorOf, formatNumber, nodeType, useLabel } from "../labels";
import { nodeCard, type NodeCardProps } from "../registry";
import type { DomainManifest, FieldDefinition, QcEdge, QcNode } from "../types";

/** Valeur affichable d'un champ `summary` d'une carte ou d'une liaison. */
export function summaryText(f: FieldDefinition, n: { properties: Record<string, unknown>; computed?: QcNode["computed"] },
  L: (l: FieldDefinition["label"]) => string, lang: string): string | null {
  if (f.type === "computed") {
    const r = n.computed?.[f.id];
    return r && r.value !== null ? `${formatNumber(r.value, lang)} ${r.unit}` : null;
  }
  const v = n.properties[f.id];
  if (v === undefined || v === null) return null;
  if (typeof v === "number") return `${formatNumber(v, lang)}${"unit" in f && f.unit ? ` ${f.unit}` : ""}`;
  if (f.type === "select") return L(f.options.find((o) => o.value === v)?.label ?? String(v));
  if (typeof v === "boolean") return v ? "✓" : "✗";
  return typeof v === "string" ? v : null;
}

export function GenericNodeCard({ node, manifest }: NodeCardProps) {
  const L = useLabel();
  const { i18n } = useTranslation();
  const nt = nodeType(manifest, node.type);
  const summary = (nt?.groups ?? []).flatMap((g) => g.fields).filter((f) => f.summary);
  return (
    <div className="qc-card-body">
      <div className="qc-card-title">
        <span className="qc-type-dot" style={{ background: colorOf(nt?.color) }} aria-hidden="true" />
        <strong>{node.name}</strong>
      </div>
      <div className="qc-muted qc-small">{L(nt?.label) || node.type}</div>
      {summary.length > 0 && (
        <dl className="qc-card-summary">
          {summary.map((f) => {
            const txt = summaryText(f, node, L, i18n?.language ?? "fr");
            return txt === null ? null : (
              <div key={f.id}>
                <dt>{L(f.label)}</dt>
                <dd>{txt}</dd>
              </div>
            );
          })}
        </dl>
      )}
    </div>
  );
}

function NodeCard({ node, manifest, selected, onSelect, onMove, draggable, onDragStart, onDrop }: {
  node: QcNode; manifest: DomainManifest; selected: boolean; onSelect: () => void;
  onMove?: (delta: -1 | 1) => void; draggable?: boolean;
  onDragStart?: (e: DragEvent) => void; onDrop?: (e: DragEvent) => void;
}) {
  const { t } = useTranslation();
  const Card = nodeCard(manifest.id, node.type) ?? GenericNodeCard;
  const nt = nodeType(manifest, node.type);
  const onKey = (e: KeyboardEvent) => {
    if (!onMove) return;
    if (e.key === "ArrowUp") { e.preventDefault(); onMove(-1); }
    if (e.key === "ArrowDown") { e.preventDefault(); onMove(1); }
  };
  return (
    <li
      className={`qc-card${selected ? " qc-card-selected" : ""}`}
      style={{ borderLeftColor: colorOf(nt?.color) }}
      draggable={draggable}
      onDragStart={onDragStart}
      onDragOver={onDrop ? (e) => e.preventDefault() : undefined}
      onDrop={onDrop}
    >
      <button type="button" className="qc-card-button" aria-pressed={selected} onClick={onSelect} onKeyDown={onKey}
        aria-keyshortcuts={onMove ? "ArrowUp ArrowDown" : undefined}>
        <Card node={node} manifest={manifest} selected={selected} />
      </button>
      {onMove && (
        <span className="qc-row-actions">
          <button type="button" aria-label={t("qcore.moveUp")} onClick={() => onMove(-1)}>↑</button>
          <button type="button" aria-label={t("qcore.moveDown")} onClick={() => onMove(1)}>↓</button>
        </span>
      )}
    </li>
  );
}

function AddNode({ types, systemId }: { types: DomainManifest["node_types"]; systemId: number | null }) {
  const { t } = useTranslation();
  const L = useLabel();
  const { project, mutate, select } = useProjectEnv();
  const [type, setType] = useState(types[0]?.id ?? "");
  const [name, setName] = useState("");
  if (types.length === 0) return null;
  return (
    <form className="qc-inline-form" onSubmit={async (e) => {
      e.preventDefault();
      if (!name.trim()) return;
      const res = await mutate((r) => qcApi.createNode(project.id, { type, name: name.trim(), system_id: systemId }, r));
      if (res.ok && res.value) {
        setName("");
        select({ kind: "node", id: res.value.id });
      }
    }}>
      <select className="qc-input" aria-label={t("qcore.node.type")} value={type} onChange={(e) => setType(e.target.value)}>
        {types.map((nt) => <option key={nt.id} value={nt.id}>{L(nt.label)}</option>)}
      </select>
      <input className="qc-input" aria-label={t("qcore.name")} placeholder={t("qcore.name")} value={name}
        maxLength={200} onChange={(e) => setName(e.target.value)} />
      <button type="submit" className="qc-btn qc-btn-light" disabled={!name.trim()}>+ {t("qcore.add")}</button>
    </form>
  );
}

function SystemColumn({ systemId }: { systemId: number }) {
  const { t } = useTranslation();
  const L = useLabel();
  const { project, manifest, mutate, select, selection } = useProjectEnv();
  const [dragged, setDragged] = useState<number | null>(null);
  const system = project.systems.find((s) => s.id === systemId)!;
  const st = manifest.system_types.find((x) => x.id === system.type);
  const nodes = project.nodes.filter((n) => n.system_id === systemId).sort((a, b) => a.position - b.position);
  const ids = nodes.map((n) => n.id);
  const reorder = (next: number[]) => {
    if (next.join() !== ids.join()) void mutate((r) => qcApi.reorder(project.id, systemId, next, r));
  };
  return (
    <section className="qc-column" aria-label={`${L(st?.label)} ${system.name}`}>
      <header className="qc-column-head">
        <button type="button" className="qc-link qc-strong" onClick={() => select({ kind: "system", id: systemId })}>
          {system.name}
        </button>
        <span className="qc-muted qc-small">{L(st?.label)}</span>
      </header>
      <ol className="qc-cards">
        {nodes.map((n, i) => (
          <NodeCard key={n.id} node={n} manifest={manifest}
            selected={selection?.kind === "node" && selection.id === n.id}
            onSelect={() => select({ kind: "node", id: n.id })}
            onMove={(d) => reorder(moveItem(ids, i, i + d))}
            draggable
            onDragStart={() => setDragged(n.id)}
            onDrop={(e) => {
              e.preventDefault();
              if (dragged !== null) reorder(moveItem(ids, ids.indexOf(dragged), i));
              setDragged(null);
            }} />
        ))}
      </ol>
      {nodes.length === 0 && <p className="qc-muted">{t("qcore.synoptic.emptySystem")}</p>}
      <AddNode types={manifest.node_types.filter((nt) => nt.in_system)} systemId={systemId} />
    </section>
  );
}

function AddSystem() {
  const { t } = useTranslation();
  const L = useLabel();
  const { project, manifest, mutate } = useProjectEnv();
  const [type, setType] = useState(manifest.system_types[0]?.id ?? "");
  const [name, setName] = useState("");
  if (manifest.system_types.length === 0) return null;
  return (
    <form className="qc-inline-form" onSubmit={async (e) => {
      e.preventDefault();
      if (!name.trim()) return;
      if ((await mutate((r) => qcApi.createSystem(project.id, { type, name: name.trim() }, r))).ok) setName("");
    }}>
      {manifest.system_types.length > 1 && (
        <select className="qc-input" aria-label={t("qcore.system.type")} value={type} onChange={(e) => setType(e.target.value)}>
          {manifest.system_types.map((s) => <option key={s.id} value={s.id}>{L(s.label)}</option>)}
        </select>
      )}
      <input className="qc-input" aria-label={t("qcore.system.newName")} placeholder={t("qcore.system.newName")}
        value={name} maxLength={200} onChange={(e) => setName(e.target.value)} />
      <button type="submit" className="qc-btn qc-btn-light" disabled={!name.trim()}>
        + {L(manifest.system_types.find((s) => s.id === type)?.label)}
      </button>
    </form>
  );
}

export function EdgesPanel() {
  const { t, i18n } = useTranslation();
  const L = useLabel();
  const { project, manifest, mutate, select, selection } = useProjectEnv();
  const [type, setType] = useState(manifest.edge_types[0]?.id ?? "");
  const [source, setSource] = useState("");
  const [target, setTarget] = useState("");
  const et = manifest.edge_types.find((x) => x.id === type);
  const byId = new Map(project.nodes.map((n) => [n.id, n]));
  const sources = project.nodes.filter((n) => et?.source_types.includes(n.type));
  const targets = project.nodes.filter((n) => et?.target_types.includes(n.type) && String(n.id) !== source);
  const label = (e: QcEdge) => {
    const t_ = manifest.edge_types.find((x) => x.id === e.type);
    return (t_?.groups ?? []).flatMap((g) => g.fields)
      .map((f) => summaryText(f, e, L, i18n?.language ?? "fr")).filter(Boolean).join(" · ");
  };
  if (manifest.edge_types.length === 0) return null;
  return (
    <section className="qc-panel" aria-labelledby="qc-edges-title">
      <h3 id="qc-edges-title" className="qc-h3">{t("qcore.edges.title")}</h3>
      {project.edges.length === 0 ? <p className="qc-muted">{t("qcore.edges.empty")}</p> : (
        <table className="qc-table">
          <thead>
            <tr>
              <th scope="col">{t("qcore.edges.source")}</th>
              <th scope="col">{t("qcore.edges.target")}</th>
              <th scope="col">{t("qcore.edges.type")}</th>
              <th scope="col">{t("qcore.edges.fields")}</th>
            </tr>
          </thead>
          <tbody>
            {project.edges.map((e) => {
              const t_ = manifest.edge_types.find((x) => x.id === e.type);
              const sel = selection?.kind === "edge" && selection.id === e.id;
              return (
                <tr key={e.id} className={sel ? "qc-row-selected" : undefined}>
                  <td>{byId.get(e.source_id)?.name ?? `#${e.source_id}`}</td>
                  <td>{byId.get(e.target_id)?.name ?? `#${e.target_id}`}</td>
                  <td>
                    <button type="button" className="qc-link" onClick={() => select({ kind: "edge", id: e.id })}>
                      <span className="qc-type-dot" style={{ background: colorOf(t_?.color) }} aria-hidden="true" />
                      {L(t_?.label) || e.type}
                    </button>
                  </td>
                  <td>{label(e)}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}
      <form className="qc-inline-form" onSubmit={async (e) => {
        e.preventDefault();
        if (!source || !target) return;
        const res = await mutate((r) => qcApi.createEdge(project.id,
          { type, source_id: Number(source), target_id: Number(target) }, r));
        if (res.ok && res.value) {
          setSource("");
          setTarget("");
          select({ kind: "edge", id: res.value.id });
        }
      }}>
        <select className="qc-input" aria-label={t("qcore.edges.type")} value={type}
          onChange={(e) => { setType(e.target.value); setSource(""); setTarget(""); }}>
          {manifest.edge_types.map((x) => <option key={x.id} value={x.id}>{L(x.label)}</option>)}
        </select>
        <select className="qc-input" aria-label={t("qcore.edges.source")} value={source}
          onChange={(e) => setSource(e.target.value)}>
          <option value="">{t("qcore.edges.source")}…</option>
          {sources.map((n) => <option key={n.id} value={n.id}>{n.name}</option>)}
        </select>
        <span aria-hidden="true">→</span>
        <select className="qc-input" aria-label={t("qcore.edges.target")} value={target}
          onChange={(e) => setTarget(e.target.value)}>
          <option value="">{t("qcore.edges.target")}…</option>
          {targets.map((n) => <option key={n.id} value={n.id}>{n.name}</option>)}
        </select>
        <button type="submit" className="qc-btn qc-btn-light" disabled={!source || !target}>+ {t("qcore.add")}</button>
      </form>
    </section>
  );
}

/** Tracé SVG des liaisons, en lecture seule. */
export function EdgeSketch() {
  const { t } = useTranslation();
  const { project, manifest } = useProjectEnv();
  const W = 150, H = 34, GX = 60, GY = 16;
  const pos = new Map<number, { x: number; y: number }>();
  const outside = project.nodes.filter((n) => n.system_id === null);
  outside.forEach((n, i) => pos.set(n.id, { x: i * (W + GX / 2), y: 0 }));
  const systems = [...project.systems].sort((a, b) => a.position - b.position || a.id - b.id);
  systems.forEach((s, c) => {
    project.nodes.filter((n) => n.system_id === s.id).sort((a, b) => a.position - b.position)
      .forEach((n, i) => pos.set(n.id, { x: c * (W + GX), y: (outside.length ? H + 2 * GY : 0) + i * (H + GY) }));
  });
  if (pos.size === 0) return null;
  const width = Math.max(...[...pos.values()].map((p) => p.x)) + W + 10;
  const height = Math.max(...[...pos.values()].map((p) => p.y)) + H + 10;
  return (
    <figure className="qc-panel">
      <figcaption className="qc-h3">{t("qcore.edges.sketch")}</figcaption>
      <div className="qc-sketch">
        <svg width={width} height={height} role="img" aria-label={t("qcore.edges.sketch")}>
          <defs>
            <marker id="qc-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
              <path d="M0,0 L10,5 L0,10 z" fill="currentColor" />
            </marker>
          </defs>
          {project.edges.map((e) => {
            const a = pos.get(e.source_id), b = pos.get(e.target_id);
            if (!a || !b) return null;
            const et = manifest.edge_types.find((x) => x.id === e.type);
            const x1 = a.x + W / 2, y1 = a.y + H / 2, x2 = b.x + W / 2, y2 = b.y + H / 2;
            const bend = x1 === x2 ? 40 : 0;
            return (
              <path key={e.id} d={`M${x1},${y1} C${x1 + bend},${y1} ${x2 + bend},${y2} ${x2},${y2}`}
                fill="none" stroke={colorOf(et?.color)} strokeWidth={1.6} style={{ color: colorOf(et?.color) }}
                markerEnd="url(#qc-arrow)" opacity={0.85} />
            );
          })}
          {project.nodes.map((n) => {
            const p = pos.get(n.id);
            if (!p) return null;
            const nt = nodeType(manifest, n.type);
            return (
              <g key={n.id} transform={`translate(${p.x},${p.y})`}>
                <rect width={W} height={H} rx={6} className="qc-sketch-node" stroke={colorOf(nt?.color)} />
                <text x={W / 2} y={H / 2 + 4} textAnchor="middle" className="qc-sketch-text">
                  {n.name.length > 20 ? `${n.name.slice(0, 19)}…` : n.name}
                </text>
              </g>
            );
          })}
        </svg>
      </div>
    </figure>
  );
}

export default function SynopticView() {
  const { t } = useTranslation();
  const L = useLabel();
  const { project, manifest, select, selection } = useProjectEnv();
  const outside = project.nodes.filter((n) => n.system_id === null);
  const systems = [...project.systems].sort((a, b) => a.position - b.position || a.id - b.id);
  return (
    <div className="qc-view">
      <section className="qc-band" aria-label={t("qcore.synoptic.outside")}>
        <h3 className="qc-h3">{t("qcore.synoptic.outside")}</h3>
        <ul className="qc-cards qc-cards-row">
          {outside.map((n) => (
            <NodeCard key={n.id} node={n} manifest={manifest}
              selected={selection?.kind === "node" && selection.id === n.id}
              onSelect={() => select({ kind: "node", id: n.id })} />
          ))}
        </ul>
        <AddNode types={manifest.node_types.filter((nt) => !nt.in_system)} systemId={null} />
      </section>
      {manifest.sequence && (
        <p className="qc-note">{t("qcore.synoptic.orderHint", { sequences: L(manifest.sequence.label) })}</p>
      )}
      <div className="qc-columns">
        {systems.map((s) => <SystemColumn key={s.id} systemId={s.id} />)}
      </div>
      {systems.length === 0 && <p className="qc-muted">{t("qcore.synoptic.noSystem")}</p>}
      <AddSystem />
      <EdgesPanel />
      <EdgeSketch />
    </div>
  );
}
