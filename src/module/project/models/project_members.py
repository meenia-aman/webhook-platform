import uuid
from datetime import datetime
from enum import Enum

from sqlalchemy import (
    TIMESTAMP,
    UUID,
    BigInteger,
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column

from src.infrastructure.database.base import Base


class ProjectRole(str, Enum):
    ADMIN = "ADMIN"
    DEVELOPER = "DEVELOPER"
    VIEWER = "VIEWER"


class ProjectStatus(str, Enum):
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"
    REMOVED = "REMOVED"


class ProjectMembers(Base):
    __tablename__ = "project_members"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
        index=True,
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
        index=True,
    )

    organization_member_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
        index=True,
    )

    role: Mapped[ProjectRole] = mapped_column(
        SAEnum(
            ProjectRole,
            name="ck_project_member_role",
            native_enum=False,
            create_constraint=True,
            validate_string=True,
        ),
        nullable=False,
        default=ProjectRole.VIEWER,
        server_default=ProjectRole.VIEWER.value,
    )

    status: Mapped[ProjectStatus] = mapped_column(
        SAEnum(
            ProjectStatus,
            name="ck_project_member_status",
            native_enum=False,
            create_constraint=True,
            validate_string=True,
        ),
        nullable=False,
        default=ProjectStatus.ACTIVE,
        server_default=ProjectStatus.ACTIVE.value,
    )

    granted_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    version: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
        default=1,
        server_default=text("1"),
    )

    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    suspended_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=True,
    )

    suspended_reason: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    removed_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=True,
    )

    removed_reason: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )
    __mapper_args__ = {
        "version_id_col": version,
    }

    __table_args__ = (
        UniqueConstraint(
            "project_id",
            "organization_member_id",
            name="uq_project_members_project_member",
        ),
        # Multi-Tenant Composite FK 1: Enforces that project belongs to organization_id
        ForeignKeyConstraint(
            ["organization_id", "project_id"],
            ["projects.organization_id", "projects.id"],
            ondelete="CASCADE",
            name="fk_project_members_org_project",
        ),
        # Multi-Tenant Composite FK 2: Enforces that organization member belongs to organization_id
        ForeignKeyConstraint(
            ["organization_id", "organization_member_id"],
            ["organization_members.organization_id", "organization_members.id"],
            ondelete="CASCADE",
            name="fk_project_members_org_member",
        ),
        Index(
            "ix_project_members_orgs_members_status",
            "organization_member_id",
            "status",
        ),
        Index(
            "ix_project_members_project_status",
            "project_id",
            "status",
        ),
        CheckConstraint(
            "version >=1",
            name="ck_project_members_version_positive",
        ),
        CheckConstraint(
            "(Status = 'SUSPENDED' AND suspended_at IS NOT NULL AND suspended_reason IS NOT NULL) OR (Status != 'SUSPENDED' AND suspended_at IS NULL AND suspended_reason IS NULL)",
            name="ck_project_members_suspended_status",
        ),
        CheckConstraint(
            "(status = 'REMOVED' AND removed_at IS NOT NULL AND removed_reason IS NOT NULL) OR (Status !='REMOVED' AND removed_at IS NULL AND removed_reason IS NULL)",
            name="ck_project_members_removed_status",
        ),
    )
