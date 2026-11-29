// ProjectPage de bout en bout avec une API simulée : diagnostic → inspecteur
// ciblé, conflit de révision, suppression refusée.
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { apiPath, demoManifest, demoProject, demoRun, jsonResponse } from "../testing";
import ProjectPage from "./ProjectPage";

vi.mock("react-i18next", () => ({
  useTranslation: () => ({ t: (k: string) => k, i18n: { language: "fr" } }),
}));

type Handler = (url: string, init?: RequestInit) => Response | undefined;

function stubApi(extra: Handler = () => undefined) {
  const run = demoRun({ status: "incomplete", results: null, diagnostics: [{ code: "MISSING", severity: "error",
    message: "Puissance manquante", refs: [{ kind: "node", id: 3, field: "power" }], data: {}, blocks: "incomplete" }] },
  { status: "incomplete" });
  const project = demoProject({ last_run: { ...run, is_current: true } });
  const fetch = vi.fn(async (full: string, init?: RequestInit) => {
    const url = apiPath(full);
    const own = extra(url, init);
    if (own) return own;
    if (url === "/api/qcore/projects/1") return jsonResponse(project);
    if (url === "/api/qcore/domains/demo/manifest") return jsonResponse(demoManifest);
    if (url.includes("/libraries/")) return jsonResponse([]);
    if (url === "/api/qcore/projects/1/runs/5") return jsonResponse(run);
    if (url === "/api/qcore/projects/1/runs") return jsonResponse([run]);
    return jsonResponse({ detail: "inattendu" }, 500);
  });
  vi.stubGlobal("fetch", fetch);
  return fetch;
}

function renderPage() {
  return render(
    <MemoryRouter initialEntries={["/etudes/1"]}>
      <Routes>
        <Route path="/etudes/:projectId" element={<ProjectPage />} />
      </Routes>
    </MemoryRouter>,
  );
}

afterEach(() => vi.unstubAllGlobals());

describe("ProjectPage", () => {
  it("ouvre les onglets du manifeste ; un diagnostic ouvre l'inspecteur sur le nœud et le champ cités", async () => {
    stubApi();
    renderPage();
    expect(await screen.findByRole("heading", { name: "Étude démo" })).toBeInTheDocument();
    const tabs = screen.getByRole("tablist", { name: "qcore.views" });
    expect(within(tabs).getAllByRole("tab").map((t) => t.textContent)).toEqual(
      ["qcore.view.SYNOPTIC", "qcore.view.SEQUENCES", "qcore.view.TABLES", "qcore.view.LIBRARY", "qcore.view.RESULTS"]);
    await userEvent.click(within(tabs).getByRole("tab", { name: "qcore.view.RESULTS" }));
    await userEvent.click(await screen.findByRole("button", { name: "qcore.results.openRef" }));
    const inspector = screen.getByRole("complementary", { name: "qcore.inspector" });
    expect(within(inspector).getByRole("heading", { name: "Machine — M2" })).toBeInTheDocument();
    expect(inspector.querySelector('[data-field="power"]')).toHaveClass("qc-field-highlight");
  });

  it("un 409 de révision affiche « modifiée ailleurs » et propose de recharger", async () => {
    stubApi((_url, init) => init?.method === "PATCH"
      ? jsonResponse({ detail: { message: "révision périmée", expected: 7, current: 8 } }, 409) : undefined);
    renderPage();
    await userEvent.click(await screen.findByRole("button", { name: /M1/ }));
    const inspector = screen.getByRole("complementary", { name: "qcore.inspector" });
    const power = within(inspector).getByLabelText(/Puissance/);
    await userEvent.clear(power);
    await userEvent.type(power, "6");
    await userEvent.click(within(inspector).getByRole("button", { name: "qcore.save" }));
    expect(await screen.findByText("qcore.staleRevision")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "qcore.reload" })).toBeInTheDocument();
    expect(within(inspector).getByText("qcore.unsaved")).toBeInTheDocument();
  });

  it("une suppression refusée liste les références à retirer", async () => {
    vi.spyOn(window, "confirm").mockReturnValue(true);
    stubApi((_url, init) => init?.method === "DELETE"
      ? jsonResponse({ detail: { message: "utilisé", references: [{ kind: "edge", id: 20 }] } }, 409) : undefined);
    renderPage();
    await userEvent.click(await screen.findByRole("button", { name: /M1/ }));
    await userEvent.click(screen.getByRole("button", { name: "qcore.delete" }));
    expect(await screen.findByText("qcore.referencedDelete")).toBeInTheDocument();
    expect(screen.getByText(/qcore.kind.edge #20/)).toBeInTheDocument();
  });

  it("une étude d'un autre compte ou inexistante affiche « introuvable »", async () => {
    stubApi((url) => url === "/api/qcore/projects/1" ? jsonResponse({ detail: "introuvable" }, 404) : undefined);
    renderPage();
    expect(await screen.findByText("qcore.project.notFound")).toBeInTheDocument();
  });
});
