from datetime import datetime
from ipaddress import IPv4Address, IPv6Address
from typing import Any
from enum import Enum
import uuid

from sqlalchemy import (
    TIMESTAMP,
    UUID,
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    String,
    func,
    text,
    Index,
)
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import INET, JSONB
from sqlalchemy.orm import Mapped, mapped_column
from src.infrastructure.database.base import Base


class AuditLogActorType(str, Enum):
    USER = "USER"
    SYSTEM = "SYSTEM"
    SERVICE_ACCOUNT = "SERVICE_ACCOUNT"


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    # Nullable for platform-wide/system events
    organization_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # Nullable, if preset, must belong to organization_id via composite FK
    project_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
        index=True,
    )

    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    actor_type: Mapped[AuditLogActorType] = mapped_column(
        SAEnum(
            AuditLogActorType,
            name="ck_audit_logs_actor_type",
            native_enum=False,
            create_constraint=True,
            validate_string=True,
        ),
        nullable=False,
    )

    action: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
    )

    resource_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
    )

    resource_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
    )

    changes: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
    )

    ip_address: Mapped[IPv4Address | IPv6Address | None] = mapped_column(
        INET,
        nullable=True,
    )

    request_id: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        index=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "project_id"],
            ["projects.organization_id", "projects.id"],
            ondelete="SET NULL",
            name="fk_audit_logs_organization_project",
        ),
        # organization_id can't be null in case of projectId provided
        CheckConstraint(
            "project_id IS NULL OR organization_id IS NOT NULL",
            name="ck_audit_logs_project_requires_org",
        ),
        Index(
            "ix_audit_logs_org_created_at",
            "organization_id",
            created_at.desc(),
        ),
        Index(
            "ix_audit_logs_project_created_at",
            "project_id",
            created_at.desc(),
        ),
        Index(
            "ix_audit_logs_actor_created_at",
            "actor_user_id",
            created_at.desc(),
        ),
    )
