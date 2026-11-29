// Accès typé à /api/qcore (qcore 7.2), construit sur apiFetch du châssis.
import { apiFetch } from "../../api";
import type {
  DomainManifest,
  DomainSummary,
  FieldErrorDetail,
  LibraryComponent,
  LibraryItem,
  ProjectDetail,
  ProjectSummary,
  Props,
  QcEdge,
  QcNode,
  QcSequence,
  QcStep,
  QcSystem,
  ReferenceDetail,
  Run,
  RunSummary,
} from "./types";

const Q = "/api/qcore";

/** Erreur HTTP de l'API, avec le `detail` renvoyé par le serveur. */
export class ApiError extends Error {
  status: number;
  detail: unknown;

  constructor(status: number, detail: unknown) {
    super(typeof detail === "string" ? detail : `HTTP ${status}`);
    this.status = status;
    this.detail = detail;
  }

  /** 409 de révision : l'étude a été modifiée ailleurs. */
  get isStale(): boolean {
    const d = this.detail as { expected?: unknown; current?: unknown } | null;
    return this.status === 409 && !!d && typeof d === "object" && "current" in d;
  }

  /** 409 de suppression : références à retirer d'abord. */
  get references(): ReferenceDetail[] {
    const d = this.detail as { references?: ReferenceDetail[] } | null;
    return this.status === 409 && d && Array.isArray(d.references) ? d.references : [];
  }

  /** 422 : erreurs par champ, au format de FastAPI. */
  get fieldErrors(): FieldErrorDetail[] {
    return this.status === 422 && Array.isArray(this.detail) ? (this.detail as FieldErrorDetail[]) : [];
  }

  get message(): string {
    const d = this.detail as { message?: string } | string | null;
    if (typeof d === "string") return d;
    if (d && typeof d === "object" && "message" in d && typeof d.message === "string") return d.message;
    const fe = this.fieldErrors;
    if (fe.length) return fe.map((e) => `${e.loc.join(".")} : ${e.msg}`).join(" ; ");
    return `HTTP ${this.status}`;
  }
}

async function call<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  if (init.body !== undefined) headers.set("Content-Type", "application/json");
  const res = await apiFetch(`${Q}${path}`, { ...init, headers });
  if (res.status === 204) return undefined as T;
  const text = await res.text();
  const data: unknown = text ? JSON.parse(text) : null;
  if (!res.ok) {
    const detail = data && typeof data === "object" && "detail" in data ? (data as { detail: unknown }).detail : data;
    throw new ApiError(res.status, detail);
  }
  return data as T;
}

function rev(expected?: number): string {
  return expected === undefined ? "" : `?expected_revision=${expected}`;
}

const json = (body: unknown) => JSON.stringify(body);

type WithRevision<T> = T & { revision: number };

