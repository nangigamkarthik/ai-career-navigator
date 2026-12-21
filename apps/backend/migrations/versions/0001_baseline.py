"""Establish the schema marker without creating product tables."""

from alembic import op

revision = "0001_baseline"
down_revision = None


def upgrade() -> None:
    op.execute("GRANT SELECT ON public.alembic_version TO navigator_app")


def downgrade() -> None:
    op.execute("REVOKE SELECT ON public.alembic_version FROM navigator_app")
