"""Chargement d'une bibliothèque partagée depuis un fichier JSON (qcore 3.2).

Format :

    {"domain_id": "...", "source": "...",
     "libraries": {"<library_id>": [{"key", "name", "properties",
                                     "components": [{"child": "<key>", "coefficient"}]}]}}

Les éléments sont partagés (`owner_id` NULL). Le chargement est idempotent :
un élément de même clé est mis à jour, sa composition remplacée. Les
propriétés sont validées contre le manifeste du domaine.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import QcComposition, QcLibraryItem
from .registry import registry
from .validation import validate_properties


async def seed_library(db: AsyncSession, data: dict[str, Any]) -> dict[str, int]:
    domain_id = data["domain_id"]
    manifest = registry.get(domain_id).manifest
    libs = {lib.id: lib for lib in manifest.libraries}
    source = data.get("source")
    counts = {"created": 0, "updated": 0}
    # Bibliothèques simples d'abord : les composés citent leurs composants.
    order = sorted(data["libraries"], key=lambda lid: libs[lid].kind == "compound")
    for library_id in order:
        lib = libs[library_id]
        for entry in data["libraries"][library_id]:
            props = entry.get("properties") or {}
            validate_properties(lib.groups, props, loc=(library_id, entry["key"], "properties"))
            q = select(QcLibraryItem).where(QcLibraryItem.domain_id == domain_id,
                                            QcLibraryItem.library_id == library_id,
                                            QcLibraryItem.owner_id.is_(None), QcLibraryItem.key == entry["key"])
            item = (await db.execute(q)).scalars().first()
            if item is None:
                item = QcLibraryItem(domain_id=domain_id, library_id=library_id, owner_id=None, key=entry["key"])
                db.add(item)
                counts["created"] += 1
            else:
                counts["updated"] += 1
            item.name = entry["name"]
            item.properties = props
            item.source = entry.get("source", source)
            await db.flush()
            if lib.kind == "compound":
                await db.execute(delete(QcComposition).where(QcComposition.parent_id == item.id))
                for c in entry.get("components", []):
                    cq = select(QcLibraryItem).where(QcLibraryItem.domain_id == domain_id,
                                                     QcLibraryItem.library_id == lib.component_library,
                                                     QcLibraryItem.owner_id.is_(None),
                                                     QcLibraryItem.key == c["child"])
                    child = (await db.execute(cq)).scalars().first()
                    if child is None:
                        raise ValueError(f"{entry['key']} : composant inconnu {c['child']!r}")
                    db.add(QcComposition(parent_id=item.id, child_id=child.id,
                                         coefficient=float(c["coefficient"]), properties=c.get("properties") or {}))
    await db.commit()
    return counts