export const qcApi = {
  // Domaines
  domains: () => call<DomainSummary[]>("/domains"),
  manifest: (domainId: string) => call<DomainManifest>(`/domains/${encodeURIComponent(domainId)}/manifest`),

  // Études
  projects: () => call<ProjectSummary[]>("/projects"),
  project: (pid: number) => call<ProjectDetail>(`/projects/${pid}`),
  createProject: (body: { domain_id: string; name: string; description?: string | null; properties?: Props }) =>
    call<ProjectDetail>("/projects", { method: "POST", body: json(body) }),
  updateProject: (pid: number, body: { name?: string; description?: string | null; properties?: Props }, r?: number) =>
    call<ProjectDetail>(`/projects/${pid}${rev(r)}`, { method: "PATCH", body: json(body) }),
  deleteProject: (pid: number, r?: number) => call<void>(`/projects/${pid}${rev(r)}`, { method: "DELETE" }),

  // Systèmes
  createSystem: (pid: number, body: { type: string; name: string; properties?: Props }, r?: number) =>
    call<WithRevision<QcSystem>>(`/projects/${pid}/systems${rev(r)}`, { method: "POST", body: json(body) }),
  updateSystem: (pid: number, sid: number, body: { name?: string; properties?: Props }, r?: number) =>
    call<WithRevision<QcSystem>>(`/projects/${pid}/systems/${sid}${rev(r)}`, { method: "PATCH", body: json(body) }),
  deleteSystem: (pid: number, sid: number, r?: number) =>
    call<void>(`/projects/${pid}/systems/${sid}${rev(r)}`, { method: "DELETE" }),
  reorder: (pid: number, sid: number, nodeIds: number[], r?: number) =>
    call<{ node_ids: number[]; revision: number }>(`/projects/${pid}/systems/${sid}/order${rev(r)}`, {
      method: "PUT",
      body: json({ node_ids: nodeIds }),
    }),

  // Nœuds
  createNode: (pid: number, body: { type: string; name: string; system_id: number | null; properties?: Props },
    r?: number) => call<WithRevision<QcNode>>(`/projects/${pid}/nodes${rev(r)}`, { method: "POST", body: json(body) }),
  updateNode: (pid: number, nid: number, body: { name?: string; system_id?: number | null; properties?: Props },
    r?: number) =>
    call<WithRevision<QcNode>>(`/projects/${pid}/nodes/${nid}${rev(r)}`, { method: "PATCH", body: json(body) }),
  updateNodes: (pid: number, items: { id: number; properties: Props }[], r?: number) =>
    call<WithRevision<QcNode>[]>(`/projects/${pid}/nodes${rev(r)}`, { method: "PATCH", body: json(items) }),
  deleteNode: (pid: number, nid: number, r?: number) =>
    call<void>(`/projects/${pid}/nodes/${nid}${rev(r)}`, { method: "DELETE" }),

  // Liaisons
  createEdge: (pid: number, body: { type: string; source_id: number; target_id: number; properties?: Props },
    r?: number) => call<WithRevision<QcEdge>>(`/projects/${pid}/edges${rev(r)}`, { method: "POST", body: json(body) }),
  updateEdge: (pid: number, eid: number, body: { properties: Props }, r?: number) =>
    call<WithRevision<QcEdge>>(`/projects/${pid}/edges/${eid}${rev(r)}`, { method: "PATCH", body: json(body) }),
  deleteEdge: (pid: number, eid: number, r?: number) =>
    call<void>(`/projects/${pid}/edges/${eid}${rev(r)}`, { method: "DELETE" }),

  // Séquences
  createSequence: (pid: number, body: { system_id: number; name: string; properties?: Props }, r?: number) =>
    call<WithRevision<QcSequence>>(`/projects/${pid}/sequences${rev(r)}`, { method: "POST", body: json(body) }),
  updateSequence: (pid: number, qid: number, body: { name?: string; properties?: Props }, r?: number) =>
    call<WithRevision<QcSequence>>(`/projects/${pid}/sequences/${qid}${rev(r)}`, {
      method: "PATCH",
      body: json(body),
    }),
  deleteSequence: (pid: number, qid: number, r?: number) =>
    call<void>(`/projects/${pid}/sequences/${qid}${rev(r)}`, { method: "DELETE" }),
  replaceSteps: (pid: number, qid: number, steps: Pick<QcStep, "node_id" | "properties">[], r?: number) =>
    call<{ steps: QcStep[]; revision: number }>(`/projects/${pid}/sequences/${qid}/steps${rev(r)}`, {
      method: "PUT",
      body: json({ steps }),
    }),

  // Runs
  run: (pid: number, r?: number) => call<Run>(`/projects/${pid}/runs${rev(r)}`, { method: "POST" }),
  runs: (pid: number) => call<RunSummary[]>(`/projects/${pid}/runs`),
  getRun: (pid: number, rid: number) => call<Run>(`/projects/${pid}/runs/${rid}`),

  // Bibliothèque
  items: (domainId: string, libraryId: string) =>
    call<LibraryItem[]>(`/domains/${encodeURIComponent(domainId)}/libraries/${encodeURIComponent(libraryId)}/items`),
  createItem: (domainId: string, libraryId: string, body: {
    key: string; name: string; properties?: Props; components?: LibraryComponent[]; source?: string | null;
    shared?: boolean;
  }) => call<LibraryItem>(`/domains/${encodeURIComponent(domainId)}/libraries/${encodeURIComponent(libraryId)}/items`,
    { method: "POST", body: json(body) }),
  updateItem: (iid: number, body: {
    key?: string; name?: string; properties?: Props; components?: LibraryComponent[]; source?: string | null;
  }) => call<LibraryItem>(`/library-items/${iid}`, { method: "PATCH", body: json(body) }),
  deleteItem: (iid: number) => call<void>(`/library-items/${iid}`, { method: "DELETE" }),
};
