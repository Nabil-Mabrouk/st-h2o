// Tests de l'interface du domaine (§10.5).
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { FieldEnvContext } from "../qcore/context";
import { fieldWidget } from "../qcore/registry";
import { renderInProject } from "../qcore/testing";
import type { CollectionField, DomainManifest, LibraryItem, ProjectDetail, Run } from "../qcore/types";
import TablesView from "../qcore/views/TablesView";
import manifestJson from "./__fixtures__/manifest.json";
import projectJson from "./__fixtures__/project_t2.json";
import runJson from "./__fixtures__/run_t2.json";
import BathCompositionEditor from "./BathCompositionEditor";
import "./index";
import ResultsReport from "./ResultsReport";

vi.mock("react-i18next", () => ({
  useTranslation: () => ({ t: (k: string) => k, i18n: { language: "fr" } }),
}));

const manifest = manifestJson as unknown as DomainManifest;
const project = projectJson as unknown as ProjectDetail;
const run = runJson as unknown as Run;
const components = manifest.node_types.find((t) => t.id === "PROCESS_BATH")!.groups
  .flatMap((g) => g.fields).find((f) => f.id === "components") as CollectionField;

const item = (id: number, library_id: string, key: string): LibraryItem => ({
  id, domain_id: "surface_treatment", library_id, key, name: key, shared: true, properties: {}, source: null,
  components: [],
});

describe("ResultsReport (T2 figé)", () => {
  it("affiche les valeurs de T2", () => {
    render(<ResultsReport result={run.result} manifest={manifest} run={run} />);
    const tanks = screen.getByRole("heading", { name: "Bilan par cuve" }).parentElement!;
    const r1 = within(tanks).getByRole("row", { name: /^R1/ });
    expect(within(r1).getByTitle("2.984384037015616")).toHaveTextContent("2,984");
    expect(within(r1).getByText("calculée")).toBeInTheDocument();
    const networks = screen.getByRole("heading", { name: "Réseaux d'effluents" }).parentElement!;
    expect(within(networks).getByTitle("567.032967032967")).toHaveTextContent("567");
    expect(within(networks).getByTitle("190")).toHaveTextContent("190");
    const baths = screen.getByRole("heading", { name: "Bains : demande chimique" }).parentElement!;
    expect(within(baths).getByTitle("570.1561596298438")).toHaveTextContent("570,2");
    // g/an affiché car operating_hours_per_year = 4000 h/an.
    expect(within(baths).getByRole("columnheader", { name: "Demande (g/an)" })).toBeInTheDocument();
    const totals = screen.getByRole("heading", { name: "Totaux d'eau" }).parentElement!;
    expect(within(within(totals).getByRole("row", { name: /Appoints/ })).getByTitle("215")).toBeInTheDocument();
    expect(within(totals).getByRole("rowheader", { name: "Évaporation" })).toBeInTheDocument();
  });

  it("les flux des cuves portent des libellés traduits, pas les codes du moteur", () => {
    render(<ResultsReport result={run.result} manifest={manifest} run={run} />);
    const tanks = screen.getByRole("heading", { name: "Bilan par cuve" }).parentElement!;
    const r1 = within(tanks).getByRole("row", { name: /^R1/ });
    for (const label of ["Entraînement", "Surverse", "Pompage"]) expect(within(r1).getAllByText(label).length).toBeGreaterThan(0);
    expect(within(tanks).queryByText(/OVERFLOW|DRAG_OUT|MAKEUP|TRANSFER/)).toBeNull();
  });

  it("est enregistré comme rendu des résultats du domaine", async () => {
    const { domainComponent } = await import("../qcore/registry");
    expect(domainComponent("surface_treatment", "results")).toBe(ResultsReport);
    expect(fieldWidget("surface_treatment", "PROCESS_BATH.components")).toBe(BathCompositionEditor);
  });
});

describe("BathCompositionEditor", () => {
  const libraries = {
    products: [item(50, "products", "NAOH_30")],
    ions: [item(1, "ions", "Cl-"), item(2, "ions", "Na+")],
  };

  function renderEditor(value: unknown, onChange = vi.fn(), lastRun: Run | null = null) {
    render(
      <FieldEnvContext.Provider value={{ domainId: "surface_treatment", manifest, libraries, nodes: project.nodes,
        lastRun }}>
        <BathCompositionEditor field={components} value={value} onChange={onChange} domainId="surface_treatment"
          node={project.nodes.find((n) => n.name === "P")} />
      </FieldEnvContext.Provider>,
    );
    return onChange;
  }

  it("changer la base change le sélecteur (produit ↔ espèce)", async () => {
    const onChange = renderEditor([{ basis: "G_PER_L_PRODUCT", product: 50, value: 100 }]);
    expect(screen.getByRole("option", { name: "NAOH_30 — NAOH_30" })).toBeInTheDocument();
    expect(screen.queryByRole("option", { name: "Cl- — Cl-" })).toBeNull();
    await userEvent.selectOptions(screen.getByLabelText("Base 1"), "G_PER_L_ION");
    expect(onChange).toHaveBeenLastCalledWith([{ basis: "G_PER_L_ION", value: 100 }]);
  });

  it("une nouvelle ligne n'impose pas de base : il faut la choisir avant le produit ou l'espèce", async () => {
    const onChange = renderEditor(undefined);
    await userEvent.click(screen.getByRole("button", { name: /Ajouter un composant/ }));
    expect(onChange).toHaveBeenLastCalledWith([{}]);
  });

  it("sans base, aucun sélecteur de produit ni d'espèce", () => {
    renderEditor([{ value: 40 }]);
    expect(screen.getByText("Choisissez d'abord la base")).toBeInTheDocument();
    expect(screen.queryByRole("option", { name: "Cl- — Cl-" })).toBeNull();
  });

  it("une base en espèce propose les espèces", () => {
    renderEditor([{ basis: "G_PER_L_ION", ion: 1, value: 40 }]);
    expect(screen.getByRole("option", { name: "Cl- — Cl-" })).toBeInTheDocument();
    expect(screen.queryByRole("option", { name: "NAOH_30 — NAOH_30" })).toBeNull();
  });

  it("affiche la conversion en espèces fournie par le dernier run", () => {
    renderEditor([{ basis: "G_PER_L_ION", ion: 1, value: 40 }], vi.fn(), run);
    expect(screen.getByText(/Cl- 40 g\/L/)).toBeInTheDocument();
  });
});

describe("Tableau « Évaporation des cuves »", () => {
  it("présente les colonnes déclarées et une ligne par cuve", () => {
    renderInProject(<TablesView />, { manifest, project });
    const table = screen.getByRole("table");
    for (const h of ["Longueur (mm)", "Largeur (mm)", "Température (°C)", "Ventilation", "Agitation", "Couvercle",
      "Évaporation (L/h)"]) {
      expect(within(table).getByRole("columnheader", { name: h })).toBeInTheDocument();
    }
    expect(within(table).getAllByRole("row")).toHaveLength(4); // en-tête + P, R1, R2
  });
});
