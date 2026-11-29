// Transcription TypeScript des schémas Python de qcore (qcore 4.2, 6.3, 6.5).
// Toute évolution de app/domain/qcore/{manifest,results,service}.py se
// reporte ici dans le même commit.

export type I18nLabel = string | { fr?: string; en?: string };

export interface Option {
  value: string;
  label: I18nLabel;
}

interface FieldBase {
  id: string;
  label: I18nLabel;
  help?: I18nLabel | null;
  required?: boolean;
  summary?: boolean;
  suggested?: unknown;
}

export interface QuantityField extends FieldBase {
  type: "quantity";
  unit: string;
  min?: number | null;
  max?: number | null;
}
export interface NumberField extends FieldBase {
  type: "number";
  min?: number | null;
  max?: number | null;
}
export interface StringField extends FieldBase {
  type: "string";
  max_length?: number;
}
export interface BooleanField extends FieldBase {
  type: "boolean";
}
export interface SelectField extends FieldBase {
  type: "select";
  options: Option[];
}
export interface LibraryRefField extends FieldBase {
  type: "library_ref";
  library_id: string;
}
export interface NodeRefField extends FieldBase {
  type: "node_ref";
  node_types: string[];
}
export interface CollectionField extends FieldBase {
  type: "collection";
  fields: FieldDefinition[];
  max_items?: number;
}
export interface ComputedField extends FieldBase {
  type: "computed";
  unit: string;
  function: string;
  depends_on?: string[];
  uses?: string[];
  overridable?: boolean;
  allow_ignore?: boolean;
  min?: number | null;
}

export type FieldDefinition =
  | QuantityField
  | NumberField
  | StringField
  | BooleanField
  | SelectField
  | LibraryRefField
  | NodeRefField
  | CollectionField
  | ComputedField;

export interface FieldGroup {
  id: string;
  label: I18nLabel;
  fields: FieldDefinition[];
}

export interface NodeType {
  id: string;
  label: I18nLabel;
  description?: I18nLabel | null;
  icon: string;
  color: string;
  in_system: boolean;
  groups: FieldGroup[];
}

export interface EdgeType {
  id: string;
  label: I18nLabel;
  color: string;
  source_types: string[];
  target_types: string[];
  max_out_per_source?: number | null;
  groups: FieldGroup[];
}

export interface SystemType {
  id: string;
  label: I18nLabel;
  groups: FieldGroup[];
}

export interface SequenceSchema {
  label: I18nLabel;
  step_label: I18nLabel;
  step_node_types: string[];
  groups: FieldGroup[];
  step_groups: FieldGroup[];
}

export interface LibraryDefinition {
  id: string;
  label: I18nLabel;
  kind: "simple" | "compound";
  component_library?: string | null;
  key_label: I18nLabel;
  groups: FieldGroup[];
  composition_groups: FieldGroup[];
}

export type ViewId = "SYNOPTIC" | "SEQUENCES" | "TABLES" | "LIBRARY" | "RESULTS" | "GRAPH";

export interface TableView {
  id: string;
  label: I18nLabel;
  node_types: string[];
  columns: string[];
}

export interface DomainManifest {
  id: string;
  version: string;
  name: I18nLabel;
  ui: { enabled_views: ViewId[]; default_view: ViewId; tables: TableView[] };
  project_groups: FieldGroup[];
  system_types: SystemType[];
  node_types: NodeType[];
  edge_types: EdgeType[];
  sequence: SequenceSchema | null;
  libraries: LibraryDefinition[];
}

export interface DomainSummary {
  id: string;
  version: string;
  name: I18nLabel;
}

export type Props = Record<string, unknown>;

// --- Résultats (qcore 6.3) ---------------------------------------------------
export type Severity = "info" | "warning" | "error";
export type RunStatus = "ok" | "warning" | "incomplete" | "inconsistent" | "no_solution" | "error";
export type RefKind = "project" | "system" | "node" | "edge" | "sequence" | "step" | "library_item";

export interface Ref {
  kind: RefKind;
  id: number;
  field?: string | null;
}

export interface Diagnostic {
  code: string;
  severity: Severity;
  message: string;
  refs: Ref[];
  data: Record<string, unknown>;
  blocks?: string | null;
}

export interface Check {
  name: string;
  value: number;
  tolerance: number;
  passed: boolean;
  refs: Ref[];
}

export interface RunResult {
  status: RunStatus;
  diagnostics: Diagnostic[];
  assumptions: Diagnostic[];
  checks: Check[];
  results: Record<string, unknown> | null;
  meta: Record<string, unknown>;
}

export interface ResolvedValue {
  value: number | null;
  unit: string;
  origin: "computed" | "entered" | "ignored";
  missing: string[];
  assumptions: string[];
  diagnostics: Diagnostic[];
  inputs: Record<string, unknown>;
}

// --- Objets de l'étude (réponses de l'API) ----------------------------------
export interface RunSummary {
  id: number;
  created_at: string;
  status: RunStatus;
  revision: number;
  engine_version: string;
  input_hash: string;
  duration_ms: number;
  is_current: boolean | null;
}

export interface Run extends RunSummary {
  domain_id: string;
  result: RunResult;
  inputs: Record<string, unknown>;
}

export interface ProjectSummary {
  id: number;
  domain_id: string;
  name: string;
  description: string | null;
  revision: number;
  created_at: string;
  updated_at: string;
  last_run: RunSummary | null;
}

export interface QcSystem {
  id: number;
  type: string;
  name: string;
  position: number;
  properties: Props;
}

export interface QcNode {
  id: number;
  type: string;
  name: string;
  system_id: number | null;
  position: number;
  properties: Props;
  computed: Record<string, ResolvedValue>;
}

export interface QcEdge {
  id: number;
  type: string;
  source_id: number;
  target_id: number;
  properties: Props;
}

export interface QcStep {
  id?: number;
  position?: number;
  node_id: number;
  properties: Props;
}

export interface QcSequence {
  id: number;
  system_id: number;
  name: string;
  position: number;
  properties: Props;
  steps: QcStep[];
}

export interface ProjectDetail extends Omit<ProjectSummary, "last_run"> {
  properties: Props;
  systems: QcSystem[];
  nodes: QcNode[];
  edges: QcEdge[];
  sequences: QcSequence[];
  input_hash: string;
  last_run: RunSummary | null;
}

export interface LibraryComponent {
  child_id: number;
  coefficient: number;
  properties: Props;
}

export interface LibraryItem {
  id: number;
  domain_id: string;
  library_id: string;
  key: string;
  name: string;
  shared: boolean;
  properties: Props;
  source: string | null;
  components: LibraryComponent[];
}

// --- Erreurs (qcore 6.5) -----------------------------------------------------
export interface FieldErrorDetail {
  loc: (string | number)[];
  msg: string;
  type?: string;
}

export interface ReferenceDetail {
  kind: string;
  id: number;
  [key: string]: unknown;
}
