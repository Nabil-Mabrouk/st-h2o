// Rapport de résultats du domaine (§10.2). Unités dans les en-têtes ; arrondi
// d'affichage à 4 chiffres significatifs, valeur complète au survol.
import { useTranslation } from "react-i18next";
import { formatNumber } from "../qcore/labels";
import type { ResultsProps } from "../qcore/registry";
import { text, type TextKey } from "./texts";

interface Flow { id: string; kind: string; flow: number }
interface Conc { value: number | null; origin: string }
interface Tank {
  node_id: number; name: string; type: string;
  inflows: Flow[]; outflows: Flow[];
  evaporation: { value: number; origin: string | null };
  concentrations: Record<string, Conc>;
}
interface Bath {
  node_id: number; name: string;
  chemical_demand: Record<string, number>;
  product_demand: Record<string, { product_id: number; product_key: string; value: number }>;
}
interface Network {
  node_id: number; name: string; category: string; flow: number;
  mass_flux: Record<string, number>; mean_concentration: Record<string, number>;
  equivalents: { cations: number; anions: number };
}
interface Dump { edge_id: number; source: number; network: number; annual_volume: number; mean_flow: number;
  annual_mass: Record<string, number> }
interface Totals { makeup: number; evaporation: number; to_networks: number; pieces_out: number;
  annual?: Record<string, number> }
export interface StResults {
  species: { id: number; key: string }[];
  tanks: Tank[]; baths: Bath[]; networks: Network[];
  pieces_out: { flow: number; mass_flux: Record<string, number> };
  dumps: Dump[]; totals: Totals;
}

function N({ v, lang }: { v: number | null | undefined; lang: string }) {
  return <span title={v == null ? undefined : String(v)}>{formatNumber(v, lang)}</span>;
}

const FLOW_KINDS = ["MAKEUP", "DRAG_OUT", "OVERFLOW", "TRANSFER", "EVAPORATION"] as const;

/** Libellé traduit d'un type de flux du moteur (code brut si inconnu). */
export function flowLabel(lang: string, kind: string): string {
  return (FLOW_KINDS as readonly string[]).includes(kind) ? text(lang, `flow_${kind}` as TextKey) : kind;
}

function byKind(flows: Flow[]): [string, number][] {
  const m = new Map<string, number>();
  for (const f of flows) m.set(f.kind, (m.get(f.kind) ?? 0) + f.flow);
  return [...m.entries()];
}

