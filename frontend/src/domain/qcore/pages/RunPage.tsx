// Run archivé (qcore 7.1) : résultat, entrées figées, hypothèses.
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useParams } from "react-router-dom";
import { ApiError, qcApi } from "../api";
import RunDisplay, { JsonBlock } from "../RunDisplay";
import type { DomainManifest, Run } from "../types";
import "../qcore.css";

export default function RunPage() {
  const { t } = useTranslation();
  const params = useParams();
  const pid = Number(params.projectId);
  const rid = Number(params.runId);
  const [run, setRun] = useState<Run | null>(null);
  const [manifest, setManifest] = useState<DomainManifest | null>(null);
  const [state, setState] = useState<"loading" | "ready" | "notFound" | "error">("loading");

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const r = await qcApi.getRun(pid, rid);
        const m = await qcApi.manifest(r.domain_id);
        if (cancelled) return;
        setRun(r);
        setManifest(m);
        setState("ready");
      } catch (e) {
        if (!cancelled) setState(e instanceof ApiError && e.status === 404 ? "notFound" : "error");
      }
    })();
    return () => { cancelled = true; };
  }, [pid, rid]);

  const back = <Link to={`/etudes/${pid}`}>← {t("qcore.run.backToProject")}</Link>;
  if (state === "loading") return <p className="qc-page qc-muted">{t("qcore.loading")}</p>;
  if (state === "notFound") return <div className="qc-page"><p>{t("qcore.run.notFound")}</p>{back}</div>;
  if (state === "error" || !run || !manifest) {
    return <div className="qc-page"><p className="qc-err" role="alert">{t("qcore.networkError")}</p>{back}</div>;
  }
  return (
    <div className="qc-page qc">
      <nav className="qc-breadcrumb" aria-label={t("qcore.breadcrumb")}>{back}</nav>
      <h1 className="qc-h1">{t("qcore.run.title", { id: run.id })}</h1>
      <RunDisplay run={run} manifest={manifest} />
      <details className="qc-panel">
        <summary>{t("qcore.run.inputs")}</summary>
        <JsonBlock value={run.inputs} />
      </details>
      <details className="qc-panel">
        <summary>{t("qcore.run.meta")}</summary>
        <JsonBlock value={run.result.meta} />
      </details>
    </div>
  );
}
