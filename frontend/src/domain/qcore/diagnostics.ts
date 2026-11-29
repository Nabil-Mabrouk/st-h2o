// Messages des diagnostics de qcore (MISSING_REQUIRED_FIELD, MISSING_INPUT)
// rendus dans la langue courante, avec les libellés du manifeste et les noms
// des objets, lus dans les entrées figées du run. Les autres diagnostics
// gardent le message du moteur.
import { findField, resolveLabel } from "./labels";
import type { Diagnostic, DomainManifest, FieldGroup, Ref } from "./types";

interface Named { id: number; type?: string; name?: string; key?: string; library_id?: string }
interface FrozenInputs {
  project?: { name?: string };
  systems?: Named[];
  nodes?: Named[];
  edges?: Named[];
  sequences?: (Named & { steps?: { id: number; position: number }[] })[];
  library?: Named[];
}

type T = (key: string, vars?: Record<string, unknown>) => string;

function groupsOf(m: DomainManifest, ref: Ref, inputs: FrozenInputs, lang: string): { groups: FieldGroup[]; object: string } {
  const find = (list: Named[] | undefined) => list?.find((x) => x.id === ref.id);
  switch (ref.kind) {
    case "project":
      return { groups: m.project_groups, object: inputs.project?.name ?? "" };
    case "system": {
      const s = find(inputs.systems);
      return { groups: m.system_types.find((x) => x.id === s?.type)?.groups ?? [], object: s?.name ?? `#${ref.id}` };
    }
    case "node": {
      const n = find(inputs.nodes);
      return { groups: m.node_types.find((x) => x.id === n?.type)?.groups ?? [], object: n?.name ?? `#${ref.id}` };
    }
    case "edge": {
      const e = find(inputs.edges);
      const et = m.edge_types.find((x) => x.id === e?.type);
      return { groups: et?.groups ?? [], object: et ? resolveLabel(et.label, lang) : `#${ref.id}` };
    }
    case "sequence": {
      const q = find(inputs.sequences);
      return { groups: m.sequence?.groups ?? [], object: q?.name ?? `#${ref.id}` };
    }
    case "step": {
      const q = inputs.sequences?.find((s) => s.steps?.some((st) => st.id === ref.id));
      const st = q?.steps?.find((x) => x.id === ref.id);
      return { groups: m.sequence?.step_groups ?? [], object: q ? `${q.name} #${(st?.position ?? 0) + 1}` : `#${ref.id}` };
    }
    case "library_item": {
      const it = find(inputs.library);
      return { groups: m.libraries.find((l) => l.id === it?.library_id)?.groups ?? [], object: it?.key ?? `#${ref.id}` };
    }
  }
}

/** Message affichable d'un diagnostic. */
export function diagnosticMessage(d: Diagnostic, m: DomainManifest, inputs: unknown, t: T, lang: string): string {
  const ref = d.refs[0];
  if (!ref || (d.code !== "MISSING_REQUIRED_FIELD" && d.code !== "MISSING_INPUT")) return d.message;
  const { groups, object } = groupsOf(m, ref, (inputs ?? {}) as FrozenInputs, lang);
  const label = (groupList: FieldGroup[], id: string) => {
    if (id.startsWith("project.")) {
      const f = findField(m.project_groups, id.slice(8));
      return f ? `${resolveLabel(f.label, lang)} (${t("qcore.computed.ofProject")})` : id;
    }
    const f = findField(groupList, id);
    return f ? resolveLabel(f.label, lang) : id;
  };
  const field = label(groups, String(d.data.field ?? ref.field ?? ""));
  if (d.code === "MISSING_REQUIRED_FIELD") return t("qcore.diag.MISSING_REQUIRED_FIELD", { field, object });
  const missing = Array.isArray(d.data.missing) ? (d.data.missing as string[]) : [];
  return missing.length
    ? t("qcore.diag.MISSING_INPUT", { field, object, missing: missing.map((x) => label(groups, x)).join(", ") })
    : t("qcore.diag.MISSING_INPUT_NONE", { field, object });
}
