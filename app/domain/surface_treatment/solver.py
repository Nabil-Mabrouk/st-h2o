"""Solveur du domaine traitement de surface (§9.0, §9.5 à §9.11).

Enchaînement : exigences du domaine → chimie → flux → bilan hydraulique
(`balance`) → bilan matière par espèce (`transport`) → interprétation.
"""

from __future__ import annotations

from typing import Any

from app.domain.qcore import results
from app.domain.qcore.computed import resolved_notes, unresolved_inputs
from app.domain.qcore.execution import check_required
from app.domain.qcore.graph import ProjectModel
from app.domain.qcore.results import Check, Diagnostic, Ref, RunResult

from .chemistry import BathChemistry, Species, bath_chemistry, species_of
from .compile import ATMOSPHERE, PIECES_OUT, Flow, compile_network, key
from .hydraulics import REL_TOL, solve_hydraulics
from .manifest import MANIFEST, TANK_TYPES
from .mass_balance import solve_species

UNITS = {"flow": "L/h", "concentration": "g/L", "mass_flux": "g/h", "annual_volume": "L/an",
         "annual_mass": "g/an", "equivalents": "eq/h"}


def _merge(diags: list[Diagnostic]) -> list[Diagnostic]:
    """Regroupe les diagnostics de même code et même message, en réunissant leurs refs."""
    out: dict[tuple[str, str], Diagnostic] = {}
    for d in diags:
        k = (d.code, d.message)
        if k in out:
            refs = out[k].refs + [r for r in d.refs if r not in out[k].refs]
            out[k] = out[k].model_copy(update={"refs": refs})
        else:
            out[k] = d
    return list(out.values())


def _blocking(diags: list[Diagnostic]) -> bool:
    return any(d.severity == "error" for d in diags)


def _endpoint(model_keys: set[str], k: str) -> dict[str, Any]:
    return {"kind": "node", "id": int(k)} if k in model_keys else {"kind": "boundary", "id": k}


def _requirements(model: ProjectModel) -> list[Diagnostic]:
    """Exigences conditionnelles du domaine (§9.10)."""
    out: list[Diagnostic] = []
    if not any(seq.steps for seq in model.sequences):
        out.append(results.error("NO_SEQUENCE", "incomplete",
                                 "Aucune gamme avec au moins une étape : rien ne relie les bacs.",
                                 [Ref(kind="project", id=model.project.id)]))
    dumps = model.edges_of_type("DUMP")
    if dumps and model.project.properties.get("operating_hours_per_year") is None:
        out.append(results.error("MISSING_REQUIRED_FIELD", "incomplete",
                                 "Une vidange existe : les heures de production par an sont requises.",
                                 [Ref(kind="project", id=model.project.id, field="operating_hours_per_year")],
                                 field="operating_hours_per_year"))
    for e in dumps:
        tank = model.node(e.source_id)
        if tank.properties.get("volume") is None:
            out.append(results.error("MISSING_REQUIRED_FIELD", "incomplete",
                                     f"{tank.name} est vidangé : son volume utile est requis.",
                                     [Ref(kind="node", id=tank.id, field="volume"), Ref(kind="edge", id=e.id)],
                                     field="volume"))
    for e in model.edges_of_type("MAKEUP", "TRANSFER"):
        if e.properties.get("mode") == "FIXED" and e.properties.get("flow") is None:
            out.append(results.error("MISSING_REQUIRED_FIELD", "incomplete",
                                     f"Liaison {e.type} à débit fixé sans débit.",
                                     [Ref(kind="edge", id=e.id, field="flow")], field="flow"))
    return out


