// Vue RESULTS (qcore 7.4) : bouton Calculer, dernier run, historique.
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { ApiError, qcApi } from "../api";
import { useProjectEnv } from "../context";
import RunDisplay from "../RunDisplay";
import type { RunSummary } from "../types";

export default function ResultsView() {
  const { t, i18n } = useTranslation();
  const { project, manifest, lastRun, setLastRun, select, mutate } = useProjectEnv();
  const [running, setRunning] = useState(false);
  const [history, setHistory] = useState<RunSummary[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    qcApi.runs(project.id).then(setHistory).catch(() => setHistory([]));
  }, [project.id, lastRun?.id]);

  const run = async () => {
    setRunning(true);
    setError(null);
    try {
      const res = await mutate((r) => qcApi.run(project.id, r));
      if (res.ok && res.value) setLastRun(res.value);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : t("qcore.networkError"));
    } finally {
      setRunning(false);
    }
  };

  // is_current vient du résumé de l'étude, recalculé à chaque rechargement.
  const shown = lastRun && project.last_run?.id === lastRun.id
    ? { ...lastRun, is_current: project.last_run.is_current }
    : lastRun;

  return (
    <div className="qc-view">
      <div className="qc-form-actions">
        <button type="button" className="qc-btn" onClick={() => void run()} disabled={running}>
          {running ? t("qcore.results.running") : t("qcore.results.run")}
        </button>
      </div>
      <div aria-live="polite">{error && <p className="qc-err" role="alert">{error}</p>}</div>
      {shown ? (
        <RunDisplay run={shown} manifest={manifest} project={project}
          onRef={(ref) => select(ref.kind === "project" ? null : ref)} />
      ) : (
        <p className="qc-muted">{t("qcore.results.none")}</p>
      )}
      {history && history.length > 0 && (
        <section className="qc-panel" aria-labelledby="qc-history-title">
          <h3 id="qc-history-title" className="qc-h3">{t("qcore.results.history")}</h3>
          <ul className="qc-history">
            {history.map((h) => (
              <li key={h.id}>
                <Link to={`/etudes/${project.id}/runs/${h.id}`}>
                  #{h.id} — {new Date(h.created_at).toLocaleString(i18n?.language ?? "fr")}
                </Link>{" "}
                <span className={`qc-badge qc-status-${h.status}`}>{t(`qcore.status.${h.status}`)}</span>
                {h.is_current === true && <span className="qc-badge">{t("qcore.results.current")}</span>}
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
