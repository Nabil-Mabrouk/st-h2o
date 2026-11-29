"""Routeurs métier de st-h2o (généré depuis domain_routes).

Un APIRouter par route déclarée, avec un endpoint stub à implémenter. Le core
inclut ces routeurs sous app/domain/ (Chap 3/5). Ne pas éditer pour un besoin
partagé : modifier le template puis `copier update`.
"""

from fastapi import APIRouter


# --- qcore et ses domaines (docs/qcore/06-execution-resultats-api.md) ---------
# Racine de composition : c'est ici, et seulement ici, que les domaines sont
# enregistrés auprès de qcore (qcore n'importe jamais un domaine).
from app.domain import surface_treatment  # noqa: E402
from app.domain.qcore.api import qcore_router  # noqa: E402, F401
from app.domain.qcore.registry import registry  # noqa: E402

registry.register(surface_treatment.DOMAIN)
