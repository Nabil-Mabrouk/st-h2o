"""Tables de qcore (qcore 3.2). Importées par app/domain/models.py.

Les types (nœuds, champs, liaisons permises) vivent dans le manifeste du
domaine ; la base ne stocke que les instances et leurs propriétés en JSON.
"""

from __future__ import annotations

from sqlalchemy import (
    JSON,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)

import app.core.models  # noqa: F401  (enregistre `users`, cible des clés étrangères)
from app.core.database import Base


def _timestamps() -> tuple[Column, Column]:
    return (
        Column(DateTime(timezone=True), nullable=False, server_default=func.now()),
        Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()),
    )


class QcProject(Base):
    __tablename__ = "qc_projects"

    id = Column(Integer, primary_key=True)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    domain_id = Column(String(64), nullable=False)
    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    properties = Column(JSON, nullable=False, default=dict)
    revision = Column(Integer, nullable=False, default=1, server_default="1")
    created_at, updated_at = _timestamps()


class QcSystem(Base):
    __tablename__ = "qc_systems"

    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("qc_projects.id", ondelete="CASCADE"), nullable=False, index=True)
    type = Column(String(64), nullable=False)
    name = Column(String(200), nullable=False)
    position = Column(Integer, nullable=False, default=0)
    properties = Column(JSON, nullable=False, default=dict)
    created_at, updated_at = _timestamps()


class QcNode(Base):
    __tablename__ = "qc_nodes"

    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("qc_projects.id", ondelete="CASCADE"), nullable=False, index=True)
    system_id = Column(Integer, ForeignKey("qc_systems.id", ondelete="CASCADE"), nullable=True, index=True)
    type = Column(String(64), nullable=False)
    name = Column(String(200), nullable=False)
    position = Column(Integer, nullable=False, default=0)
    properties = Column(JSON, nullable=False, default=dict)
    created_at, updated_at = _timestamps()


class QcEdge(Base):
    __tablename__ = "qc_edges"

    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("qc_projects.id", ondelete="CASCADE"), nullable=False, index=True)
    type = Column(String(64), nullable=False)
    source_node_id = Column(Integer, ForeignKey("qc_nodes.id", ondelete="RESTRICT"), nullable=False, index=True)
    target_node_id = Column(Integer, ForeignKey("qc_nodes.id", ondelete="RESTRICT"), nullable=False, index=True)
    properties = Column(JSON, nullable=False, default=dict)
    created_at, updated_at = _timestamps()


class QcSequence(Base):
    __tablename__ = "qc_sequences"

    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("qc_projects.id", ondelete="CASCADE"), nullable=False, index=True)
    system_id = Column(Integer, ForeignKey("qc_systems.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    position = Column(Integer, nullable=False, default=0)
    properties = Column(JSON, nullable=False, default=dict)
    created_at, updated_at = _timestamps()


class QcSequenceStep(Base):
    __tablename__ = "qc_sequence_steps"
    __table_args__ = (UniqueConstraint("sequence_id", "position", name="uq_qc_step_position"),)

    id = Column(Integer, primary_key=True)
    sequence_id = Column(Integer, ForeignKey("qc_sequences.id", ondelete="CASCADE"), nullable=False, index=True)
    position = Column(Integer, nullable=False)
    node_id = Column(Integer, ForeignKey("qc_nodes.id", ondelete="RESTRICT"), nullable=False, index=True)
    properties = Column(JSON, nullable=False, default=dict)
    created_at, updated_at = _timestamps()


class QcLibraryItem(Base):
    __tablename__ = "qc_library_items"
    __table_args__ = (UniqueConstraint("domain_id", "library_id", "owner_id", "key", name="uq_qc_library_key"),)

    id = Column(Integer, primary_key=True)
    domain_id = Column(String(64), nullable=False)
    library_id = Column(String(64), nullable=False)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    key = Column(String(100), nullable=False)
    name = Column(String(200), nullable=False)
    properties = Column(JSON, nullable=False, default=dict)
    source = Column(Text, nullable=True)
    created_at, updated_at = _timestamps()


class QcComposition(Base):
    __tablename__ = "qc_compositions"

    id = Column(Integer, primary_key=True)
    parent_id = Column(Integer, ForeignKey("qc_library_items.id", ondelete="CASCADE"), nullable=False, index=True)
    child_id = Column(Integer, ForeignKey("qc_library_items.id", ondelete="RESTRICT"), nullable=False, index=True)
    coefficient = Column(Float, nullable=False)
    properties = Column(JSON, nullable=False, default=dict)
    created_at, updated_at = _timestamps()


class QcRun(Base):
    __tablename__ = "qc_runs"

    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("qc_projects.id", ondelete="CASCADE"), nullable=False, index=True)
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    domain_id = Column(String(64), nullable=False)
    engine_version = Column(String(32), nullable=False)
    revision = Column(Integer, nullable=False)
    input_hash = Column(String(64), nullable=False)
    status = Column(String(20), nullable=False)
    duration_ms = Column(Integer, nullable=False)
    inputs = Column(JSON, nullable=False)
    result = Column(JSON, nullable=False)
    created_at, updated_at = _timestamps()
