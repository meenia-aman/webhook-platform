from datetime import datetime
from enum import Enum
import uuid

from sqlalchemy import (
    TIMESTAMP,
    UUID,
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    Text,
    String,
    UniqueConstraint,
    func,
    text,
    Index,
)
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column

from src.infrastructure.database.base import Base
from src.module.organization.models.organization_member import OrganizationMemberRole
from src.module.project.models.project_members import ProjectRole


class InvitationType(str, Enum):
    ORGANIZATION = "ORGANIZATION"
    PROJECT = "PROJECT"


class InvitationStatus(str, Enum):
    PENDING = "PENDING"
    ACCEPTED = "ACCEPTED"
    REVOKED = "REVOKED"
    EXPIRED = "EXPIRED"


class InvitationOrgRole(str, Enum):
    ADMIN = "ADMIN"
    MEMBER = "MEMBER"  # Owner cannot be invited directly , must be transferred


class Invitation(Base):
    __tablename__ = "invitations"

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

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
        index=True,
    )

    invitation_type: Mapped[InvitationType] = mapped_column(
        SAEnum(
            InvitationType,
            name="ck_invitation_type",
            native_enum=False,
            create_constraint=True,
            validate_string=True,
        ),
        nullable=False,
    )

    invited_email: Mapped[str] = mapped_column(
        String(254),
        nullable=False,
    )

    org_role: Mapped[InvitationOrgRole] = mapped_column(
        SAEnum(
            InvitationOrgRole,
            name="ck_invitations_org_role",
            native_enum=False,
            create_constraint=True,
            validate_string=True,
        ),
        nullable=False,
        default=OrganizationMemberRole.MEMBER,
        server_default=OrganizationMemberRole.MEMBER.value,
    )

    project_role: Mapped[ProjectRole] = mapped_column(
        SAEnum(
            ProjectRole,
            name="ck_invitations_project_role",
            native_enum=False,
            create_constraint=True,
            validate_string=True,
        ),
        nullable=True,
    )

    status: Mapped[InvitationStatus] = mapped_column(
        SAEnum(
            InvitationStatus,
            name="ck_invitations_status",
            native_enum=False,
            create_constraint=True,
            validate_string=True,
        ),
        nullable=False,
        default=InvitationStatus.PENDING,
        server_default=InvitationStatus.PENDING.value,
    )

    token_hash: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        unique=True,
        index=True,
    )

    invited_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    accepted_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    revoked_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    expires_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        index=True,
    )

    accepted_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=True,
    )

    revoked_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=True,
    )

    last_sent_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=True,
    )

    sent_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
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

    version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        server_default=text("1"),
    )

    __mapper_args__ = {
        "version_id_col": version,
    }

    __table_args__ = (
        UniqueConstraint(
            "organization_id",
            "id",
            name="uq_invitations_organization_id",
        ),
        # Tenant isolation composite foreign key
        ForeignKeyConstraint(
            ["organization_id", "project_id"],
            ["projects.organization_id", "projects.id"],
            ondelete="CASCADE",
            name="fk_invitations_organization_project",
        ),
        # Prevents mulitple active pending ivites to the same email in the same organization
        Index(
            "uq_invitations_org_pending_email",
            "organization_id",
            func.lower(invited_email),
            unique=True,
            postgresql_where=text("status = 'PENDING'"),
        ),
        # Conditional validations: Project invite required project_id  and project_role
        CheckConstraint(
            "(invitation_type = 'PROJECT' AND project_id is NOT NULL AND project_role IS NOT NULL) OR (invitation_type = 'ORGANIZATION' AND project_id IS NULL AND project_role is NULL)",
            name="ck_invitations_type_project_coherence",
        ),
        CheckConstraint(
            "sent_count >= 0",
            name="ck_invitations_send_count_nonnegative",
        ),
        Index(
            "ix_invitations_org_status",
            "organization_id",
            "status",
        ),
        CheckConstraint(
            "expires_at > created_at",
            name="ck_invitations_expires_after_created",
        ),
    )