export default function ResultsReport({ result, run }: ResultsProps) {
  const { i18n } = useTranslation();
  const lang = i18n?.language ?? "fr";
  const T = (k: TextKey) => text(lang, k);
  const r = result.results as unknown as StResults;
  const species = r.species.map((s) => s.key);
  const inputs = (run?.inputs ?? {}) as { project?: { properties?: Record<string, unknown> } };
  const hours = inputs.project?.properties?.operating_hours_per_year;
  const h = typeof hours === "number" ? hours : null;
  const nameOf = (id: number) => r.tanks.find((t) => t.node_id === id)?.name
    ?? r.networks.find((n) => n.node_id === id)?.name ?? `#${id}`;
  const origin = (o: string | null) => (o ? T(o as TextKey) || o : "");

  return (
    <div className="qc-stack st-report">
      <section aria-labelledby="st-tanks">
        <h3 id="st-tanks" className="qc-h3">{T("tanksTitle")}</h3>
        <div className="qc-scroll">
          <table className="qc-table">
            <thead>
              <tr>
                <th scope="col">{T("tank")}</th>
                <th scope="col">{T("inflows")}</th>
                <th scope="col">{T("outflows")}</th>
                <th scope="col">{T("evaporation")}</th>
                {species.map((s) => <th key={s} scope="col">{s} (g/L)</th>)}
              </tr>
            </thead>
            <tbody>
              {r.tanks.map((t) => (
                <tr key={t.node_id}>
                  <th scope="row">{t.name}</th>
                  <td>{byKind(t.inflows).map(([k, v]) => <div key={k}>{flowLabel(lang, k)} <N v={v} lang={lang} /></div>)}</td>
                  <td>{byKind(t.outflows).map(([k, v]) => <div key={k}>{flowLabel(lang, k)} <N v={v} lang={lang} /></div>)}</td>
                  <td><N v={t.evaporation.value} lang={lang} /> <span className="qc-muted qc-small">{origin(t.evaporation.origin)}</span></td>
                  {species.map((s) => {
                    const c = t.concentrations[s];
                    return (
                      <td key={s} className="qc-num-cell">
                        {c ? <><N v={c.value} lang={lang} /> <span className="qc-muted qc-small">{origin(c.origin)}</span></> : "—"}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section aria-labelledby="st-baths">
        <h3 id="st-baths" className="qc-h3">{T("bathsTitle")}</h3>
        <table className="qc-table">
          <thead>
            <tr>
              <th scope="col">{T("bath")}</th>
              <th scope="col">{T("species")}</th>
              <th scope="col">{T("demandHour")}</th>
              {h !== null && <th scope="col">{T("demandYear")}</th>}
              <th scope="col">{T("productDemand")} (g/h)</th>
            </tr>
          </thead>
          <tbody>
            {r.baths.flatMap((b) => Object.entries(b.chemical_demand).map(([s, v], i) => (
              <tr key={`${b.node_id}-${s}`}>
                {i === 0 ? <th scope="row" rowSpan={Object.keys(b.chemical_demand).length}>{b.name}</th> : null}
                <td>{s}</td>
                <td className="qc-num-cell"><N v={v} lang={lang} /></td>
                {h !== null && <td className="qc-num-cell"><N v={v * h} lang={lang} /></td>}
                <td>{b.product_demand[s] ? <>{b.product_demand[s].product_key} <N v={b.product_demand[s].value} lang={lang} /></> : "—"}</td>
              </tr>
            )))}
          </tbody>
        </table>
      </section>

      <section aria-labelledby="st-networks">
        <h3 id="st-networks" className="qc-h3">{T("networksTitle")}</h3>
        <div className="qc-scroll">
          <table className="qc-table">
            <thead>
              <tr>
                <th scope="col">{T("network")}</th>
                <th scope="col">{T("flow")}</th>
                {species.map((s) => <th key={s} scope="col">{s} : {T("massFlux")} / {T("meanConcentration")}</th>)}
                <th scope="col">{T("equivalents")}</th>
              </tr>
            </thead>
            <tbody>
              {r.networks.map((n) => (
                <tr key={n.node_id}>
                  <th scope="row">{n.name}</th>
                  <td className="qc-num-cell"><N v={n.flow} lang={lang} /></td>
                  {species.map((s) => (
                    <td key={s} className="qc-num-cell">
                      <N v={n.mass_flux[s]} lang={lang} /> / <N v={n.mean_concentration[s]} lang={lang} />
                    </td>
                  ))}
                  <td>{T("cations")} <N v={n.equivalents.cations} lang={lang} /> · {T("anions")} <N v={n.equivalents.anions} lang={lang} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section aria-labelledby="st-pieces">
        <h3 id="st-pieces" className="qc-h3">{T("piecesTitle")}</h3>
        <p>
          {T("flow")} : <N v={r.pieces_out.flow} lang={lang} />
          {Object.entries(r.pieces_out.mass_flux).map(([s, v]) => <span key={s}> · {s} <N v={v} lang={lang} /> g/h</span>)}
        </p>
      </section>

      <section aria-labelledby="st-dumps">
        <h3 id="st-dumps" className="qc-h3">{T("dumpsTitle")}</h3>
        {r.dumps.length === 0 ? <p className="qc-muted">{T("noDumps")}</p> : (
          <table className="qc-table">
            <thead>
              <tr>
                <th scope="col">{T("tank")}</th>
                <th scope="col">{T("network")}</th>
                <th scope="col">{T("annualVolume")}</th>
                {species.map((s) => <th key={s} scope="col">{s} — {T("annualMass")}</th>)}
              </tr>
            </thead>
            <tbody>
              {r.dumps.map((d) => (
                <tr key={d.edge_id}>
                  <th scope="row">{nameOf(d.source)}</th>
                  <td>{nameOf(d.network)}</td>
                  <td className="qc-num-cell"><N v={d.annual_volume} lang={lang} /></td>
                  {species.map((s) => <td key={s} className="qc-num-cell"><N v={d.annual_mass[s]} lang={lang} /></td>)}
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>

      <section aria-labelledby="st-totals">
        <h3 id="st-totals" className="qc-h3">{T("totalsTitle")}</h3>
        <table className="qc-table">
          <thead>
            <tr>
              <th scope="col" />
              <th scope="col">{T("perHour")}</th>
              {r.totals.annual && <th scope="col">{T("perYear")}</th>}
            </tr>
          </thead>
          <tbody>
            {(["makeup", "evaporation", "to_networks", "pieces_out"] as const).map((k) => (
              <tr key={k}>
                <th scope="row">{T(({ makeup: "makeup", evaporation: "evaporationTotal", to_networks: "toNetworks",
                  pieces_out: "piecesOut" } as const)[k])}</th>
                <td className="qc-num-cell"><N v={r.totals[k]} lang={lang} /></td>
                {r.totals.annual && <td className="qc-num-cell"><N v={r.totals.annual[k]} lang={lang} /></td>}
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}
