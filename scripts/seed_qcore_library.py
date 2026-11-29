"""Charge une bibliothèque partagée qcore depuis un fichier JSON.

Usage (dans le conteneur backend) :

    python -m scripts.seed_qcore_library app/domain/surface_treatment/data/chemical_library.json

Idempotent : relancer met à jour les éléments de même clé. Voir
app/domain/qcore/seed.py pour le format.
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path


async def main(path: str) -> None:
    import app.core.models  # noqa: F401  (enregistre users)
    import app.domain.routers  # noqa: F401  (enregistre les domaines)
    from app.core.database import SessionLocal
    from app.domain.qcore.seed import seed_library

    data = json.loads(Path(path).read_text(encoding="utf-8"))
    async with SessionLocal() as db:
        counts = await seed_library(db, data)
    print(f"{data['domain_id']} : {counts['created']} élément(s) créé(s), {counts['updated']} mis à jour.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    asyncio.run(main(sys.argv[1]))
