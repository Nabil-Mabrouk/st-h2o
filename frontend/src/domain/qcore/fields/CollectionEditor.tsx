// Tableau éditable d'une collection : ajout, retrait, réordonnancement (qcore 7.3).
import { useTranslation } from "react-i18next";
import { useLabel } from "../labels";
import type { CollectionField, Props } from "../types";
import FieldInput from "./FieldInput";

interface Props_ {
  field: CollectionField;
  value: unknown;
  onChange: (value: Props[] | undefined) => void;
  errors?: Record<string, string>;
}

export function asRows(value: unknown): Props[] {
  return Array.isArray(value) ? (value.filter((r) => r && typeof r === "object") as Props[]) : [];
}

/** Retire les clés absentes d'une ligne (absent ≠ zéro, aussi dans une collection). */
export function cleanRow(row: Props): Props {
  return Object.fromEntries(Object.entries(row).filter(([, v]) => v !== undefined && v !== null));
}

export function moveItem<T>(list: T[], from: number, to: number): T[] {
  if (to < 0 || to >= list.length) return list;
  const out = [...list];
  const [x] = out.splice(from, 1);
  out.splice(to, 0, x);
  return out;
}

export default function CollectionEditor({ field, value, onChange, errors }: Props_) {
  const { t } = useTranslation();
  const L = useLabel();
  const rows = asRows(value);
  const max = field.max_items ?? 50;
  const set = (next: Props[]) => onChange(next.length ? next.map(cleanRow) : undefined);

  return (
    <div className="qc-collection">
      <table className="qc-table">
        <thead>
          <tr>
            <th scope="col">#</th>
            {field.fields.map((f) => (
              <th key={f.id} scope="col">
                {L(f.label)}
                {"unit" in f && f.unit ? ` (${f.unit})` : ""}
              </th>
            ))}
            <th scope="col">
              <span className="sr-only">{t("qcore.actions")}</span>
            </th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={i}>
              <td>{i + 1}</td>
              {field.fields.map((f) => (
                <td key={f.id}>
                  <FieldInput
                    field={f}
                    compact
                    label={`${L(f.label)} ${i + 1}`}
                    value={row[f.id]}
                    error={errors?.[`${i}.${f.id}`]}
                    onChange={(v) => set(rows.map((r, j) => (j === i ? { ...r, [f.id]: v } : r)))}
                  />
                </td>
              ))}
              <td className="qc-row-actions">
                <button type="button" aria-label={t("qcore.moveUp")} disabled={i === 0}
                  onClick={() => set(moveItem(rows, i, i - 1))}>↑</button>
                <button type="button" aria-label={t("qcore.moveDown")} disabled={i === rows.length - 1}
                  onClick={() => set(moveItem(rows, i, i + 1))}>↓</button>
                <button type="button" aria-label={t("qcore.remove")}
                  onClick={() => set(rows.filter((_, j) => j !== i))}>✕</button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {rows.length === 0 && <p className="qc-muted">{t("qcore.collection.empty")}</p>}
      <button type="button" className="qc-btn qc-btn-light" disabled={rows.length >= max}
        onClick={() => onChange([...rows.map(cleanRow), {}])}>
        + {t("qcore.collection.add")}
      </button>
    </div>
  );
}
