// qcore 8.4 : FieldInput, ComputedFieldInput, CollectionEditor.
import { fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { demoManifest } from "../testing";
import type { CollectionField, ComputedField, QuantityField, ResolvedValue } from "../types";
import CollectionEditor from "./CollectionEditor";
import ComputedFieldInput from "./ComputedFieldInput";
import { PropertiesForm } from "./FieldGroupTabs";

vi.mock("react-i18next", () => ({
  useTranslation: () => ({ t: (k: string) => k, i18n: { language: "fr" } }),
}));

const main = demoManifest.node_types[0].groups[0];
const power = main.fields[0] as QuantityField;
const load = main.fields[2] as ComputedField;
const parts = demoManifest.node_types[0].groups[1].fields[0] as CollectionField;

describe("FieldInput", () => {
  it("un champ vidé est envoyé comme absent (null), jamais comme 0", async () => {
    const onSave = vi.fn().mockResolvedValue(undefined);
    render(<PropertiesForm groups={[{ ...main, fields: [power] }]} properties={{ power: 5 }} onSave={onSave} />);
    const input = screen.getByLabelText(/Puissance/);
    await userEvent.clear(input);
    expect(screen.getByText("qcore.unsaved")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "qcore.save" }));
    expect(onSave).toHaveBeenCalledWith({ power: null });
  });

  it("un champ jamais touché n'apparaît pas dans le PATCH", async () => {
    const onSave = vi.fn().mockResolvedValue(undefined);
    render(<PropertiesForm groups={[main]} properties={{}} onSave={onSave} />);
    await userEvent.selectOptions(screen.getByLabelText("Mode"), "MANUAL");
    await userEvent.click(screen.getByRole("button", { name: "qcore.save" }));
    expect(onSave).toHaveBeenCalledWith({ mode: "MANUAL" });
    expect(onSave.mock.calls[0][0]).not.toHaveProperty("power");
  });

  it("lit la virgule décimale et marque un champ requis vide", async () => {
    const onSave = vi.fn().mockResolvedValue(undefined);
    render(<PropertiesForm groups={[{ ...main, fields: [power] }]} properties={{}} onSave={onSave} />);
    expect(screen.getByText("qcore.field.requiredForRun")).toBeInTheDocument();
    await userEvent.type(screen.getByLabelText(/Puissance/), "2,5");
    await userEvent.click(screen.getByRole("button", { name: "qcore.save" }));
    expect(onSave).toHaveBeenCalledWith({ power: 2.5 });
  });

  it("place une erreur 422 sur le champ désigné par loc", async () => {
    const { ApiError } = await import("../api");
    const onSave = vi.fn().mockRejectedValue(new ApiError(422, [
      { loc: ["properties", "power"], msg: "doit être positif", type: "value_error" }]));
    render(<PropertiesForm groups={[{ ...main, fields: [power] }]} properties={{}} onSave={onSave} />);
    await userEvent.type(screen.getByLabelText(/Puissance/), "-1");
    await userEvent.click(screen.getByRole("button", { name: "qcore.save" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("doit être positif");
    expect(screen.getByLabelText(/Puissance/)).toHaveAttribute("aria-invalid", "true");
    expect(screen.getByText("qcore.unsaved")).toBeInTheDocument(); // le brouillon est conservé
  });
});

describe("ComputedFieldInput", () => {
  const resolved = (r: Partial<ResolvedValue>): ResolvedValue => ({
    value: 10, unit: "kW", origin: "computed", missing: [], assumptions: [], diagnostics: [], inputs: {}, ...r,
  });

  it("mode calculé : valeur, unité, origine et paramètres utilisés", () => {
    render(<ComputedFieldInput field={load} value={undefined} onChange={vi.fn()} groups={[main]}
      resolved={resolved({ inputs: { factor: 2 }, assumptions: ["HYP_A"] })} />);
    expect(screen.getByText(/10 kW/)).toBeInTheDocument();
    expect(screen.getByText(/qcore.computed.origin.computed/)).toBeInTheDocument();
    expect(screen.getByText("factor")).toBeInTheDocument();
    expect(screen.getByText("HYP_A")).toBeInTheDocument();
  });

  it("mode calculé : liste des données manquantes, par libellé", () => {
    render(<ComputedFieldInput field={load} value={undefined} onChange={vi.fn()} groups={[main]}
      projectGroups={demoManifest.project_groups}
      resolved={resolved({ value: null, missing: ["power", "project.factor"] })} />);
    expect(screen.getByText("qcore.computed.unavailable")).toBeInTheDocument();
    expect(screen.getByText("Puissance")).toBeInTheDocument();
    expect(screen.getByText(/Facteur/)).toBeInTheDocument();
  });

  it("mode saisi : champ de saisie ; mode ignoré ; retour au calcul = absent", async () => {
    const onChange = vi.fn();
    const { rerender } = render(<ComputedFieldInput field={load} value={{ mode: "entered", value: 3 }}
      onChange={onChange} resolved={resolved({ value: 3, origin: "entered" })} />);
    expect(screen.getByText(/qcore.computed.origin.entered/)).toBeInTheDocument();
    expect(screen.getByDisplayValue("3")).toBeInTheDocument();
    rerender(<ComputedFieldInput field={load} value={{ mode: "ignored" }} onChange={onChange}
      resolved={resolved({ value: 0, origin: "ignored" })} />);
    expect(screen.getByText(/qcore.computed.origin.ignored/)).toBeInTheDocument();
    expect(screen.queryByDisplayValue("3")).toBeNull();
    fireEvent.change(screen.getByLabelText(/qcore.computed.mode/), { target: { value: "computed" } });
    expect(onChange).toHaveBeenLastCalledWith(undefined);
    fireEvent.change(screen.getByLabelText(/qcore.computed.mode/), { target: { value: "entered" } });
    expect(onChange).toHaveBeenLastCalledWith({ mode: "entered" });
  });
});

describe("CollectionEditor", () => {
  it("ajoute, réordonne et retire des lignes", async () => {
    const onChange = vi.fn();
    const rows = [{ qty: 1 }, { qty: 2 }];
    const { rerender } = render(<CollectionEditor field={parts} value={rows} onChange={onChange} />);
    await userEvent.click(screen.getByRole("button", { name: /qcore.collection.add/ }));
    expect(onChange).toHaveBeenLastCalledWith([{ qty: 1 }, { qty: 2 }, {}]);
    await userEvent.click(screen.getAllByRole("button", { name: "qcore.moveDown" })[0]);
    expect(onChange).toHaveBeenLastCalledWith([{ qty: 2 }, { qty: 1 }]);
    await userEvent.click(screen.getAllByRole("button", { name: "qcore.remove" })[1]);
    expect(onChange).toHaveBeenLastCalledWith([{ qty: 1 }]);
    rerender(<CollectionEditor field={parts} value={[{ qty: 1 }]} onChange={onChange} />);
    await userEvent.click(screen.getByRole("button", { name: "qcore.remove" }));
    expect(onChange).toHaveBeenLastCalledWith(undefined); // collection vide = absente
  });
});
