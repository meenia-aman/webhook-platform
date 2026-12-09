import uuid
from datetime import datetime
from enum import Enum

from sqlalchemy import (
    TIMESTAMP,
    UUID,
    BigInteger,
    CheckConstraint,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column

from src.infrastructure.database.base import Base


class OrganizationMemberRole(str, Enum):
    OWNER = "OWNER"
    ADMIN = "ADMIN"
    MEMBER = "MEMBER"


class OrganizationMemberStatus(str, Enum):
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"
    REMOVED = "REMOVED"


class OrganizationMember(Base):
    __tablename__ = "organization_members"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    role: Mapped[OrganizationMemberRole] = mapped_column(
        SAEnum(
            OrganizationMemberRole,
            name="ck_organization_member_role",
            native_enum=False,
            create_constraint=True,
            validate_string=True,
        ),
        nullable=False,
        default=OrganizationMemberRole.MEMBER,
        server_default=OrganizationMemberRole.MEMBER.value,
    )

    status: Mapped[OrganizationMemberStatus] = mapped_column(
        SAEnum(
            OrganizationMemberStatus,
            name="ck_organization_member_status",
            native_enum=False,
            create_constraint=True,
            validate_string=True,
        ),
        nullable=False,
        default=OrganizationMemberStatus.ACTIVE,
        server_default=OrganizationMemberStatus.ACTIVE.value,
    )

    added_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    joined_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    removed_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=True,
    )

    removed_reason: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    suspended_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=True,
    )

    suspended_reason: Mapped[str | None] = mapped_column(
        String(500),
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
        nullable=False,
        server_default=func.now(),
    )

    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    __mapper_args__ = {
        "version_id_col": version,
    }

    __table_args__ = (
        # A user can only have one membershipt row per organization
        UniqueConstraint(
            "organization_id",
            "user_id",
            name="uq_organizations_members_org_user",
        ),
        # Required for composite FK refrence from project_members
        UniqueConstraint(
            "organization_id",
            "id",
            name="uq_organizations_members_org_id",
        ),
        # Enforce exactly ONE ACTIVE OWNER per organization at the database level
        Index(
            "uq_organziations_member_active_owner",
            "organization_id",
            unique=True,
            postgresql_where=text("role = 'OWNER' AND status = 'ACTIVE' "),
        ),
        # Optimizes query: "Find all active orgs for this user"
        Index(
            "ix_organization_members_user_status",
            "user_id",
            "status",
        ),
        CheckConstraint(
            "version >=1",
            name="ck_organization_members_version_positive",
        ),
        CheckConstraint(
            "(status ='SUSPENDED' AND suspended_at IS NOT NULL AND suspended_reason IS NOT NULL) OR (status != 'SUSPENDED' AND suspended_at IS NULL AND suspended_reason IS NULL)",
            name="ck_organization_members_status_suspension",
        ),
        CheckConstraint(
            "(status = 'REMOVED' AND removed_at IS NOT NULL AND suspended_reason IS NOT NULL ) or (status !='REMOVED' AND removed_at is NULL AND removed_reason IS NULL)",
            name="ck_organization_members_status_removed",
        ),
    )
