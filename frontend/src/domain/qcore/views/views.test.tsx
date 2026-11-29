// qcore 8.4 : vue TABLES (un seul PATCH groupé) et vue RESULTS.
import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import RunDisplay from "../RunDisplay";
import { apiPath, demoManifest, demoRun, jsonResponse, renderInProject } from "../testing";
import TablesView from "./TablesView";

vi.mock("react-i18next", () => ({
  useTranslation: () => ({ t: (k: string) => k, i18n: { language: "fr" } }),
}));

afterEach(() => vi.unstubAllGlobals());

describe("Vue TABLES", () => {
  it("affiche les colonnes déclarées, champs calculés compris", () => {
    renderInProject(<TablesView />);
    const table = screen.getByRole("table");
    for (const h of ["Puissance (kW)", "Mode", "Charge (kW)"]) {
      expect(within(table).getByRole("columnheader", { name: h })).toBeInTheDocument();
    }
    expect(within(table).getAllByRole("row")).toHaveLength(3); // en-tête + 2 machines
  });

  it("une modification groupée envoie un seul PATCH /projects/{pid}/nodes", async () => {
    const fetch = vi.fn().mockResolvedValue(jsonResponse([]));
    vi.stubGlobal("fetch", fetch);
    renderInProject(<TablesView />);
    await userEvent.click(screen.getByLabelText("qcore.tables.selectAll"));
    await userEvent.selectOptions(screen.getByLabelText("qcore.tables.column"), "mode");
    const value = screen.getByLabelText("qcore.tables.value");
    await userEvent.selectOptions(within(value).getByRole("combobox"), "MANUAL");
    await userEvent.click(screen.getByRole("button", { name: "qcore.tables.apply" }));
    const p1 = within(screen.getByLabelText("Puissance M2")).getByRole("textbox");
    await userEvent.type(p1, "4");
    expect(screen.getByText(/qcore.unsaved/)).toHaveTextContent("(2)");
    await userEvent.click(screen.getByRole("button", { name: "qcore.save" }));

    expect(fetch).toHaveBeenCalledTimes(1);
    const [url, init] = fetch.mock.calls[0] as [string, RequestInit];
    expect(apiPath(url)).toBe("/api/qcore/projects/1/nodes?expected_revision=7");
    expect(init.method).toBe("PATCH");
    expect(JSON.parse(init.body as string)).toEqual([
      { id: 2, properties: { mode: "MANUAL" } },
      { id: 3, properties: { mode: "MANUAL", power: 4 } },
    ]);
  });
});

describe("Vue RESULTS", () => {
  it("un statut bloquant n'affiche aucun chiffre, seulement les diagnostics", () => {
    const run = demoRun({ status: "incomplete", results: null, diagnostics: [
      { code: "MISSING", severity: "error", message: "Puissance manquante", refs: [{ kind: "node", id: 3,
        field: "power" }], data: {}, blocks: "incomplete" }] });
    renderInProject(<RunDisplay run={run} manifest={demoManifest} />);
    expect(screen.getByText("qcore.status.incomplete")).toBeInTheDocument();
    expect(screen.getByText(/Puissance manquante/)).toBeInTheDocument();
    expect(screen.getByText("qcore.results.noFigures")).toBeInTheDocument();
    expect(screen.queryByText(/42/)).toBeNull();
  });

  it("un résultat sans composant de domaine est rendu en JSON ; le bandeau périmé s'affiche", () => {
    renderInProject(<RunDisplay run={demoRun({}, { is_current: false })} manifest={demoManifest} />);
    expect(screen.getByText(/"total": 42/)).toBeInTheDocument();
    expect(screen.getByText("qcore.results.stale")).toBeInTheDocument();
  });

  it("un diagnostic ouvre l'objet et le champ cités", async () => {
    const onRef = vi.fn();
    const run = demoRun({ status: "warning", diagnostics: [{ code: "W", severity: "warning", message: "Attention",
      refs: [{ kind: "project", id: 1 }, { kind: "node", id: 2, field: "power" }], data: {} }] });
    renderInProject(<RunDisplay run={run} manifest={demoManifest} onRef={onRef} />);
    await userEvent.click(screen.getByRole("button", { name: "qcore.results.openRef" }));
    expect(onRef).toHaveBeenCalledWith({ kind: "node", id: 2, field: "power" });
  });
});
