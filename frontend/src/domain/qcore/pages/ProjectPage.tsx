// Page d'une étude (qcore 7.1) : onglets selon ui.enabled_views, inspecteur
// latéral, gestion des conflits de révision et des suppressions refusées.
import { useCallback, useEffect, useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useParams } from "react-router-dom";
import { ApiError, qcApi } from "../api";
import { FieldEnvContext, ProjectEnvContext, type Mutation, type ProjectEnv, type Selection } from "../context";
import InspectorPanel from "../Inspectors";
import { useLabel } from "../labels";
import type { DomainManifest, LibraryItem, ProjectDetail, ReferenceDetail, Run, ViewId } from "../types";
import LibraryView from "../views/LibraryView";
import ResultsView from "../views/ResultsView";
import SequencesView from "../views/SequencesView";
import SynopticView from "../views/SynopticView";
import TablesView from "../views/TablesView";
import "../qcore.css";

type Load = "loading" | "ready" | "notFound" | "error";

export default function ProjectPage() {
  const { t } = useTranslation();
  const L = useLabel();
  const pid = Number(useParams().projectId);
  const [state, setState] = useState<Load>("loading");
  const [project, setProject] = useState<ProjectDetail | null>(null);
  const [manifest, setManifest] = useState<DomainManifest | null>(null);
  const [libraries, setLibraries] = useState<Record<string, LibraryItem[]>>({});
  const [lastRun, setLastRun] = useState<Run | null>(null);
  const [selection, setSelection] = useState<Selection>(null);
  const [view, setView] = useState<ViewId | null>(null);
  const [stale, setStale] = useState(false);
  const [notice, setNotice] = useState<{ message: string; references?: ReferenceDetail[] } | null>(null);

  const reload = useCallback(async () => {
    const p = await qcApi.project(pid);
    setProject(p);
    setStale(false);
  }, [pid]);

  const reloadLibraries = useCallback(async () => {
    if (!manifest) return;
    const all = await Promise.all(manifest.libraries.map((l) => qcApi.items(manifest.id, l.id)));
    setLibraries(Object.fromEntries(manifest.libraries.map((l, i) => [l.id, all[i]])));
  }, [manifest]);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const p = await qcApi.project(pid);
        const m = await qcApi.manifest(p.domain_id);
        const libs = await Promise.all(m.libraries.map((l) => qcApi.items(m.id, l.id)));
        const run = p.last_run ? await qcApi.getRun(pid, p.last_run.id).catch(() => null) : null;
        if (cancelled) return;
        setProject(p);
        setManifest(m);
        setLibraries(Object.fromEntries(m.libraries.map((l, i) => [l.id, libs[i]])));
        setLastRun(run);
        setView(m.ui.default_view);
        setState("ready");
      } catch (e) {
        if (!cancelled) setState(e instanceof ApiError && e.status === 404 ? "notFound" : "error");
      }
    })();
    return () => { cancelled = true; };
  }, [pid]);

  const mutate = useCallback(async <T,>(write: (revision: number) => Promise<T>, opts?: { rethrow?: boolean })
    : Promise<Mutation<T>> => {
    if (!project) return { ok: false };
    try {
      const value = await write(project.revision);
      setNotice(null);
      await reload();
      return { ok: true, value };
    } catch (e) {
      if (e instanceof ApiError && e.isStale) setStale(true);
      else if (e instanceof ApiError && e.references.length) {
        setNotice({ message: t("qcore.referencedDelete"), references: e.references });
      } else if (!(e instanceof ApiError && e.status === 422 && opts?.rethrow)) {
        setNotice({ message: e instanceof ApiError ? e.message : t("qcore.networkError") });
      }
      if (opts?.rethrow) throw e;
      return { ok: false };
    }
  }, [project, reload, t]);

  const env = useMemo<ProjectEnv | null>(() => project && manifest ? {
    manifest, project, libraries, lastRun, selection, select: setSelection, mutate, reload, reloadLibraries,
    setLastRun,
  } : null, [manifest, project, libraries, lastRun, selection, mutate, reload, reloadLibraries]);

  if (state === "loading") return <p className="qc-page qc-muted">{t("qcore.loading")}</p>;
  if (state === "notFound") {
    return (
      <div className="qc-page">
        <p>{t("qcore.project.notFound")}</p>
        <Link to="/etudes">← {t("qcore.projects.title")}</Link>
      </div>
    );
  }
  if (state === "error" || !env || !project || !manifest) {
    return <p className="qc-page qc-err" role="alert">{t("qcore.networkError")}</p>;
  }

  const views = manifest.ui.enabled_views.filter((v) => v !== "GRAPH");
  const refName = (r: ReferenceDetail) => {
    const n = r.kind === "node" ? project.nodes.find((x) => x.id === r.id)?.name : undefined;
    return `${t(`qcore.kind.${r.kind}`, { defaultValue: r.kind })} ${n ?? `#${r.id}`}`;
  };

  return (
    <ProjectEnvContext.Provider value={env}>
      <FieldEnvContext.Provider value={{ domainId: manifest.id, manifest, libraries, nodes: project.nodes, lastRun }}>
        <div className="qc-page qc">
          <nav className="qc-breadcrumb" aria-label={t("qcore.breadcrumb")}>
            <Link to="/etudes">{t("qcore.projects.title")}</Link> / <span>{project.name}</span>
          </nav>
          <header className="qc-page-head">
            <h1 className="qc-h1">{project.name}</h1>
            <span className="qc-muted">{L(manifest.name)} · {t("qcore.revision", { revision: project.revision })}</span>
          </header>
          <div aria-live="assertive">
            {stale && (
              <div className="qc-stale" role="alert">
                {t("qcore.staleRevision")}{" "}
                <button type="button" className="qc-btn qc-btn-light" onClick={() => void reload()}>
                  {t("qcore.reload")}
                </button>
              </div>
            )}
            {notice && (
              <div className="qc-notice" role="alert">
                <p>{notice.message}</p>
                {notice.references && (
                  <ul>
                    {notice.references.map((r, i) => <li key={i}>{refName(r)}</li>)}
                  </ul>
                )}
                <button type="button" className="qc-link" onClick={() => setNotice(null)}>{t("qcore.close")}</button>
              </div>
            )}
          </div>
          <div role="tablist" className="qc-tablist qc-views" aria-label={t("qcore.views")}>
            {views.map((v) => (
              <button key={v} type="button" role="tab" aria-selected={v === view}
                className={v === view ? "qc-tab qc-tab-active" : "qc-tab"} onClick={() => setView(v)}>
                {t(`qcore.view.${v}`)}
              </button>
            ))}
          </div>
          <div className="qc-layout">
            <div className="qc-main" role="tabpanel">
              {view === "SYNOPTIC" && <SynopticView />}
              {view === "SEQUENCES" && <SequencesView />}
              {view === "TABLES" && <TablesView />}
              {view === "LIBRARY" && <LibraryView manifest={manifest} onChanged={() => {
                void reloadLibraries();
                void reload();
              }} />}
              {view === "RESULTS" && <ResultsView />}
            </div>
            <InspectorPanel />
          </div>
        </div>
      </FieldEnvContext.Provider>
    </ProjectEnvContext.Provider>
  );
}
