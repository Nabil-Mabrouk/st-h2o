// Les routes de domain/routes.tsx sont montées dans le shell du site (qcore
// 8.4), sur le modèle de App.domainRoutes.test.tsx, et réservées aux comptes
// connectés.
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import { apiPath } from "./qcore/testing";

vi.mock("react-i18next", () => ({
  useTranslation: () => ({ t: (key: string) => key, i18n: { language: "fr", changeLanguage: vi.fn() } }),
}));
vi.mock("../pages/Landing", () => ({ default: () => <p>landing du projet</p> }));

const auth = vi.hoisted(() => ({ user: null as null | { role: string; must_change_password: boolean } }));
vi.mock("../context/AuthContext", () => ({
  useAuth: () => ({ user: auth.user, loading: false, logout: vi.fn(), login: vi.fn() }),
}));

function stubFetch() {
  vi.stubGlobal("fetch", vi.fn(async (full: string) => {
    const url = apiPath(full);
    const body = url === "/health" ? { project: "st-h2o", modules: {} }
      : url === "/api/qcore/domains" ? [{ id: "demo", version: "1", name: "Démo" }]
        : url.startsWith("/api/qcore/domains/") ? { id: "demo", libraries: [], ui: { enabled_views: [] } }
          : [];
    return new Response(JSON.stringify(body), { status: 200, headers: { "Content-Type": "application/json" } });
  }));
}

const at = (path: string) => render(<MemoryRouter initialEntries={[path]}><App /></MemoryRouter>);

afterEach(() => vi.unstubAllGlobals());

describe("routes qcore", () => {
  it("monte la liste des études pour un compte connecté", async () => {
    auth.user = { role: "user", must_change_password: false };
    stubFetch();
    at("/etudes");
    expect(await screen.findByRole("heading", { name: "qcore.projects.title" })).toBeInTheDocument();
    expect(await screen.findByText("qcore.projects.empty")).toBeInTheDocument();
  });

  it("monte la page bibliothèque", async () => {
    auth.user = { role: "user", must_change_password: false };
    stubFetch();
    at("/bibliotheque");
    expect(await screen.findByRole("heading", { name: "qcore.library.title" })).toBeInTheDocument();
  });

  it("renvoie vers /login sans compte connecté", async () => {
    auth.user = null;
    stubFetch();
    at("/etudes/3");
    expect(await screen.findByText("auth.login.title")).toBeInTheDocument();
  });
});
