"""Initial Neon PostgreSQL schema for EcoSort AI.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-02 22:55:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "user_profiles",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("location_region", sa.String(length=120), nullable=True),
        sa.Column("preferences", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_user_profiles_user_id", "user_profiles", ["user_id"], unique=True)

    op.create_table(
        "user_preferences",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("notifications_enabled", sa.Boolean(), nullable=False),
        sa.Column("theme", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_user_preferences_user_id", "user_preferences", ["user_id"], unique=True)

    op.create_table(
        "waste_analyses",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("item_name", sa.String(length=200), nullable=False),
        sa.Column("waste_category", sa.String(length=100), nullable=False),
        sa.Column("image_reference", sa.String(length=512), nullable=True),
        sa.Column("ai_result", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("confidence", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_waste_analyses_user_id", "waste_analyses", ["user_id"], unique=False)
    op.create_index(
        "ix_waste_analyses_waste_category", "waste_analyses", ["waste_category"], unique=False
    )
    op.create_index("ix_waste_analyses_created_at", "waste_analyses", ["created_at"], unique=False)
    op.create_index(
        "ix_waste_analyses_user_created",
        "waste_analyses",
        ["user_id", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_waste_analyses_user_category",
        "waste_analyses",
        ["user_id", "waste_category"],
        unique=False,
    )

    op.create_table(
        "waste_actions",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("analysis_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("action_type", sa.String(length=50), nullable=False),
        sa.Column("action_description", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["analysis_id"], ["waste_analyses.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_waste_actions_user_id", "waste_actions", ["user_id"], unique=False)
    op.create_index("ix_waste_actions_analysis_id", "waste_actions", ["analysis_id"], unique=False)
    op.create_index(
        "ix_waste_actions_user_status", "waste_actions", ["user_id", "status"], unique=False
    )
    op.create_index(
        "ix_waste_actions_user_type", "waste_actions", ["user_id", "action_type"], unique=False
    )


def downgrade() -> None:
    op.drop_index("ix_waste_actions_user_type", table_name="waste_actions")
    op.drop_index("ix_waste_actions_user_status", table_name="waste_actions")
    op.drop_index("ix_waste_actions_analysis_id", table_name="waste_actions")
    op.drop_index("ix_waste_actions_user_id", table_name="waste_actions")
    op.drop_table("waste_actions")

    op.drop_index("ix_waste_analyses_user_category", table_name="waste_analyses")
    op.drop_index("ix_waste_analyses_user_created", table_name="waste_analyses")
    op.drop_index("ix_waste_analyses_created_at", table_name="waste_analyses")
    op.drop_index("ix_waste_analyses_waste_category", table_name="waste_analyses")
    op.drop_index("ix_waste_analyses_user_id", table_name="waste_analyses")
    op.drop_table("waste_analyses")

    op.drop_index("ix_user_preferences_user_id", table_name="user_preferences")
    op.drop_table("user_preferences")

    op.drop_index("ix_user_profiles_user_id", table_name="user_profiles")
    op.drop_table("user_profiles")

    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
