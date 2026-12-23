"""Backfill existing reschedule links and keep payload and relational reference consistent."""

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        UPDATE appointments
        SET rescheduled_from = payload->>'rescheduled_from'
        WHERE payload ? 'rescheduled_from';
        SET CONSTRAINTS appointments_rescheduled_from_fk IMMEDIATE;
        ALTER TABLE appointments ADD CONSTRAINT appointments_rescheduled_payload_check
        CHECK (rescheduled_from IS NOT DISTINCT FROM payload->>'rescheduled_from');
    """)


def downgrade():
    raise RuntimeError("Destructive downgrade is disabled; see the recovery instructions.")
