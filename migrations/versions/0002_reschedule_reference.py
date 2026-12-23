"""Add relational integrity for rescheduled synthetic appointments."""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        ALTER TABLE appointments ADD COLUMN rescheduled_from TEXT;
        ALTER TABLE appointments ADD CONSTRAINT appointments_rescheduled_from_fk
            FOREIGN KEY (dataset_id, rescheduled_from)
            REFERENCES appointments(dataset_id, id)
            DEFERRABLE INITIALLY DEFERRED;
    """)


def downgrade():
    raise RuntimeError("Destructive downgrade is disabled; see the recovery instructions.")