def _tracked_species(model: ProjectModel, chem: dict[int, BathChemistry]) -> tuple[
        list[Species], list[Diagnostic], list[Diagnostic]]:
    diags: list[Diagnostic] = []
    assumptions: list[Diagnostic] = []
    declared = model.project.properties.get("tracked_species") or []
    if declared:
        ids = [line.get("ion") for line in declared]
    else:
        ids = sorted({sid for c in chem.values() for sid in c.setpoints})
        if ids:
            assumptions.append(results.info(
                "DEFAULT_TRACKED_SPECIES",
                "Espèces suivies non précisées : toutes les espèces conservatives des bains sont calculées.",
                [Ref(kind="project", id=model.project.id, field="tracked_species")],
            ))
    species: list[Species] = []
    seen: set[int] = set()
    for sid in ids:
        if not isinstance(sid, int) or sid in seen:
            continue
        seen.add(sid)
        try:
            item = model.library_item(sid)
        except KeyError:
            continue
        sp = species_of(item)
        if not sp.conservative:
            diags.append(results.warning(
                "NON_CONSERVATIVE_SPECIES_SKIPPED",
                f"{sp.key} n'est pas conservative et n'entre pas dans le bilan.",
                [Ref(kind="library_item", id=sp.id)], species=sp.key))
            continue
        species.append(sp)
    if not species:
        diags.append(results.error("NO_TRACKED_SPECIES", "incomplete", "Aucune espèce conservative à calculer.",
                                   [Ref(kind="project", id=model.project.id, field="tracked_species")]))
    return sorted(species, key=lambda s: (s.key, s.id)), diags, assumptions


def _water_quality(model: ProjectModel, species: list[Species]) -> tuple[dict[str, dict[int, float]],
                                                                          list[Diagnostic]]:
    quality: dict[str, dict[int, float]] = {}
    assumed: list[Ref] = []
    for src in model.nodes_of_type("WATER_SOURCE"):
        given = {line.get("ion"): float(line["concentration"]) for line in src.properties.get("quality") or []
                 if line.get("concentration") is not None}
        q = {}
        for sp in species:
            if sp.id in given:
                q[sp.id] = given[sp.id]
            else:
                q[sp.id] = 0.0
                if Ref(kind="node", id=src.id) not in assumed:
                    assumed.append(Ref(kind="node", id=src.id))
        quality[key(src.id)] = q
    notes = [results.info("ASSUMED_CLEAN_WATER",
                          "Teneur de l'eau d'appoint non renseignée pour une espèce suivie : 0 g/L.",
                          assumed)] if assumed else []
    return quality, notes


def solve(model: ProjectModel) -> RunResult:
    # 1. Exigences : toutes les lacunes de saisie de l'étape sont collectées.
    diags = check_required(model, MANIFEST) + unresolved_inputs(model) + _requirements(model)
    assumptions: list[Diagnostic] = []
    baths = model.nodes_of_type("PROCESS_BATH")
    if not _blocking(diags):
        chem = {b.id: bath_chemistry(model, b) for b in baths}
        for c in chem.values():
            diags += c.diagnostics
            assumptions += c.assumptions
        species, sp_diags, sp_assumptions = _tracked_species(model, chem)
        diags += sp_diags
        assumptions += sp_assumptions
    if _blocking(diags):
        return results.build_result(_merge(diags), assumptions=_merge(assumptions))

    # 2. Champs calculés (évaporation) : avertissements et hypothèses.
    notes, computed_assumptions = resolved_notes(model)
    diags += notes
    assumptions += computed_assumptions
    for b in baths:
        rv = model.resolved_value(b.id, "evaporation")
        if rv is not None and rv.origin == "ignored":
            diags.append(results.warning("FIELD_IGNORED",
                                         f"L'évaporation du bain {b.name} est ignorée : le bilan la suppose nulle.",
                                         [Ref(kind="node", id=b.id, field="evaporation")], field="evaporation"))

    # 3. Flux et cohérence des régulations de niveau.
    net = compile_network(model)
    diags += net.diagnostics
    if _blocking(diags):
        return results.build_result(_merge(diags), assumptions=_merge(assumptions))
    if model.sequences:
        assumptions.append(results.info("ASSUMED_DRY_PARTS_IN",
                                        "Les pièces entrent sèches dans la première étape de chaque gamme.",
                                        [Ref(kind="sequence", id=s.id) for s in model.sequences if s.steps]))

    # 4. Bilan hydraulique.
    bal = solve_hydraulics(model, net)
    diags += bal.diagnostics
    checks: list[Check] = list(bal.checks)
    if not bal.ok:
        return results.build_result(_merge(diags), assumptions=_merge(assumptions), checks=checks)
    rates = bal.rates

    # 5. Bilan matière, espèce par espèce.
    quality, water_notes = _water_quality(model, species)
    assumptions += water_notes
    values: dict[int, dict[str, float | None]] = {}
    fixed_of: dict[int, set[str]] = {}
    fluxes: dict[int, dict[str, float]] = {}
    imbalance: dict[int, dict[str, float]] = {}
    failed = False
    for sp in species:
        fixed = {key(b.id): chem[b.id].setpoints[sp.id] for b in baths if sp.id in chem[b.id].setpoints}
        fixed.update({k: q[sp.id] for k, q in quality.items()})
        tr = solve_species(model, net, rates, sp, fixed)
        diags += tr.diagnostics
        checks += tr.checks
        if not tr.ok:
            failed = True
            continue
        values[sp.id] = tr.values
        fixed_of[sp.id] = set(fixed)
        fluxes[sp.id] = tr.fluxes
        imbalance[sp.id] = tr.imbalance
    if failed:
        return results.build_result(_merge(diags), assumptions=_merge(assumptions), checks=checks)

    # 6. Interprétation.
    out, more_diags, more_assumptions = _interpret(model, net, rates, species, chem, values, fixed_of, fluxes,
                                                   imbalance, quality)
    diags += more_diags
    assumptions += more_assumptions
    return results.build_result(_merge(diags), assumptions=_merge(assumptions), checks=checks, results=out)


