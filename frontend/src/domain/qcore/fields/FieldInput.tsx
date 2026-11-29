// Choisit le composant d'un champ selon field.type (qcore 7.3).
import { useId } from "react";
import { useTranslation } from "react-i18next";
import { useFieldEnv } from "../context";
import { useLabel } from "../labels";
import { fieldWidget } from "../registry";
import type { FieldDefinition, FieldGroup, QcNode, ResolvedValue } from "../types";
import CollectionEditor from "./CollectionEditor";
import ComputedFieldInput, { type ComputedStored } from "./ComputedFieldInput";
import { LibraryPicker, NodePicker, NumberInput, Select, TextInput, Toggle } from "./inputs";

export interface FieldInputProps {
  field: FieldDefinition;
  value: unknown;
  onChange: (value: unknown) => void;
  error?: string;
  /** Erreurs des lignes d'une collection, indexées `ligne.champ`. */
  errors?: Record<string, string>;
  /** Libellé accessible ; en mode compact il n'est pas affiché. */
  label?: string;
  compact?: boolean;
  /** Pour les champs calculés. */
  resolved?: ResolvedValue;
  groups?: FieldGroup[];
  dirty?: boolean;
  /** `<TYPE>.<champ>` : clé d'un widget enregistré par le domaine. */
  widgetKey?: string;
  node?: QcNode;
  highlight?: boolean;
}

function isEmpty(v: unknown): boolean {
  return v === undefined || v === null || (Array.isArray(v) && v.length === 0);
}

export function Control({ field, value, onChange, id, invalid, compact, resolved, groups, dirty, errors, widgetKey,
  node }: FieldInputProps & { id?: string; invalid?: boolean }) {
  const env = useFieldEnv();
  const Widget = widgetKey ? fieldWidget(env.domainId, widgetKey) : undefined;
  if (Widget && field.type === "collection") {
    return <Widget field={field} value={value} onChange={onChange} domainId={env.domainId} node={node} errors={errors} />;
  }
  switch (field.type) {
    case "quantity":
    case "number":
      return <NumberInput field={field} id={id} invalid={invalid} compact={compact}
        value={typeof value === "number" ? value : undefined} onChange={onChange} />;
    case "string":
      return <TextInput field={field} id={id} invalid={invalid}
        value={typeof value === "string" ? value : undefined} onChange={onChange} />;
    case "boolean":
      return <Toggle field={field} id={id} invalid={invalid}
        value={typeof value === "boolean" ? value : undefined} onChange={onChange} />;
    case "select":
      return <Select field={field} id={id} invalid={invalid} compact={compact}
        value={typeof value === "string" ? value : undefined} onChange={onChange} />;
    case "library_ref":
      return <LibraryPicker field={field} id={id} invalid={invalid}
        value={typeof value === "number" ? value : undefined} onChange={onChange} />;
    case "node_ref":
      return <NodePicker field={field} id={id} invalid={invalid}
        value={typeof value === "number" ? value : undefined} onChange={onChange} />;
    case "collection":
      return <CollectionEditor field={field} value={value} onChange={onChange} errors={errors} />;
    case "computed":
      return <ComputedFieldInput field={field} id={id} invalid={invalid} compact={compact} value={value}
        onChange={(v: ComputedStored | undefined) => onChange(v)} resolved={resolved} groups={groups}
        projectGroups={env.manifest?.project_groups} dirty={dirty} />;
  }
}

export default function FieldInput(props: FieldInputProps) {
  const { t } = useTranslation();
  const L = useLabel();
  const id = useId();
  const { field, value, error, compact, label, highlight } = props;
  const errId = `${id}-err`;
  const missingRequired = field.required && isEmpty(value);
  const control = <Control {...props} id={id} invalid={!!error} />;
  if (compact) {
    return (
      <span className="qc-cell" aria-label={label ?? L(field.label)}>
        {control}
        {error && <span className="qc-err" role="alert">{error}</span>}
      </span>
    );
  }
  return (
    <div className={`qc-field${highlight ? " qc-field-highlight" : ""}`} data-field={field.id}>
      <label htmlFor={id} className="qc-label">
        {label ?? L(field.label)}
        {field.required && <span className="qc-req" aria-hidden="true"> *</span>}
      </label>
      <div className="qc-control" aria-describedby={error ? errId : undefined}>
        {control}
      </div>
      {field.help && <p className="qc-help">{L(field.help)}</p>}
      {missingRequired && <p className="qc-warn">{t("qcore.field.requiredForRun")}</p>}
      {error && (
        <p id={errId} className="qc-err" role="alert">
          {error}
        </p>
      )}
    </div>
  );
}
