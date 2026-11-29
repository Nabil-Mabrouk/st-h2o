"""Évaporation d'une cuve : corrélation de Carrier / ASHRAE (§9.8, D-10).

Fonction de champ calculé, résolue par qcore : la même valeur sert
l'inspecteur et le calcul.
"""

from __future__ import annotations

from app.domain.qcore import results
from app.domain.qcore.computed import ComputedContext, ComputedResult

# Paramètres provisoires, à caler (§9.8). Reportés dans `inputs`.
AIR_VELOCITY = {"NONE": 0.1, "LATERAL_EXHAUST": 0.5, "PUSH_PULL": 1.0}  # m/s
AGITATION_FACTOR = {"NONE": 1.0, "AIR": 1.5, "MECHANICAL": 1.0}
COVER_FACTOR = 0.1
VALID_RANGE = (1.0, 99.0)  # °C, domaine de l'équation d'Antoine retenue


def p_sat(t: float) -> float:
    """Pression de vapeur saturante de l'eau (kPa), Antoine, 1 à 100 °C."""
    return 0.133322 * 10 ** (8.07131 - 1730.63 / (233.426 + t))


def latent_heat(t: float) -> float:
    """Chaleur latente de vaporisation (kJ/kg)."""
    return 2501.0 - 2.361 * t


def evaporation(ctx: ComputedContext) -> ComputedResult:
    assumptions: list[str] = []
    notes = []
    t_air = float(ctx.get("project.ambient_temperature"))
    phi = float(ctx.get("project.ambient_relative_humidity"))
    t_bath = ctx.get("temperature")
    if t_bath is None:
        t_bath = t_air
        assumptions.append("ASSUMED_AMBIENT_TEMPERATURE")
    t_bath = float(t_bath)

    ventilation = ctx.get("ventilation") or ctx.get("project.default_ventilation")
    if ventilation is None:
        ventilation = "NONE"
        assumptions.append("ASSUMED_DEFAULT_VENTILATION")
    if ventilation == "CUSTOM":
        v = ctx.get("air_velocity")
        if v is None:
            return ComputedResult(value=None, missing=["air_velocity"], assumptions=assumptions)
        v = float(v)
    else:
        v = AIR_VELOCITY[ventilation]

    a_w = ctx.get("water_activity")
    if a_w is None:
        a_w = 1.0
        assumptions.append("ASSUMED_WATER_ACTIVITY")
    k_cal = ctx.get("project.evaporation_calibration")
    if k_cal is None:
        k_cal = 1.0
        assumptions.append("EVAPORATION_UNCALIBRATED")
    agitation = ctx.get("agitation") or "NONE"
    f_agit = AGITATION_FACTOR[agitation]
    f_cover = COVER_FACTOR if ctx.get("cover") else 1.0

    area = float(ctx.get("length")) * float(ctx.get("width")) / 1e6  # m²
    ps_bath, ps_air = p_sat(t_bath), p_sat(t_air)
    delta_p = float(a_w) * ps_bath - phi * ps_air
    y = latent_heat(t_bath)

    lo, hi = VALID_RANGE
    out_of_range = [t for t in (t_bath, t_air) if not lo <= t <= hi]
    if out_of_range:
        notes.append(results.warning(
            "EVAPORATION_OUT_OF_RANGE",
            f"Température hors du domaine du modèle d'évaporation ({lo:g} à {hi:g} °C) : valeur indicative.",
            temperatures=out_of_range,
        ))
    if delta_p <= 0:
        value = 0.0
        notes.append(results.info(
            "CONDENSATION_IGNORED",
            "L'air de l'atelier est plus humide que la surface du bain : évaporation nulle, "
            "la condensation n'est pas modélisée.",
            delta_p=delta_p,
        ))
    else:
        value = 3600.0 * area * delta_p * (0.089 + 0.0782 * v) / y * f_agit * f_cover * float(k_cal)

    return ComputedResult(
        value=value,
        assumptions=assumptions,
        diagnostics=notes,
        inputs={
            "area_m2": area,
            "bath_temperature": t_bath,
            "ambient_temperature": t_air,
            "relative_humidity": phi,
            "p_sat_bath_kpa": ps_bath,
            "p_sat_air_kpa": ps_air,
            "delta_p_kpa": delta_p,
            "ventilation": ventilation,
            "air_velocity_m_s": v,
            "latent_heat_kj_kg": y,
            "water_activity": float(a_w),
            "agitation_factor": f_agit,
            "cover_factor": f_cover,
            "calibration": float(k_cal),
        },
    )
