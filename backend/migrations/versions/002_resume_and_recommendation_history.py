"""Add resume analysis, recommendation history, and learner skill provenance."""

import sqlalchemy as sa
from alembic import op

from backend.app import models  # noqa: F401
from backend.app.database import Base

revision = "002"
down_revision = "001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    learner_skill_columns = {
        column["name"] for column in inspector.get_columns("learner_skills")
    }
    if "confidence" not in learner_skill_columns:
        op.add_column(
            "learner_skills",
            sa.Column("confidence", sa.Float(), nullable=False, server_default="1.0"),
        )
    if "source" not in learner_skill_columns:
        op.add_column(
            "learner_skills",
            sa.Column("source", sa.String(length=50), nullable=False, server_default="manual"),
        )
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.tables["resume_analyses"].drop(bind=bind, checkfirst=True)
    Base.metadata.tables["recommendation_history"].drop(bind=bind, checkfirst=True)
    with op.batch_alter_table("learner_skills") as batch:
        batch.drop_column("source")
        batch.drop_column("confidence")