def _interpret(model, net, rates, species, chem, values, fixed_of, fluxes, imbalance, quality):
    diags: list[Diagnostic] = []
    assumptions: list[Diagnostic] = []
    node_keys = {key(n.id) for n in model.nodes}
    tank_nodes = model.nodes_of_type(*TANK_TYPES)
    sp_by_id = {sp.id: sp for sp in species}

    def mass_flux(f: Flow) -> dict[str, float]:
        if not f.carries:
            return {}
        out = {}
        for sp in species:
            if f.src in quality:
                out[sp.key] = rates[f.id] * quality[f.src][sp.id]
            elif f.id in fluxes[sp.id]:
                out[sp.key] = fluxes[sp.id][f.id]
        return out

    flows_out = []
    for f in net.flows:
        flows_out.append({"id": f.id, "kind": f.kind, "source": _endpoint(node_keys, f.src),
                          "target": _endpoint(node_keys, f.dst), "flow": rates[f.id], "mass_flux": mass_flux(f),
                          "origin": f.origin})
    by_id = {f["id"]: f for f in flows_out}

    tanks = []
    for n in tank_nodes:
        k = key(n.id)
        rv = model.resolved_value(n.id, "evaporation")
        conc = {}
        for sp in species:
            v = values[sp.id].get(k)
            origin = "fixed" if k in fixed_of[sp.id] else ("computed" if v is not None else "undetermined")
            conc[sp.key] = {"value": v, "origin": origin}
        tanks.append({
            "node_id": n.id, "name": n.name, "type": n.type,
            "inflows": [{"id": f.id, "kind": f.kind, "source": _endpoint(node_keys, f.src), "flow": rates[f.id]}
                        for f in net.flows if f.dst == k],
            "outflows": [{"id": f.id, "kind": f.kind, "target": _endpoint(node_keys, f.dst), "flow": rates[f.id]}
                         for f in net.flows if f.src == k],
            "evaporation": {"value": rv.value if rv else 0.0, "origin": rv.origin if rv else None},
            "concentrations": conc,
        })

    baths_out = []
    for b in model.nodes_of_type("PROCESS_BATH"):
        k = key(b.id)
        demand, product_demand = {}, {}
        for sid in chem[b.id].setpoints:
            if sid not in sp_by_id:
                continue
            sp = sp_by_id[sid]
            w = imbalance[sid].get(k, 0.0)
            scale = max(1.0, sum(abs(x) for x in fluxes[sid].values()))
            if abs(w) <= REL_TOL * scale:
                w = 0.0
            demand[sp.key] = w
            if w < 0:
                diags.append(results.warning(
                    "BATH_ENRICHMENT",
                    f"Le bain {b.name} s'enrichirait en {sp.key} de {-w:.6g} g/h au-delà de sa consigne, "
                    "sans purge ni traitement.",
                    [Ref(kind="node", id=b.id, field="components")], species=sp.key, value=w))
            lines = chem[b.id].product_lines.get(sid, [])
            if len(lines) == 1 and not chem[b.id].ion_lines.get(sid):
                c = lines[0]
                product_demand[sp.key] = {
                    "product_id": c.product_id, "product_key": c.product_key,
                    "value": w * c.product_molar_mass / (c.nu * sp.molar_mass) / c.purity,
                }
        baths_out.append({"node_id": b.id, "name": b.name, "chemical_demand": demand,
                          "product_demand": product_demand})

    def collect(dst_key: str) -> tuple[float, dict[str, float]]:
        flow, mass = 0.0, {sp.key: 0.0 for sp in species}
        for f in net.flows:
            if f.dst == dst_key:
                flow += rates[f.id]
                for s, m in by_id[f.id]["mass_flux"].items():
                    mass[s] += m
        return flow, mass

    networks = []
    for n in model.nodes_of_type("NETWORK"):
        flow, mass = collect(key(n.id))
        eq_c = sum(mass[sp.key] / sp.molar_mass * abs(sp.charge) for sp in species if sp.charge > 0)
        eq_a = sum(mass[sp.key] / sp.molar_mass * abs(sp.charge) for sp in species if sp.charge < 0)
        networks.append({
            "node_id": n.id, "name": n.name, "category": n.properties.get("category"), "flow": flow,
            "mass_flux": mass,
            "mean_concentration": {s: m / flow for s, m in mass.items()} if flow > 0 else {},
            "equivalents": {"cations": eq_c, "anions": eq_a},
        })

    p_flow, p_mass = collect(PIECES_OUT)

    hours = model.project.properties.get("operating_hours_per_year")
    dumps = []
    for e in model.edges_of_type("DUMP"):
        tank = model.node(e.source_id)
        v_a = float(tank.properties["volume"]) * float(e.properties["volume_fraction"]) * float(
            e.properties["frequency"])
        masses = {}
        for sp in species:
            c = values[sp.id].get(key(tank.id))
            if c is not None:
                masses[sp.key] = v_a * c
        dumps.append({"edge_id": e.id, "source": tank.id, "network": e.target_id, "annual_volume": v_a,
                      "mean_flow": v_a / float(hours), "annual_mass": masses})
    if dumps:
        assumptions.append(results.info("DUMP_AT_STEADY_STATE",
                                        "Les vidanges sont évaluées à la concentration du régime établi.",
                                        [Ref(kind="edge", id=d["edge_id"]) for d in dumps]))

    water_keys = {key(n.id) for n in model.nodes_of_type("WATER_SOURCE")}
    net_keys = {key(n.id) for n in model.nodes_of_type("NETWORK")}
    makeup = sum(rates[f.id] for f in net.flows if f.src in water_keys)
    evap = sum(rates[f.id] for f in net.flows if f.dst == ATMOSPHERE)
    to_net = sum(rates[f.id] for f in net.flows if f.dst in net_keys)
    totals: dict[str, Any] = {"makeup": makeup, "evaporation": evap, "to_networks": to_net, "pieces_out": p_flow}
    if hours is not None:
        h = float(hours)
        evap_annual = extra = 0.0
        for n in tank_nodes:
            rv = model.resolved_value(n.id, "evaporation")
            e_h = rv.value if rv and rv.value else 0.0
            heated = n.properties.get("heated_hours_per_year")
            heated = h if heated is None else float(heated)
            evap_annual += e_h * heated
            extra += e_h * max(0.0, heated - h)
        totals["annual"] = {
            "makeup": makeup * h + extra,
            "evaporation": evap_annual,
            "to_networks": to_net * h + sum(d["annual_volume"] for d in dumps),
            "pieces_out": p_flow * h,
        }

    out = {
        "units": UNITS,
        "species": [{"id": sp.id, "key": sp.key, "charge": sp.charge, "molar_mass": sp.molar_mass}
                    for sp in species],
        "tanks": tanks,
        "flows": flows_out,
        "baths": baths_out,
        "networks": networks,
        "pieces_out": {"flow": p_flow, "mass_flux": p_mass},
        "dumps": dumps,
        "totals": totals,
    }
    return out, diags, assumptions
