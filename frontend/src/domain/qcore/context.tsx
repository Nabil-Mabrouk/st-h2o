// Contextes partagés par les formulaires et les vues de qcore.
import { createContext, useContext } from "react";
import type { DomainManifest, LibraryItem, ProjectDetail, QcNode, Ref, Run } from "./types";

/** Ce dont un champ a besoin pour se rendre : bibliothèques et nœuds de l'étude. */
export interface FieldEnv {
  domainId: string;
  manifest: DomainManifest | null;
  libraries: Record<string, LibraryItem[]>;
  nodes: QcNode[];
  lastRun?: Run | null;
}

export const FieldEnvContext = createContext<FieldEnv>({
  domainId: "",
  manifest: null,
  libraries: {},
  nodes: [],
});

export const useFieldEnv = () => useContext(FieldEnvContext);

export type Selection = Ref | null;

export interface Mutation<T> {
  ok: boolean;
  value?: T;
}

/** État d'une étude ouverte (ProjectPage). */
export interface ProjectEnv {
  manifest: DomainManifest;
  project: ProjectDetail;
  libraries: Record<string, LibraryItem[]>;
  lastRun: Run | null;
  selection: Selection;
  select: (ref: Selection) => void;
  /**
   * Exécute une écriture avec la révision courante, puis recharge l'étude.
   * `ok` est faux si l'écriture a échoué ; le message est alors affiché par
   * la page. Avec `rethrow`, l'erreur est aussi relancée, pour qu'un
   * formulaire garde son brouillon et place les 422 sur les champs.
   */
  mutate: <T>(write: (revision: number) => Promise<T>, opts?: { rethrow?: boolean }) => Promise<Mutation<T>>;
  reload: () => Promise<void>;
  reloadLibraries: () => Promise<void>;
  setLastRun: (run: Run) => void;
}

export const ProjectEnvContext = createContext<ProjectEnv | null>(null);

export function useProjectEnv(): ProjectEnv {
  const ctx = useContext(ProjectEnvContext);
  if (!ctx) throw new Error("useProjectEnv doit être utilisé dans ProjectPage");
  return ctx;
}
