// Affichage d'un run (qcore 7.4, vue RESULTS et RunPage) : statut,
// diagnostics, bandeau « périmé », résultats du domaine, hypothèses, contrôles.
import { useTranslation } from "react-i18next";
import { diagnosticMessage } from "./diagnostics";
import { formatNumber } from "./labels";
import { domainComponent } from "./registry";
import type { Diagnostic, DomainManifest, ProjectDetail, Ref, Run, RunStatus } from "./types";

const BLOCKING: RunStatus[] = ["incomplete", "inconsistent", "no_solution", "error"];

export function isBlocking(status: RunStatus): boolean {
  return BLOCKING.includes(status);
}

function DiagnosticList({ items, onRef, manifest, inputs }: {
  items: Diagnostic[]; onRef?: (ref: Ref) => void; manifest: DomainManifest; inputs: unknown;
}) {
  const { t, i18n } = useTranslation();
  const lang = i18n?.language ?? "fr";
  return (
    <ul className="qc-diags">
      {items.map((d, i) => {
        const target = d.refs.find((r) => r.kind !== "project") ?? d.refs[0];
        return (
          <li key={i} className={`qc-diag qc-sev-${d.severity}`}>
            <span className="qc-sev">{t(`qcore.severity.${d.severity}`)}</span>{" "}
            {diagnosticMessage(d, manifest, inputs, (k, v) => String(t(k, v as never)), lang)}
            <span className="qc-diag-meta">
              <code className="qc-small qc-muted">{d.code}</code>
              {target && onRef && (
                <>
                  {" · "}
                  <button type="button" className="qc-link" onClick={() => onRef(target)}>
                    {t("qcore.results.openRef")}
                  </button>
                </>
              )}
            </span>
          </li>
        );
      })}
    </ul>
  );
}

export function JsonBlock({ value }: { value: unknown }) {
  return <pre className="qc-json">{JSON.stringify(value, null, 2)}</pre>;
}

interface Props {
  run: Run;
  manifest: DomainManifest;
  project?: ProjectDetail;
  /** Ouvre l'inspecteur sur l'objet cité par un diagnostic. */
  onRef?: (ref: Ref) => void;
}

export default function RunDisplay({ run, manifest, project, onRef }: Props) {
  const { t, i18n } = useTranslation();
  const r = run.result;
  const blocking = isBlocking(r.status);
  const Results = domainComponent(manifest.id, "results");
  const failed = r.checks.filter((c) => !c.passed).length;
  return (
    <div className="qc-run">
      <div className={`qc-status qc-status-${r.status}`} role="status">
        <strong>{t(`qcore.status.${r.status}`)}</strong>
        <span className="qc-small">
          {t("qcore.results.runMeta", {
            id: run.id,
            date: new Date(run.created_at).toLocaleString(i18n?.language ?? "fr"),
            revision: run.revision,
            version: run.engine_version,
          })}
        </span>
      </div>
      {run.is_current === false && (
        <div className="qc-stale" role="alert">{t("qcore.results.stale")}</div>
      )}
      {r.diagnostics.length > 0 && (
        <section aria-labelledby="qc-diag-title">
          <h3 id="qc-diag-title" className="qc-h3">{t("qcore.results.diagnostics")}</h3>
          <DiagnosticList items={r.diagnostics} onRef={onRef} manifest={manifest} inputs={run.inputs} />
        </section>
      )}
      {!blocking && r.results && (
        <section aria-label={t("qcore.results.title")} className="qc-results-body">
          {Results ? <Results result={r} manifest={manifest} project={project} run={run} /> : <JsonBlock value={r.results} />}
        </section>
      )}
      {blocking && <p className="qc-muted">{t("qcore.results.noFigures")}</p>}
      <section aria-labelledby="qc-assump-title">
        <h3 id="qc-assump-title" className="qc-h3">{t("qcore.results.assumptions")}</h3>
        {r.assumptions.length ? <DiagnosticList items={r.assumptions} onRef={onRef} manifest={manifest} inputs={run.inputs} />
          : <p className="qc-muted">{t("qcore.results.noAssumptions")}</p>}
      </section>
      {!blocking && r.checks.length > 0 && (
        <details className="qc-panel">
          <summary>
            {t("qcore.results.checks")} — {failed === 0 ? t("qcore.results.checksOk") : t("qcore.results.checksFailed",
              { count: failed })}
          </summary>
          <table className="qc-table">
            <thead>
              <tr>
                <th scope="col">{t("qcore.results.check")}</th>
                <th scope="col">{t("qcore.results.residual")}</th>
                <th scope="col">{t("qcore.results.tolerance")}</th>
                <th scope="col">{t("qcore.results.passed")}</th>
              </tr>
            </thead>
            <tbody>
              {r.checks.map((c, i) => (
                <tr key={i}>
                  <td>{c.name}</td>
                  <td title={String(c.value)}>{formatNumber(c.value, i18n?.language ?? "fr")}</td>
                  <td>{formatNumber(c.tolerance, i18n?.language ?? "fr")}</td>
                  <td>{c.passed ? "✓" : "✗"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </details>
      )}
    </div>
  );
}
