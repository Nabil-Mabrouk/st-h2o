// Liste des études de l'utilisateur et création (qcore 7.1).
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate } from "react-router-dom";
import { ApiError, qcApi } from "../api";
import { useLabel } from "../labels";
import type { DomainSummary, ProjectSummary } from "../types";
import "../qcore.css";

export default function ProjectListPage() {
  const { t, i18n } = useTranslation();
  const L = useLabel();
  const navigate = useNavigate();
  const [projects, setProjects] = useState<ProjectSummary[] | null>(null);
  const [domains, setDomains] = useState<DomainSummary[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [name, setName] = useState("");
  const [domain, setDomain] = useState("");
  const [creating, setCreating] = useState(false);

  const load = async () => {
    try {
      const [p, d] = await Promise.all([qcApi.projects(), qcApi.domains()]);
      setProjects(p);
      setDomains(d);
      setDomain((cur) => cur || d[0]?.id || "");
      setError(null);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : t("qcore.networkError"));
    }
  };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { void load(); }, []);

  const create = async () => {
    setCreating(true);
    try {
      const p = await qcApi.createProject({ domain_id: domain, name: name.trim() });
      navigate(`/etudes/${p.id}`);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : t("qcore.networkError"));
    } finally {
      setCreating(false);
    }
  };

  const remove = async (p: ProjectSummary) => {
    if (!window.confirm(t("qcore.projects.confirmDelete", { name: p.name }))) return;
    try {
      await qcApi.deleteProject(p.id, p.revision);
      await load();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : t("qcore.networkError"));
    }
  };

  const domainName = (id: string) => L(domains.find((d) => d.id === id)?.name) || id;

  return (
    <div className="qc-page qc">
      <header className="qc-page-head">
        <h1 className="qc-h1">{t("qcore.projects.title")}</h1>
        <Link to="/bibliotheque">{t("qcore.library.title")}</Link>
      </header>
      <div aria-live="polite">{error && <p className="qc-err" role="alert">{error}</p>}</div>
      <form className="qc-inline-form qc-panel" onSubmit={(e) => { e.preventDefault(); void create(); }}>
        <label className="qc-label">
          {t("qcore.projects.newName")}
          <input className="qc-input qc-input-wide" required maxLength={200} value={name}
            onChange={(e) => setName(e.target.value)} />
        </label>
        {domains.length > 1 && (
          <label className="qc-label">
            {t("qcore.projects.domain")}
            <select className="qc-input" value={domain} onChange={(e) => setDomain(e.target.value)}>
              {domains.map((d) => <option key={d.id} value={d.id}>{L(d.name)}</option>)}
            </select>
          </label>
        )}
        <button type="submit" className="qc-btn" disabled={creating || !name.trim() || !domain}>
          {t("qcore.projects.create")}
        </button>
      </form>
      {projects === null && !error && <p className="qc-muted">{t("qcore.loading")}</p>}
      {projects && projects.length === 0 && <p className="qc-muted">{t("qcore.projects.empty")}</p>}
      {projects && projects.length > 0 && (
        <table className="qc-table">
          <thead>
            <tr>
              <th scope="col">{t("qcore.name")}</th>
              <th scope="col">{t("qcore.projects.domain")}</th>
              <th scope="col">{t("qcore.projects.updated")}</th>
              <th scope="col">{t("qcore.projects.lastRun")}</th>
              <th scope="col"><span className="sr-only">{t("qcore.actions")}</span></th>
            </tr>
          </thead>
          <tbody>
            {projects.map((p) => (
              <tr key={p.id}>
                <th scope="row"><Link to={`/etudes/${p.id}`}>{p.name}</Link></th>
                <td>{domainName(p.domain_id)}</td>
                <td>{new Date(p.updated_at).toLocaleString(i18n?.language ?? "fr")}</td>
                <td>{p.last_run ? t(`qcore.status.${p.last_run.status}`) : "—"}</td>
                <td className="qc-row-actions">
                  <button type="button" onClick={() => void remove(p)}>{t("qcore.delete")}</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
