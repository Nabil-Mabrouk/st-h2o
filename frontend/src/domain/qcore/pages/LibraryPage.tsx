// Bibliothèques de chaque domaine enregistré (qcore 7.1).
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { ApiError, qcApi } from "../api";
import { useLabel } from "../labels";
import type { DomainManifest } from "../types";
import LibraryView from "../views/LibraryView";
import "../qcore.css";

export default function LibraryPage() {
  const { t } = useTranslation();
  const L = useLabel();
  const [manifests, setManifests] = useState<DomainManifest[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    (async () => {
      try {
        const domains = await qcApi.domains();
        setManifests(await Promise.all(domains.map((d) => qcApi.manifest(d.id))));
      } catch (e) {
        setError(e instanceof ApiError ? e.message : t("qcore.networkError"));
      }
    })();
  }, [t]);

  return (
    <div className="qc-page qc">
      <h1 className="qc-h1">{t("qcore.library.title")}</h1>
      {error && <p className="qc-err" role="alert">{error}</p>}
      {!error && manifests === null && <p className="qc-muted">{t("qcore.loading")}</p>}
      {manifests && manifests.length === 0 && <p className="qc-muted">{t("qcore.library.none")}</p>}
      {manifests?.map((m) => (
        <section key={m.id} aria-label={L(m.name)} className="qc-stack">
          {manifests.length > 1 && <h2 className="qc-h2">{L(m.name)}</h2>}
          <LibraryView manifest={m} />
        </section>
      ))}
    </div>
  );
}
