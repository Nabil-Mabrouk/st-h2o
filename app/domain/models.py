"""Modèles métier de st-h2o (généré par create-gitsky-project).

Ne pas éditer à la main pour un besoin partagé : remonter la modification dans
le template puis propager via `copier update` (Chap 17).
"""

from sqlalchemy import Boolean, Column, DateTime, Float, Integer, String, Text

from app.core.database import Base


# Tables de qcore (docs/qcore/03-meta-modele-et-persistance.md) : les importer
# ici suffit à les enregistrer sur Base.metadata (Alembic, create_all de dev).
from app.domain.qcore import models as qcore_models  # noqa: E402, F401
