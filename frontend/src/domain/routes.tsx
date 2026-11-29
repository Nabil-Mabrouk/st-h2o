// Routes métier du projet — jamais réécrit par copier update.
//
// Équivalent frontend de app/domain/routers.py : déclarez vos pages ICI,
// jamais dans App.tsx (châssis, propagé à chaque mise à jour). Placez vos
// pages sous frontend/src/domain/.
//
// Rendues dans le shell du site (Navbar + Footer), sous la redirection
// « mot de passe à changer ». Chemins RELATIFS, sans "/" initial.
// Une page réservée aux comptes connectés doit aussi être protégée côté
// serveur : un garde frontend n'est que de l'UX.
//
// Racine de composition côté interface (qcore 2.4) : c'est ici, avec
// ./registrations.ts, et seulement ici, que les domaines sont reliés à qcore.
import { lazy, Suspense, type ReactNode } from "react";
import { Route } from "react-router-dom";
import RequireUser from "./qcore/RequireUser";

// Pages chargées à la demande : la landing ne télécharge pas l'interface
// d'étude. Chaque page importe les enregistrements des domaines
// (./registrations), pour que le registre soit rempli avant le rendu.
const ProjectListPage = lazy(() => import("./registrations").then(() => import("./qcore/pages/ProjectListPage")));
const ProjectPage = lazy(() => import("./registrations").then(() => import("./qcore/pages/ProjectPage")));
const RunPage = lazy(() => import("./registrations").then(() => import("./qcore/pages/RunPage")));
const LibraryPage = lazy(() => import("./registrations").then(() => import("./qcore/pages/LibraryPage")));

const page = (el: ReactNode) => <Suspense fallback={null}>{el}</Suspense>;

export const domainRoutes = (
  <Route element={<RequireUser />}>
    <Route path="etudes" element={page(<ProjectListPage />)} />
    <Route path="etudes/:projectId" element={page(<ProjectPage />)} />
    <Route path="etudes/:projectId/runs/:runId" element={page(<RunPage />)} />
    <Route path="bibliotheque" element={page(<LibraryPage />)} />
  </Route>
);
