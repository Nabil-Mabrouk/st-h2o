// Outils de test de l'interface générique : manifeste de démonstration au
// vocabulaire neutre (comme tests/domain/qcore/demo_domain.py) et rendu d'un
// composant dans le contexte d'une étude. Importé par les tests seulement.
import { render } from "@testing-library/react";
import type { ReactNode } from "react";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";
import { FieldEnvContext, ProjectEnvContext, type ProjectEnv } from "./context";
import type { DomainManifest, ProjectDetail, Run } from "./types";

export const demoManifest: DomainManifest = {
  id: "demo",
  version: "1.0.0",
  name: { fr: "Démo", en: "Demo" },
  ui: {
    enabled_views: ["SYNOPTIC", "SEQUENCES", "TABLES", "LIBRARY", "RESULTS"],
    default_view: "SYNOPTIC",
    tables: [{ id: "loads", label: "Charges", node_types: ["MACHINE"], columns: ["power", "mode", "load"] }],
  },
  project_groups: [{ id: "general", label: "Général", fields: [
    { id: "factor", type: "number", label: "Facteur", min: 0 },
  ] }],
  system_types: [{ id: "AREA", label: "Zone", groups: [] }],
  node_types: [
    {
      id: "MACHINE", label: "Machine", icon: "box", color: "amber", in_system: true,
      groups: [
        { id: "main", label: "Principal", fields: [
          { id: "power", type: "quantity", label: "Puissance", unit: "kW", required: true, summary: true, min: 0 },
          { id: "mode", type: "select", label: "Mode", suggested: "AUTO",
            options: [{ value: "AUTO", label: "Auto" }, { value: "MANUAL", label: "Manuel" }] },
          { id: "load", type: "computed", label: "Charge", unit: "kW", function: "load",
            depends_on: ["power", "project.factor"], uses: [], summary: true },
        ] },
        { id: "parts", label: "Pièces", fields: [
          { id: "parts", type: "collection", label: "Pièces", fields: [
            { id: "material", type: "library_ref", label: "Matière", library_id: "materials" },
            { id: "qty", type: "number", label: "Quantité", min: 0 },
          ] },
        ] },
      ],
    },
    { id: "STORE", label: "Stock", icon: "box", color: "stone", in_system: false, groups: [] },
  ],
  edge_types: [{ id: "PIPE", label: "Conduite", color: "blue", source_types: ["MACHINE", "STORE"],
    target_types: ["MACHINE", "STORE"], groups: [{ id: "flow", label: "Débit", fields: [
      { id: "flow", type: "quantity", label: "Débit", unit: "L/h", min: 0 },
    ] }] }],
  sequence: { label: "Parcours", step_label: "Étape", step_node_types: ["MACHINE"], groups: [], step_groups: [] },
  libraries: [{ id: "materials", label: "Matières", kind: "simple", key_label: "Code", composition_groups: [],
    groups: [{ id: "p", label: "Propriétés", fields: [{ id: "density", type: "quantity", label: "Densité",
      unit: "kg/L" }] }] }],
};

export function demoProject(overrides: Partial<ProjectDetail> = {}): ProjectDetail {
  return {
    id: 1, domain_id: "demo", name: "Étude démo", description: null, revision: 7,
    created_at: "2026-11-01T10:00:00Z", updated_at: "2026-11-02T10:00:00Z",
    properties: { factor: 2 },
    systems: [{ id: 10, type: "AREA", name: "Zone A", position: 0, properties: {} }],
    nodes: [
      { id: 2, type: "MACHINE", name: "M1", system_id: 10, position: 0, properties: { power: 5 },
        computed: { load: { value: 10, unit: "kW", origin: "computed", missing: [], assumptions: [], diagnostics: [],
          inputs: { factor: 2 } } } },
      { id: 3, type: "MACHINE", name: "M2", system_id: 10, position: 1, properties: {},
        computed: { load: { value: null, unit: "kW", origin: "computed", missing: ["power"], assumptions: [],
          diagnostics: [], inputs: {} } } },
      { id: 4, type: "STORE", name: "S", system_id: null, position: 0, properties: {}, computed: {} },
    ],
    edges: [{ id: 20, type: "PIPE", source_id: 4, target_id: 2, properties: { flow: 12 } }],
    sequences: [],
    input_hash: "h1",
    last_run: null,
    ...overrides,
  };
}

export function demoRun(overrides: Partial<Run["result"]> = {}, run: Partial<Run> = {}): Run {
  return {
    id: 5, created_at: "2026-11-02T11:00:00Z", status: overrides.status ?? "ok", revision: 7, engine_version: "1.0",
    input_hash: "h1", duration_ms: 3, is_current: true, domain_id: "demo", inputs: {},
    result: { status: "ok", diagnostics: [], assumptions: [], checks: [], results: { total: 42 }, meta: {}, ...overrides },
    ...run,
  };
}

/** Rend `ui` dans le contexte d'une étude ; `mutate` exécute réellement l'écriture. */
export function renderInProject(ui: ReactNode, env: Partial<ProjectEnv> = {}) {
  const project = env.project ?? demoProject();
  const manifest = env.manifest ?? demoManifest;
  const value: ProjectEnv = {
    manifest,
    project,
    libraries: {},
    lastRun: null,
    selection: null,
    select: vi.fn(),
    mutate: async (write, opts) => {
      try {
        return { ok: true, value: await write(project.revision) };
      } catch (e) {
        if (opts?.rethrow) throw e;
        return { ok: false };
      }
    },
    reload: vi.fn(async () => {}),
    reloadLibraries: vi.fn(async () => {}),
    setLastRun: vi.fn(),
    ...env,
  };
  const utils = render(
    <MemoryRouter>
      <ProjectEnvContext.Provider value={value}>
        <FieldEnvContext.Provider value={{ domainId: manifest.id, manifest, libraries: value.libraries,
          nodes: project.nodes, lastRun: value.lastRun }}>
          {ui}
        </FieldEnvContext.Provider>
      </ProjectEnvContext.Provider>
    </MemoryRouter>,
  );
  return { ...utils, env: value };
}

/** Chemin d'une URL appelée (sans l'origine de VITE_API_URL). */
export function apiPath(url: string): string {
  return url.replace(/^https?:\/\/[^/]+/, "");
}

/** Réponse JSON pour un fetch simulé. */
export function jsonResponse(body: unknown, status = 200): Response {
  return new Response(body === undefined ? null : JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}
