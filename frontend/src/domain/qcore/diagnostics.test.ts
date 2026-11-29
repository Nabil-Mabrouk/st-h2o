// Messages traduits des diagnostics de qcore, avec libellés et noms d'objets.
import { describe, expect, it } from "vitest";
import { diagnosticMessage } from "./diagnostics";
import { demoManifest } from "./testing";
import type { Diagnostic } from "./types";

const t = (key: string, vars?: Record<string, unknown>) => `${key} ${JSON.stringify(vars ?? {})}`;
const inputs = { project: { name: "Étude" }, nodes: [{ id: 3, type: "MACHINE", name: "M2" }] };
const diag = (d: Partial<Diagnostic>): Diagnostic => ({
  code: "X", severity: "error", message: "message du moteur", refs: [], data: {}, ...d,
});

describe("diagnosticMessage", () => {
  it("champ requis : libellé du champ et nom du nœud, pas les identifiants", () => {
    const msg = diagnosticMessage(diag({ code: "MISSING_REQUIRED_FIELD", refs: [{ kind: "node", id: 3, field: "power" }],
      data: { field: "power" } }), demoManifest, inputs, t, "fr");
    expect(msg).toBe('qcore.diag.MISSING_REQUIRED_FIELD {"field":"Puissance","object":"M2"}');
  });

  it("champ calculé incalculable : données manquantes nommées, champs de l'étude compris", () => {
    const msg = diagnosticMessage(diag({ code: "MISSING_INPUT", refs: [{ kind: "node", id: 3, field: "load" }],
      data: { field: "load", missing: ["power", "project.factor"] } }), demoManifest, inputs, t, "fr");
    expect(msg).toContain('"field":"Charge"');
    expect(msg).toContain('"missing":"Puissance, Facteur (qcore.computed.ofProject {})"');
  });

  it("les autres diagnostics gardent le message du moteur", () => {
    expect(diagnosticMessage(diag({ refs: [{ kind: "node", id: 3 }] }), demoManifest, inputs, t, "fr"))
      .toBe("message du moteur");
  });
});
