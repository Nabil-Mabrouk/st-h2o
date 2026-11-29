// Registre de composants de domaine (qcore 7.5). Sans enregistrement, le
// rendu générique s'applique.
import type { ComponentType } from "react";
import type { CollectionField, DomainManifest, ProjectDetail, QcNode, QcSequence, QcStep, Run, RunResult } from "./types";

export interface ResultsProps {
  result: RunResult;
  manifest: DomainManifest;
  project?: ProjectDetail;
  run?: Run;
}

export interface FieldWidgetProps {
  field: CollectionField;
  value: unknown;
  onChange: (value: unknown) => void;
  domainId: string;
  node?: QcNode;
  errors?: Record<string, string>;
}

export interface NodeCardProps {
  node: QcNode;
  manifest: DomainManifest;
  selected?: boolean;
}

type Slot = "results";

const domainComponents = new Map<string, ComponentType<ResultsProps>>();
const fieldWidgets = new Map<string, ComponentType<FieldWidgetProps>>();
const nodeCards = new Map<string, ComponentType<NodeCardProps>>();

export function registerDomainComponent(domainId: string, slot: Slot, component: ComponentType<ResultsProps>) {
  domainComponents.set(`${domainId}:${slot}`, component);
}

export function registerFieldWidget(domainId: string, key: string, component: ComponentType<FieldWidgetProps>) {
  fieldWidgets.set(`${domainId}:${key}`, component);
}

export function registerNodeCard(domainId: string, nodeType: string, component: ComponentType<NodeCardProps>) {
  nodeCards.set(`${domainId}:${nodeType}`, component);
}

export function domainComponent(domainId: string, slot: Slot): ComponentType<ResultsProps> | undefined {
  return domainComponents.get(`${domainId}:${slot}`);
}

/** Widget enregistré pour `<TYPE>.<champ>`. */
export function fieldWidget(domainId: string, key: string): ComponentType<FieldWidgetProps> | undefined {
  return fieldWidgets.get(`${domainId}:${key}`);
}

export function nodeCard(domainId: string, nodeType: string): ComponentType<NodeCardProps> | undefined {
  return nodeCards.get(`${domainId}:${nodeType}`);
}

/** Aide affichée sous une étape de séquence (texte court, ou null). */
export type StepHint = (args: { sequence: QcSequence; step: QcStep; node: QcNode | undefined; lang: string })
  => string | null;

const stepHints = new Map<string, StepHint>();

export function registerStepHint(domainId: string, hint: StepHint) {
  stepHints.set(domainId, hint);
}

export function stepHint(domainId: string): StepHint | undefined {
  return stepHints.get(domainId);
}
