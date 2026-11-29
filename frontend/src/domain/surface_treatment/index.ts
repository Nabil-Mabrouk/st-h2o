// Enregistrements du domaine dans l'interface générique (§10.1).
// Importé par frontend/src/domain/routes.tsx, racine de composition.
import { formatNumber } from "../qcore/labels";
import { registerDomainComponent, registerFieldWidget, registerStepHint } from "../qcore/registry";
import BathCompositionEditor from "./BathCompositionEditor";
import ResultsReport from "./ResultsReport";
import { text } from "./texts";

export const DOMAIN_ID = "surface_treatment";

registerDomainComponent(DOMAIN_ID, "results", ResultsReport);
registerFieldWidget(DOMAIN_ID, "PROCESS_BATH.components", BathCompositionEditor);

// Aide de la vue SEQUENCES : débit d'entraînement = cadence × entraînement (L/h).
registerStepHint(DOMAIN_ID, ({ sequence, step, lang }) => {
  const rate = sequence.properties.production_rate;
  const own = step.properties.drag_out_override;
  const drag = typeof own === "number" ? own : sequence.properties.drag_out;
  if (typeof rate !== "number" || typeof drag !== "number") return null;
  return text(lang, "dragFlow", { flow: formatNumber(rate * drag, lang) });
});
