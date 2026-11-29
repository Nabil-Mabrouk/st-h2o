// Composants d'un bain (§10.2). La base choisie détermine si l'on choisit un
// produit ou une espèce. La conversion en espèces vient du dernier run
// (concentrations « consigne » de la cuve) : l'interface ne refait pas le calcul.
import { useTranslation } from "react-i18next";
import { useFieldEnv } from "../qcore/context";
import { asRows, cleanRow, moveItem } from "../qcore/fields/CollectionEditor";
import { LibraryPicker, NumberInput } from "../qcore/fields/inputs";
import { formatNumber, useLabel } from "../qcore/labels";
import type { FieldWidgetProps } from "../qcore/registry";
import type { LibraryRefField, NumberField, Props, SelectField } from "../qcore/types";
import { text } from "./texts";

const PRODUCT_BASES = ["G_PER_L_PRODUCT", "ML_PER_L_PRODUCT"];

export function usesProduct(basis: unknown): boolean {
  return typeof basis === "string" && PRODUCT_BASES.includes(basis);
}

interface Concentration {
  value: number | null;
  origin: string;
}

export default function BathCompositionEditor({ field, value, onChange, node, errors }: FieldWidgetProps) {
  const { i18n } = useTranslation();
  const lang = i18n?.language ?? "fr";
  const L = useLabel();
  const { lastRun } = useFieldEnv();
  const sub = Object.fromEntries(field.fields.map((f) => [f.id, f]));
  const basisField = sub.basis as SelectField;
  const productField = sub.product as LibraryRefField;
  const ionField = sub.ion as LibraryRefField;
  const valueField = sub.value as NumberField;
  const rows = asRows(value);
  const set = (next: Props[]) => onChange(next.length ? next.map(cleanRow) : undefined);
  const update = (i: number, patch: Props) => set(rows.map((r, j) => (j === i ? { ...r, ...patch } : r)));

  const tanks = (lastRun?.result.results?.tanks ?? []) as { node_id: number; concentrations: Record<string, Concentration> }[];
  const tank = node ? tanks.find((x) => x.node_id === node.id) : undefined;
  const fixed = tank ? Object.entries(tank.concentrations).filter(([, c]) => c.origin === "fixed" && c.value !== null) : [];

  return (
    <div className="qc-collection">
      <table className="qc-table">
        <thead>
          <tr>
            <th scope="col">{text(lang, "basis")}</th>
            <th scope="col">{text(lang, "product")} / {text(lang, "species")}</th>
            <th scope="col">{text(lang, "setpoint")}</th>
            <th scope="col"><span className="sr-only">actions</span></th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => {
            const product = usesProduct(r.basis);
            const err = (k: string) => errors?.[`${i}.${k}`];
            return (
              <tr key={i}>
                <td>
                  <select className="qc-input" aria-label={`${text(lang, "basis")} ${i + 1}`} value={String(r.basis ?? "")}
                    onChange={(e) => {
                      const basis = e.target.value || undefined;
                      // Changer de base change le sélecteur : on retire la référence devenue sans objet.
                      update(i, usesProduct(basis) ? { basis, ion: undefined } : { basis, product: undefined });
                    }}>
                    <option value="">—</option>
                    {basisField.options.map((o) => <option key={o.value} value={o.value}>{L(o.label)}</option>)}
                  </select>
                  {err("basis") && <span className="qc-err" role="alert">{err("basis")}</span>}
                </td>
                <td>
                  <span className="qc-cell" aria-label={`${product ? text(lang, "product") : text(lang, "species")} ${i + 1}`}>
                    {r.basis === undefined ? (
                      <span className="qc-muted qc-small">{text(lang, "chooseBasis")}</span>
                    ) : product ? (
                      <LibraryPicker field={productField} value={typeof r.product === "number" ? r.product : undefined}
                        onChange={(v) => update(i, { product: v })} invalid={!!err("product")} />
                    ) : (
                      <LibraryPicker field={ionField} value={typeof r.ion === "number" ? r.ion : undefined}
                        onChange={(v) => update(i, { ion: v })} invalid={!!err("ion")} />
                    )}
                  </span>
                  {(err("product") || err("ion")) && <span className="qc-err" role="alert">{err("product") ?? err("ion")}</span>}
                </td>
                <td>
                  <span className="qc-cell" aria-label={`${text(lang, "setpoint")} ${i + 1}`}>
                    <NumberInput field={valueField} compact value={typeof r.value === "number" ? r.value : undefined}
                      onChange={(v) => update(i, { value: v })} invalid={!!err("value")} />
                  </span>
                </td>
                <td className="qc-row-actions">
                  <button type="button" aria-label="↑" disabled={i === 0} onClick={() => set(moveItem(rows, i, i - 1))}>↑</button>
                  <button type="button" aria-label="✕" onClick={() => set(rows.filter((_, j) => j !== i))}>✕</button>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
      {rows.length === 0 && <p className="qc-warn">{text(lang, "noComponent")}</p>}
      <button type="button" className="qc-btn qc-btn-light"
        onClick={() => onChange([...rows.map(cleanRow), {}])}>
        + {text(lang, "addComponent")}
      </button>
      <p className="qc-small qc-muted" aria-live="polite">
        {fixed.length > 0
          ? `${text(lang, "conversion")} : ${fixed.map(([k, c]) => `${k} ${formatNumber(c.value, lang)} g/L`).join(" · ")}`
          : text(lang, "conversionNone")}
      </p>
    </div>
  );
}
