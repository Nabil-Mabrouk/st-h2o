"""Registre d'unités et conversions explicites (qcore 4.5).

Chaque unité a une dimension (exposants sur des dimensions de base) et un
facteur vers l'unité de référence de cette dimension. La température est une
dimension à part, sans conversion affine : seul °C est enregistré.
Convention : 1 an = 8760 h.
"""

from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping

# Dimensions de base et leur unité de référence interne.
#   length: m · mass: g · time: h · amount: mol · temperature: °C
Dim = tuple[tuple[str, int], ...]


class UnitError(ValueError):
    """Unité inconnue ou conversion entre dimensions incompatibles."""


@dataclass(frozen=True)
class Unit:
    symbol: str
    dim: Dim
    factor: float  # valeur dans l'unité de référence de la dimension


def _dim(**exps: int) -> Dim:
    return tuple(sorted((k, v) for k, v in exps.items() if v))


_HOURS_PER_YEAR = 8760.0

_UNITS: dict[str, Unit] = {}


def _add(symbol: str, factor: float, **exps: int) -> None:
    _UNITS[symbol] = Unit(symbol, _dim(**exps), factor)


# Sans dimension
_add("1", 1.0)
_add("%", 0.01)
_add("h/an", 1.0 / _HOURS_PER_YEAR)  # heures par an : fraction du temps
# Longueur, surface, volume
_add("mm", 1e-3, length=1)
_add("m", 1.0, length=1)
_add("m²", 1.0, length=2)
_add("L", 1e-3, length=3)
_add("m³", 1.0, length=3)
# Temps et fréquences
_add("s", 1.0 / 3600.0, time=1)
_add("h", 1.0, time=1)
_add("an", _HOURS_PER_YEAR, time=1)
_add("/h", 1.0, time=-1)
_add("/an", 1.0 / _HOURS_PER_YEAR, time=-1)
# Masse et quantité de matière
_add("g", 1.0, mass=1)
_add("kg", 1e3, mass=1)
_add("mol", 1.0, amount=1)
_add("g/mol", 1.0, mass=1, amount=-1)
# Débits
_add("L/h", 1e-3, length=3, time=-1)
_add("m³/h", 1.0, length=3, time=-1)
_add("g/h", 1.0, mass=1, time=-1)
_add("kg/h", 1e3, mass=1, time=-1)
_add("m²/h", 1.0, length=2, time=-1)
_add("L/an", 1e-3 / _HOURS_PER_YEAR, length=3, time=-1)
_add("g/an", 1.0 / _HOURS_PER_YEAR, mass=1, time=-1)
_add("mol/h", 1.0, amount=1, time=-1)
# Teneurs, masses volumiques, rapports
_add("g/L", 1e3, mass=1, length=-3)
_add("mg/L", 1.0, mass=1, length=-3)
_add("kg/L", 1e6, mass=1, length=-3)
_add("mol/L", 1e3, amount=1, length=-3)
_add("L/m²", 1e-3, length=1)
_add("mL/L", 1e-3)
# Vitesse
_add("m/s", 3600.0, length=1, time=-1)
# Pression, énergie, puissance (masse en g, temps en h, longueur en m)
_add("kPa", 1e6 * 3600.0**2, mass=1, length=-1, time=-2)
_add("kJ", 1e6 * 3600.0**2, mass=1, length=2, time=-2)
_add("kJ/kg", 1e3 * 3600.0**2, length=2, time=-2)
_add("kW", 1e6 * 3600.0**3, mass=1, length=2, time=-3)
# Température (dimension propre, pas de conversion affine)
_add("°C", 1.0, temperature=1)

UNITS: Mapping[str, Unit] = MappingProxyType(_UNITS)


def get(symbol: str) -> Unit:
    try:
        return _UNITS[symbol]
    except KeyError:
        raise UnitError(f"Unité inconnue : {symbol!r}") from None


def is_known(symbol: str) -> bool:
    return symbol in _UNITS


def compatible(a: str, b: str) -> bool:
    return get(a).dim == get(b).dim


def convert(value: float, from_unit: str, to_unit: str) -> float:
    """Convertit `value` de `from_unit` vers `to_unit` ; refuse les dimensions incompatibles."""
    src, dst = get(from_unit), get(to_unit)
    if src.dim != dst.dim:
        raise UnitError(f"Conversion impossible : {from_unit} et {to_unit} n'ont pas la même dimension")
    return value * src.factor / dst.factor
