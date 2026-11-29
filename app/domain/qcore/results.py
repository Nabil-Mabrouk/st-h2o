"""Résultats d'un calcul : références, diagnostics, contrôles, statut (qcore 6.3)."""

from __future__ import annotations

from typing import Any, Iterable, Literal

from pydantic import BaseModel, Field

Severity = Literal["info", "warning", "error"]
Blocking = Literal["incomplete", "inconsistent", "no_solution", "error"]
Status = Literal["ok", "warning", "incomplete", "inconsistent", "no_solution", "error"]
RefKind = Literal["project", "system", "node", "edge", "sequence", "step", "library_item"]

# Ordre de priorité des statuts bloquants (qcore 6.3).
_PRIORITY: tuple[Blocking, ...] = ("incomplete", "inconsistent", "no_solution", "error")


class Ref(BaseModel):
    """Objet de l'étude cité par un diagnostic ou un contrôle."""

    kind: RefKind
    id: int
    field: str | None = None


class Diagnostic(BaseModel):
    code: str
    severity: Severity
    message: str
    refs: list[Ref] = Field(default_factory=list)
    data: dict[str, Any] = Field(default_factory=dict)
    # Statut de run qu'impose ce diagnostic s'il est bloquant (erreurs seulement).
    blocks: Blocking | None = None


class Check(BaseModel):
    name: str
    value: float
    tolerance: float
    passed: bool
    refs: list[Ref] = Field(default_factory=list)


class RunResult(BaseModel):
    status: Status
    diagnostics: list[Diagnostic] = Field(default_factory=list)
    assumptions: list[Diagnostic] = Field(default_factory=list)
    checks: list[Check] = Field(default_factory=list)
    results: dict[str, Any] | None = None
    meta: dict[str, Any] = Field(default_factory=dict)


def error(code: str, blocks: Blocking, message: str, refs: Iterable[Ref] = (), **data: Any) -> Diagnostic:
    return Diagnostic(code=code, severity="error", message=message, refs=list(refs), data=data, blocks=blocks)


def warning(code: str, message: str, refs: Iterable[Ref] = (), **data: Any) -> Diagnostic:
    return Diagnostic(code=code, severity="warning", message=message, refs=list(refs), data=data)


def info(code: str, message: str, refs: Iterable[Ref] = (), **data: Any) -> Diagnostic:
    return Diagnostic(code=code, severity="info", message=message, refs=list(refs), data=data)


def aggregate_status(diagnostics: Iterable[Diagnostic]) -> Status:
    """Statut d'un run d'après ses diagnostics.

    incomplete > inconsistent > no_solution > error > warning > ok. Une erreur
    sans `blocks` est traitée comme `error` (anomalie du moteur).
    """
    blocking: set[str] = set()
    has_warning = False
    for d in diagnostics:
        if d.severity == "error":
            blocking.add(d.blocks or "error")
        elif d.severity == "warning":
            has_warning = True
    for status in _PRIORITY:
        if status in blocking:
            return status
    return "warning" if has_warning else "ok"


def build_result(
    diagnostics: list[Diagnostic],
    *,
    assumptions: list[Diagnostic] | None = None,
    checks: list[Check] | None = None,
    results: dict[str, Any] | None = None,
    meta: dict[str, Any] | None = None,
) -> RunResult:
    """Assemble un RunResult : aucun résultat numérique si le statut est bloquant."""
    status = aggregate_status(diagnostics)
    return RunResult(
        status=status,
        diagnostics=diagnostics,
        assumptions=assumptions or [],
        checks=checks or [],
        results=results if status in ("ok", "warning") else None,
        meta=meta or {},
    )
