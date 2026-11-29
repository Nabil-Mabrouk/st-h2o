import { render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

// Landing propre à st-h2o (domain/landing/) : le contenu vient de
// content.ts, landing-manifest.json ne fournit que project/domain/skin.
vi.mock("../context/AuthContext", () => ({
  useAuth: () => ({ user: null, logout: vi.fn() }),
}));

let language = "fr";
vi.mock("react-i18next", () => ({
  useTranslation: () => ({
    t: (key: string) => key,
    i18n: { language, changeLanguage: vi.fn() },
  }),
}));

vi.mock("../landing-manifest.json", () => ({
  default: {
    project: "mon-projet",
    domain: "mon-projet.mystudio.com",
    skin: "clean",
    hero_image: "",
    blocks: [],
  },
}));

function jsonResponse(body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status: 200,
    headers: { "Content-Type": "application/json" },
  });
}

const fetchMock = vi.fn();
vi.stubGlobal("fetch", fetchMock);

import Landing from "./Landing";
import { CONTENT } from "../domain/landing/content";

beforeEach(() => {
  language = "fr";
  fetchMock.mockReset();
  fetchMock.mockImplementation(() =>
    Promise.resolve(jsonResponse({ project: "mon-projet", modules: {} })),
  );
});

describe("Landing st-h2o", () => {
  it("rend le hero, la figure, les sections, la capture, le Navbar et le Footer", async () => {
    const { container } = render(<Landing />);

    await waitFor(() => expect(screen.getByText("mon-projet")).toBeInTheDocument());
    expect(screen.getByText(/Bêta privée/)).toBeInTheDocument();
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(/sans le .xls chaos/);
    expect(screen.getByRole("img", { name: /40 g\/L de chlorures/ })).toBeInTheDocument();
    expect(screen.getByText("Le réseau résolu d'un bloc")).toBeInTheDocument();
    expect(screen.getByText("Décrivez la ligne")).toBeInTheDocument();
    expect(screen.getByText("Un résultat que vous pouvez vérifier")).toBeInTheDocument();
    expect(screen.getByText("Rejoignez la bêta privée")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Demander un accès" })).toBeInTheDocument();
    expect(container.querySelector("#email-capture")).not.toBeNull();
    expect(container.querySelector("#exemple")).not.toBeNull();
    await waitFor(() => expect(screen.getByText(/© \d{4} mon-projet/)).toBeInTheDocument());
  });

  it("affiche les valeurs calculées de l'exemple (cas T2/T3)", () => {
    render(<Landing />);
    // Figure : concentrations avec la virgule décimale en français.
    expect(screen.getAllByText("2,98").length).toBeGreaterThanOrEqual(3);
    expect(screen.getAllByText("0,208").length).toBeGreaterThanOrEqual(3);
    // Tableau : la récupération réduit la charge station de 597 à 567 g/h.
    const row = screen.getByText("Charge vers la station").closest("tr");
    expect(row).toHaveTextContent("597");
    expect(row).toHaveTextContent("567");
  });

  it("bascule en anglais selon la langue i18n", () => {
    language = "en-US";
    render(<Landing />);
    expect(screen.getByText(/Private beta/)).toBeInTheDocument();
    expect(screen.getAllByText("2.98").length).toBeGreaterThanOrEqual(3);
    expect(screen.getByRole("button", { name: "Request access" })).toBeInTheDocument();
  });

  it("pose data-skin sur la racine selon le manifest", () => {
    const { container } = render(<Landing />);
    expect(container.querySelector(".landing")).toHaveAttribute("data-skin", "clean");
  });

  it("envoie la capture au landing collector (POST /leads)", async () => {
    const { container } = render(<Landing />);
    const input = container.querySelector('input[type="email"]') as HTMLInputElement;
    const { fireEvent } = await import("@testing-library/react");
    fireEvent.change(input, { target: { value: "a@b.fr" } });
    fireEvent.click(screen.getByRole("button", { name: "Demander un accès" }));
    await waitFor(() => expect(screen.getByText("Merci !")).toBeInTheDocument());
    const leadsCall = fetchMock.mock.calls.find(([url]) => url === "/leads");
    expect(leadsCall).toBeDefined();
    expect(JSON.parse(leadsCall![1].body)).toEqual({
      project: "mon-projet",
      domain: "mon-projet.mystudio.com",
      email: "a@b.fr",
    });
  });
});

describe("contenu FR/EN", () => {
  it("a la même structure dans les deux langues", () => {
    const shape = (c: (typeof CONTENT)["fr"]) => ({
      checks: c.hero.checks.length,
      replaces: c.replaces.items.length,
      cards: c.pillars.cards.length,
      steps: c.steps.items.length,
      rows: c.example.rows.length,
      faq: c.faq.items.length,
    });
    expect(shape(CONTENT.en)).toEqual(shape(CONTENT.fr));
  });
});
